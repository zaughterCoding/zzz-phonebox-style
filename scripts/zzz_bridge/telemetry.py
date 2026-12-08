"""Cached bridge telemetry from Android Debug Bridge and the Antigravity CLI."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time


def parse_dumpsys_battery(text: str) -> dict | None:
    fields = {}
    for line in text.splitlines():
        key, sep, value = line.partition(':')
        if sep:
            fields[key.strip().lower()] = value.strip().lower()
    try:
        level = int(fields['level'])
        scale = int(fields.get('scale', '100'))
        if scale <= 0:
            return None
        percent = round(max(0, min(level, scale)) * 100 / scale)
    except (KeyError, ValueError, OverflowError):
        return None
    try:
        status = int(fields.get('status', ''))
    except ValueError:
        status = None
    try:
        temperature = round(int(fields.get('temperature', '')) / 10, 1)
    except (ValueError, OverflowError):
        temperature = None
    plugged = any(fields.get(kind + ' powered') == 'true' for kind in ('ac', 'usb', 'wireless'))
    charging = status == 2 or (plugged and status not in (3, 4))
    return dict(level=percent, percent=percent, charging=charging, plugged=plugged,
                status=status, temperature=temperature)


_WINDOWS = {'5h': 18000, 'weekly': 604800}
_LABELS = {18000: '5-hour session', 604800: 'Weekly'}


def _usage_groups(payload):
    if not isinstance(payload, dict) or payload.get('status') != 'SUCCESS':
        return []
    command = payload.get('command')
    if not isinstance(command, dict) or command.get('name') != 'usage':
        return []
    data = command.get('data')
    groups = data.get('groups') if isinstance(data, dict) else None
    return [g for g in groups if isinstance(g, dict)] if isinstance(groups, list) else []


def _buckets(group):
    buckets = group.get('buckets')
    return [b for b in buckets if isinstance(b, dict)] if isinstance(buckets, list) else []


def _is_gemini(group):
    return ('gemini' in str(group.get('name', '')).lower() or
            any(str(b.get('id', '')).lower().startswith('gemini-') for b in _buckets(group)))


def _reset_ms(reset_time):
    if not isinstance(reset_time, str):
        return None
    try:
        # Python 3.9 accepts three or six fractional digits.
        value = re.sub(r'\.([0-9]+)', lambda m: '.' + m[1][:6].ljust(6, '0'), reset_time)
        stamp = datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return (stamp - datetime(1970, 1, 1, tzinfo=timezone.utc)) // timedelta(milliseconds=1) or None
    except (ValueError, OverflowError, OSError):
        return None


def parse_agy_usage(stdout: str, now_ms: int | None = None) -> dict | None:
    try:
        groups = _usage_groups(json.loads(stdout))
    except ValueError:
        groups = []
        for line in stdout.splitlines():
            if line.lstrip().startswith('{'):
                try:
                    groups = _usage_groups(json.loads(line))
                except ValueError:
                    continue
                if groups:
                    break
    for group in sorted(groups, key=_is_gemini, reverse=True):
        limits = {}
        for bucket in _buckets(group):
            window = bucket.get('windowSec')
            if type(window) is not int or window not in _LABELS:
                kind = str(bucket.get('window') or '').strip().lower()
                suffix = str(bucket.get('id', '')).lower().rsplit('-', 1)[-1]
                window = _WINDOWS.get(kind, _WINDOWS.get(suffix))
            remaining = bucket.get('remaining_fraction')
            if window is None or type(remaining) not in (int, float) or not 0 <= remaining <= 1:
                continue
            percent = round((1.0 - remaining) * 100.0, 1)
            severity = 'critical' if percent >= 90 else 'warning' if percent >= 80 else 'normal'
            limits[window] = dict(label=_LABELS[window], percent=percent, windowSec=window,
                                  resetsAt=_reset_ms(bucket.get('reset_time')), severity=severity)
        if limits:
            return dict(id='antigravity', name='Antigravity', plan='Antigravity',
                        limits=[limits[w] for w in sorted(limits)], extra=None,
                        updatedAt=int(time.time() * 1000) if now_ms is None else now_ms,
                        error=None, source='bridge-agy')
    return None


def _run(args, timeout, **kwargs):
    return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8',
                          errors='replace', timeout=timeout,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), **kwargs)


def _local_executable(variable, *parts):
    folder = os.environ.get(variable)
    if folder:
        candidate = Path(folder).joinpath(*parts)
        if candidate.is_file():
            return str(candidate)
    return None


def _resolve_adb(configured):
    adb = configured or shutil.which('adb')
    if adb or os.name != 'nt':
        return adb
    try:
        processes = _run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                          '[Console]::OutputEncoding = [Text.Encoding]::UTF8; '
                          'Get-Process -Name adb,PhoneBoxAgent -ErrorAction SilentlyContinue | '
                          'ForEach-Object { $_.Path }'], timeout=3)
        for line in processes.stdout.splitlines():
            path = Path(line.strip())
            candidate = path if path.name.lower() == 'adb.exe' else path.parent / 'platform-tools' / 'adb.exe'
            if path.is_absolute() and candidate.is_file():
                return str(candidate)
    except (OSError, subprocess.SubprocessError):
        pass
    return (_local_executable('LOCALAPPDATA', 'Android', 'Sdk', 'platform-tools', 'adb.exe') or
            _local_executable('USERPROFILE', 'scoop', 'shims', 'adb.exe'))


class PhoneBatteryMonitor:
    def __init__(self, settings):
        self.settings = settings
        self._lock = threading.Lock()
        self._path = None
        self._adb = None
        self._result = None
        self._expires = 0

    def get(self):
        with self._lock:
            configured = self.settings.adb_path
            if configured != self._path:
                self._path, self._adb, self._result = configured, None, None
            if self._result is not None and time.monotonic() < self._expires:
                return self._result
            self._result = self._read(configured)
            if not self._result['ok']:
                self._adb = None
            self._expires = time.monotonic() + (15 if self._result['ok'] else 10)
            return self._result

    def _read(self, configured):
        def unavailable(reason):
            return dict(ok=False, error=reason, source='adb')

        try:
            self._adb = self._adb or _resolve_adb(configured)
            if not self._adb:
                return unavailable('adb not found')
            shell = ['shell', 'dumpsys', 'battery']
            result = _run([self._adb, *shell], timeout=3)
            if result.returncode and 'more than one device' in (result.stderr + result.stdout).lower():
                devices = _run([self._adb, 'devices'], timeout=3)
                online = next((row[0] for row in map(str.split, devices.stdout.splitlines())
                               if len(row) >= 2 and row[1] == 'device'), None)
                if devices.returncode == 0 and online:
                    result = _run([self._adb, '-s', online, *shell], timeout=3)
            if result.returncode:
                return unavailable('adb device unavailable')
        except subprocess.TimeoutExpired:
            return unavailable('adb timed out')
        except (OSError, ValueError, subprocess.SubprocessError):
            return unavailable('adb could not run')
        reading = parse_dumpsys_battery(result.stdout)
        if reading is None:
            return unavailable('battery data unavailable')
        del reading['status']
        return dict(reading, ok=True, updatedAt=int(time.time() * 1000), source='adb')


def _resolve_agy(configured):
    if configured:
        return configured
    bundled = Path.home() / '.gemini' / 'bin' / ('agy.exe' if os.name == 'nt' else 'agy')
    if bundled.is_file():
        return str(bundled)
    return shutil.which('agy') or (_local_executable('LOCALAPPDATA', 'agy', 'bin', 'agy.exe')
                                   if os.name == 'nt' else None)


class AntigravityQuotaMonitor:
    def __init__(self, settings):
        self.settings = settings
        self._condition = threading.Condition()
        self._refreshing = False
        self._path = None
        self._result = None
        self._expires = 0

    def get(self):
        with self._condition:
            configured = self.settings.agy_path
            if self._refreshing and (self._path != configured or self._result is None):
                self._condition.wait_for(lambda: not self._refreshing, timeout=21)
                configured = self.settings.agy_path
            cached = self._result if self._path == configured else None
            if self._refreshing:
                return cached or dict(ok=False, provider=None, error='quota refresh in progress')
            if cached is not None and time.monotonic() < self._expires:
                return cached
            self._refreshing = True
            if cached is not None:
                threading.Thread(target=self._refresh, args=(configured,), daemon=True).start()
                return cached
        return self._refresh(configured)

    def _refresh(self, configured):
        result = dict(ok=False, provider=None, error='quota refresh failed')
        try:
            result = self._read(configured)
            return result
        finally:
            with self._condition:
                self._path, self._result = configured, result
                self._expires = time.monotonic() + (180 if result['ok'] else 60)
                self._refreshing = False
                self._condition.notify_all()

    def _read(self, configured):
        def unavailable(reason):
            return dict(ok=False, provider=None, error=reason)

        try:
            agy = _resolve_agy(configured)
            if not agy:
                return unavailable('agy not found')
            env = dict(os.environ, AGY_CLI_DISABLE_AUTO_UPDATE='true', BROWSER='false')
            result = _run([agy, '-p', '/usage', '--output-format', 'json', '--print-timeout', '15s'],
                          timeout=20, env=env)
        except subprocess.TimeoutExpired:
            return unavailable('agy timed out')
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            return unavailable('agy could not run')
        provider = parse_agy_usage(result.stdout) if result.returncode == 0 else None
        if provider is None:
            return unavailable('Antigravity quota data unavailable')
        return dict(ok=True, provider=provider)
