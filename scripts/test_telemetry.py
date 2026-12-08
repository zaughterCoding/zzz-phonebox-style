"""Offline tests for the bridge's battery and quota telemetry."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest import mock

from zzz_bridge import server, telemetry
from zzz_bridge.env import Settings, load_env
from zzz_bridge.telemetry import (AntigravityQuotaMonitor, PhoneBatteryMonitor,
                                  parse_agy_usage, parse_dumpsys_battery)


def usage(groups):
    return {'status': 'SUCCESS', 'command': {'name': 'usage', 'data': {'groups': groups}}}


def cli_result(stdout='', stderr='', code=0):
    return subprocess.CompletedProcess([], code, stdout, stderr)


class BatteryParserTests(unittest.TestCase):
    def test_scaled_charging_reading(self):
        reading = parse_dumpsys_battery('''Current Battery Service state:
          AC powered: false
          USB powered: true
          Wireless powered: false
          level: 43
          scale: 60
          status: 2
          temperature: 330
        ''')
        self.assertEqual(reading, dict(level=72, percent=72, charging=True, plugged=True,
                                       status=2, temperature=33.0))

    def test_status_and_defaults(self):
        for status, plugged, charging in [(2, False, True), (3, True, False),
                                           (4, True, False), (5, True, True), (5, False, False)]:
            with self.subTest(status=status, plugged=plugged):
                reading = parse_dumpsys_battery(f'level: 105\nstatus: {status}\nWireless powered: {plugged}')
                self.assertEqual((reading['percent'], reading['plugged'], reading['charging']),
                                 (100, plugged, charging))
                self.assertIsNone(reading['temperature'])
        self.assertEqual(parse_dumpsys_battery('level: -1')['percent'], 0)

    def test_invalid_level_or_scale(self):
        for text in ('temperature: 330', 'level: invalid', 'level: 50\nscale: 0', 'level: 50\nscale: nope'):
            with self.subTest(text=text):
                self.assertIsNone(parse_dumpsys_battery(text))


class QuotaParserTests(unittest.TestCase):
    def test_noisy_gemini_usage(self):
        payload = usage([
            {'name': 'Other models', 'buckets': [{'window': '5h', 'remaining_fraction': .50}]},
            {'name': 'Models', 'buckets': [
                {'id': 'gemini-weekly', 'remaining_fraction': 1, 'reset_time': '1970-01-01T00:00:00Z'},
                {'window': '5h', 'remaining_fraction': .086, 'reset_time': '2026-12-08T21:08:09.123456789Z'},
            ]},
        ])
        parsed = parse_agy_usage('Loading...\n{bad JSON}\n{}\n' + json.dumps(payload) + '\nDone', now_ms=0)
        reset = int(datetime(2026, 12, 8, 21, 8, 9, tzinfo=timezone.utc).timestamp()) * 1000 + 123
        self.assertEqual(parsed, dict(
            id='antigravity', name='Antigravity', plan='Antigravity', extra=None, error=None,
            updatedAt=0, source='bridge-agy', limits=[
                dict(label='5-hour session', percent=91.4, resetsAt=reset, windowSec=18000, severity='critical'),
                dict(label='Weekly', percent=0.0, resetsAt=None, windowSec=604800, severity='normal'),
            ]))

    def test_invalid_envelopes_and_buckets(self):
        bad_status = dict(usage([]), status='ERROR')
        bad_command = dict(usage([]), command={'name': 'quota'})
        bad_fractions = usage([None, {'name': 'Gemini', 'buckets': [
            None, *[{'window': 'weekly', 'remaining_fraction': r} for r in (True, '0.5', -1, 2, float('nan'))]
        ]}])
        for payload in (None, [], bad_status, bad_command, bad_fractions, usage([])):
            with self.subTest(payload=payload):
                self.assertIsNone(parse_agy_usage(json.dumps(payload)))

    def test_explicit_window_and_invalid_reset(self):
        payload = usage([{'name': 'Gemini', 'buckets': [
            {'windowSec': 604800, 'remaining_fraction': .15, 'reset_time': 'invalid'}
        ]}])
        self.assertEqual(parse_agy_usage(json.dumps(payload))['limits'][0],
                         dict(label='Weekly', percent=85.0, resetsAt=None, windowSec=604800, severity='warning'))


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.settings = Settings({'ADB_PATH': 'test-adb', 'AGY_PATH': 'test-agy'})
        clock = mock.patch.object(telemetry, 'time', SimpleNamespace(monotonic=lambda: self.now, time=lambda: 42))
        clock.start()
        self.addCleanup(clock.stop)
        run = mock.patch.object(telemetry.subprocess, 'run')
        self.run = run.start()
        self.addCleanup(run.stop)

    def test_adb_multiple_devices_and_cache(self):
        monitor = PhoneBatteryMonitor(self.settings)
        self.run.side_effect = [
            cli_result(stderr='error: more than one device/emulator', code=1),
            cli_result('List of devices attached\nnot-ready\toffline\nfirst\tdevice\nsecond\tdevice\n'),
            cli_result('level: 40\nstatus: 3'),
            cli_result('level: 41'),
            cli_result('level: 42'),
        ]
        self.assertEqual(monitor.get(), dict(ok=True, level=40, percent=40, charging=False, plugged=False,
                                             temperature=None, updatedAt=42000, source='adb'))
        self.assertEqual([c.args[0] for c in self.run.call_args_list], [
            ['test-adb', 'shell', 'dumpsys', 'battery'],
            ['test-adb', 'devices'],
            ['test-adb', '-s', 'first', 'shell', 'dumpsys', 'battery'],
        ])
        for call in self.run.call_args_list:
            self.assertLessEqual(call.kwargs['timeout'], 3)
            self.assertEqual(call.kwargs['creationflags'], getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.now += 14
        self.assertEqual(monitor.get()['level'], 40)
        self.now += 1
        self.assertEqual(monitor.get()['level'], 41)
        self.settings.adb_path = 'new-adb'
        self.assertEqual(monitor.get()['level'], 42)
        self.assertEqual(self.run.call_args.args[0][0], 'new-adb')

    def test_adb_failure_backoff_and_path_rediscovery(self):
        self.settings.adb_path = ''
        monitor = PhoneBatteryMonitor(self.settings)
        self.run.side_effect = [OSError('private executable path'), cli_result('level: 15')]
        with mock.patch.object(telemetry.shutil, 'which', side_effect=['old-adb', 'new-adb']) as which:
            self.assertEqual(monitor.get(), dict(ok=False, error='adb could not run', source='adb'))
            self.now += 9
            self.assertFalse(monitor.get()['ok'])
            which.assert_called_once_with('adb')
            self.now += 1
            self.assertEqual(monitor.get()['level'], 15)
            self.assertEqual(self.run.call_args.args[0][0], 'new-adb')

    def test_cold_requests_share_one_subprocess(self):
        quota = usage([{'name': 'Gemini', 'buckets': [{'window': '5h', 'remaining_fraction': .75}]}])
        for monitor, output in [(PhoneBatteryMonitor(self.settings), 'level: 10'),
                                (AntigravityQuotaMonitor(self.settings), json.dumps(quota))]:
            with self.subTest(monitor=type(monitor).__name__):
                self.run.reset_mock()
                started, release = threading.Event(), threading.Event()

                def slow_run(*args, **kwargs):
                    started.set()
                    if not release.wait(3):
                        raise subprocess.TimeoutExpired(args, 3)
                    return cli_result(output)

                self.run.side_effect = slow_run
                with ThreadPoolExecutor(max_workers=4) as pool:
                    calls = [pool.submit(monitor.get) for _ in range(4)]
                    try:
                        self.assertTrue(started.wait(2))
                    finally:
                        release.set()
                    results = [call.result(timeout=3) for call in calls]
                self.assertTrue(results[0]['ok'])
                self.assertEqual(results, [results[0]] * 4)
                self.run.assert_called_once()

    def test_agy_warm_refresh_failure_backoff_and_setting_change(self):
        monitor = AntigravityQuotaMonitor(self.settings)
        quota = usage([{'name': 'Gemini', 'buckets': [{'window': 'weekly', 'remaining_fraction': .75}]}])
        started, release = threading.Event(), threading.Event()

        def slow_failure(*args, **kwargs):
            started.set()
            release.wait(3)
            return cli_result(stderr='private CLI diagnostics', code=1)

        self.run.return_value = cli_result(json.dumps(quota))
        good = monitor.get()
        self.assertTrue(good['ok'])
        self.assertEqual(self.run.call_args.args[0],
                         ['test-agy', '-p', '/usage', '--output-format', 'json', '--print-timeout', '15s'])
        self.assertEqual(self.run.call_args.kwargs['timeout'], 20)
        self.assertEqual(self.run.call_args.kwargs['env']['AGY_CLI_DISABLE_AUTO_UPDATE'], 'true')
        self.assertEqual(self.run.call_args.kwargs['env']['BROWSER'], 'false')
        self.now += 179
        self.assertEqual(monitor.get(), good)
        self.run.assert_called_once()

        self.now += 1
        self.run.side_effect = slow_failure
        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                self.assertEqual(pool.submit(monitor.get).result(timeout=2), good)
                self.assertTrue(started.wait(2))
                self.assertEqual(pool.submit(monitor.get).result(timeout=2), good)
                self.assertEqual(self.run.call_count, 2)
            finally:
                release.set()
                with monitor._condition:
                    self.assertTrue(monitor._condition.wait_for(lambda: not monitor._refreshing, timeout=2))
        self.now += 59
        self.assertEqual(monitor.get(), dict(ok=False, provider=None, error='Antigravity quota data unavailable'))
        self.assertEqual(self.run.call_count, 2)
        self.now += 1
        self.run.side_effect = None
        monitor.get()
        with monitor._condition:
            self.assertTrue(monitor._condition.wait_for(lambda: not monitor._refreshing, timeout=2))
        self.assertTrue(monitor.get()['ok'])
        self.settings.agy_path = 'new-agy'
        self.assertTrue(monitor.get()['ok'])
        self.assertEqual(self.run.call_count, 4)
        self.assertEqual(self.run.call_args.args[0][0], 'new-agy')


class WiringTests(unittest.TestCase):
    def test_configuration_precedence_and_reload(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {}, clear=True):
            path = Path(folder) / 'test.env'
            path.write_text('ADB_PATH=file-adb\nAGY_PATH=\nAGY_BIN=file-agy\n', encoding='utf-8')
            settings = load_env(path)
            self.assertEqual((settings.adb_path, settings.agy_path), ('file-adb', 'file-agy'))
            os.environ.update(ADB_PATH='env-adb', AGY_PATH='env-agy', AGY_BIN='env-alias')
            settings.reload()
            self.assertEqual((settings.adb_path, settings.agy_path), ('env-adb', 'env-agy'))
            os.environ['AGY_PATH'] = ''
            settings.reload()
            self.assertEqual(settings.agy_path, 'env-alias')

    def test_routes_return_uncached_json_with_cors(self):
        handler = server.Handler.__new__(server.Handler)
        handler.music = None
        handler.request_version = 'HTTP/1.1'
        handler.command = 'GET'
        handler.headers = {}
        handler.phone_battery = mock.Mock()
        handler.phone_battery.get.return_value = {'ok': True, 'level': 50}
        handler.antigravity_quota = mock.Mock()
        handler.antigravity_quota.get.return_value = {'ok': False, 'provider': None, 'error': 'agy not found'}
        for path, monitor in [('/api/phone/battery', handler.phone_battery),
                              ('/api/quotas/antigravity', handler.antigravity_quota)]:
            with self.subTest(path=path):
                handler.path = path
                handler.requestline = 'GET ' + path + ' HTTP/1.1'
                handler.wfile = io.BytesIO()
                handler.do_GET()
                headers, body = handler.wfile.getvalue().split(b'\r\n\r\n')
                self.assertIn(b'200 OK', headers)
                self.assertIn(b'Cache-Control: no-store', headers)
                self.assertIn(b'Access-Control-Allow-Origin: *', headers)
                self.assertEqual(json.loads(body), monitor.get.return_value)
                monitor.get.assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
