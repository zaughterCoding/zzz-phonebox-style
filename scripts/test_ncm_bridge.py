"""Offline tests: temporary configuration files and fake NCM responses, no login required."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import http.client
import io
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

from zzz_bridge import env, ncm_proc, server, sources
from zzz_bridge.env import Settings, load_env, parse_playlist_id, parse_uid, update_env_file
from zzz_bridge.playqueue import PlayQueue
from zzz_bridge.sources import NcmSource, SourceError


def response(data):
    return io.BytesIO(json.dumps(data).encode('utf-8'))


class EnvTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'bridge.env'
        patcher = mock.patch.dict(os.environ, {}, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_playlist_ids(self):
        for raw, expected in [
            ('12345678', '12345678'), (' 12345678 \t', '12345678'),
            ('https://music.163.com/#/playlist?id=12345678&userid=99', '12345678'),
            ('https://y.music.163.com/m/playlist?id=12345678', '12345678'),
            ('https://music.163.com/playlist?id=12345678', '12345678'),
            ('', ''), ('   ', ''), (None, ''), ('abc', ''), ('１２３', ''),
            ('https://evil.test/playlist?id=12', ''), ('https://music.163.com/user/home?id=12', ''),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(parse_playlist_id(raw), expected)

    def test_user_ids(self):
        for raw, expected in [
            ('998877', '998877'), (' 998877 ', '998877'),
            ('https://music.163.com/user/home?id=998877', '998877'),
            ('https://music.163.com/#/user/home?id=998877', '998877'),
            ('https://y.music.163.com/m/user/home?id=998877', '998877'),
            ('', ''), (' \t', ''), ('invalid', ''),
            ('https://music.163.com/playlist?id=12', ''),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(parse_uid(raw), expected)

    def test_settings_normalize_links(self):
        settings = Settings({'NCM_NIGHT_PLAYLIST_ID': 'https://music.163.com/#/playlist?id=12',
                             'NCM_FAV_PLAYLIST_ID': ' 34 ', 'NCM_UID': 'https://music.163.com/user/home?id=56'})
        self.assertEqual((settings.night_id, settings.fav_id, settings.uid), ('12', '34', '56'))
        self.assertEqual(settings.env_path, env.ROOT / '.env')

    def test_create_from_example_and_reload_inline_comments(self):
        (self.root / '.env.example').write_text('# example\nBRIDGE_PORT=37280 # port\nNCM_COOKIE= # secret\n\nOTHER=keep\n', encoding='utf-8')
        with mock.patch.object(env, 'ROOT', self.root):
            update_env_file(self.path, {'NCM_COOKIE': 'test=fake; other=#demo', 'NCM_UID': '88'})
        text = self.path.read_text(encoding='utf-8')
        self.assertTrue(text.startswith('# example\n'))
        self.assertIn('\n\nOTHER=keep\n', text)
        self.assertIn('# secret', text)
        settings = load_env(self.path)
        self.assertEqual(settings.port, 37280)
        self.assertEqual(settings.ncm_cookie, 'test=fake; other=#demo')
        self.assertEqual(settings.uid, '88')

    def test_update_in_place_preserves_comments_and_unrelated_keys(self):
        self.path.write_text('# heading\nNCM_UID = 11   # user\n\nOTHER=value\nNCM_COOKIE="old" # cookie\n', encoding='utf-8')
        update_env_file(self.path, {'NCM_UID': '22', 'NCM_COOKIE': ''})
        self.assertEqual(self.path.read_text(encoding='utf-8'),
                         '# heading\nNCM_UID = 22   # user\n\nOTHER=value\nNCM_COOKIE= # cookie\n')
        self.assertEqual(load_env(self.path).ncm_cookie, '')

    def test_quotes_round_trip(self):
        for value in ['abc#def', 'abc;def', 'with space', '"double" and \'single\'', r'E:\a b\mpv.exe']:
            with self.subTest(value=value):
                update_env_file(self.path, {'MPV_PATH': value})
                self.assertIn('MPV_PATH="', self.path.read_text(encoding='utf-8'))
                self.assertEqual(load_env(self.path).mpv, value)

    def test_failed_replace_leaves_original_and_cleans_temp(self):
        self.path.write_text('NCM_UID=11\n', encoding='utf-8')
        with mock.patch.object(env.os, 'replace', side_effect=OSError):
            with self.assertRaises(OSError):
                update_env_file(self.path, {'NCM_UID': '22'})
        self.assertEqual(self.path.read_text(), 'NCM_UID=11\n')
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_manually_quoted_windows_path_keeps_backslashes(self):
        self.path.write_text('MPV_PATH="C:\\tools\\bin"\n', encoding='utf-8')
        self.assertEqual(load_env(self.path).mpv, r'C:\tools\bin')

    def test_rejects_multiline_values(self):
        with self.assertRaises(ValueError):
            update_env_file(self.path, {'NCM_COOKIE': 'test\nINJECTED=yes'})
        self.assertFalse(self.path.exists())

    def test_reload_preserves_listener_and_cli_flags(self):
        self.path.write_text('BRIDGE_PORT=37280\nMUSIC_SOURCE=auto\n', encoding='utf-8')
        settings = load_env(self.path)
        settings.host, settings.port = '0.0.0.0', 40000
        settings.engine = 'pc'
        settings.cli_overrides['engine'] = 'pc'
        settings.no_ncm_spawn = True
        update_env_file(self.path, {'NCM_FAV_PLAYLIST_ID': 'https://music.163.com/playlist?id=99', 'MUSIC_ENGINE': 'phone'})
        settings.reload()
        self.assertEqual((settings.host, settings.port, settings.engine, settings.fav_id), ('0.0.0.0', 40000, 'pc', '99'))
        self.assertTrue(settings.no_ncm_spawn)
        self.assertEqual(settings.env_path, self.path)

    def test_shipped_example_loads_without_comment_values(self):
        settings = load_env(env.ROOT / '.env.example')
        self.assertEqual((settings.host, settings.source, settings.engine, settings.mpv), ('127.0.0.1', 'auto', 'phone', 'mpv'))
        self.assertEqual(settings.ncm_cookie, '')


class SourceTests(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(sources.urllib.request, 'urlopen')
        self.urlopen = patcher.start()
        self.addCleanup(patcher.stop)
        self.source = NcmSource('http://127.0.0.1:3000', level='lossless')

    def test_fresh_timestamp_on_get(self):
        self.urlopen.return_value = response({'code': 200})
        with mock.patch.object(sources.time, 'time_ns', return_value=123456789000000):
            self.source._request('/test', {'id': '5'}, fresh=True)
        request = self.urlopen.call_args.args[0]
        self.assertEqual(parse_qs(urlsplit(request.full_url).query), {'id': ['5'], 'timestamp': ['123456789']})
        self.assertEqual(request.get_method(), 'GET')

    def test_cookie_uses_post_and_never_url(self):
        cookie = 'TEST_FAKE=' + 'x' * 12000 + '; another=#fake'
        self.source.cookie = cookie
        self.urlopen.return_value = response({'code': 200})
        self.source._request('/song/url/v1', {'id': '5'}, fresh=True)
        request = self.urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), 'POST')
        self.assertEqual(request.get_header('Cookie'), cookie)
        self.assertEqual(request.get_header('Content-type'), 'application/x-www-form-urlencoded')
        self.assertEqual(parse_qs(request.data.decode())['cookie'], [cookie])
        self.assertNotIn('cookie', parse_qs(urlsplit(request.full_url).query))
        self.assertNotIn('TEST_FAKE', request.full_url)
        self.assertIn('timestamp=', request.full_url)

    def test_qr_states_are_not_errors(self):
        for code in (800, 801, 802, 803):
            with self.subTest(code=code):
                self.urlopen.return_value = response({'code': code, 'message': 'state', 'cookie': 'test=fake'})
                result = self.source.qr_check('test-key')
                self.assertEqual(result['code'], code)
                self.assertEqual(result['cookie'], 'test=fake')
                self.assertIn('timestamp=', self.urlopen.call_args.args[0].full_url)

    def test_cookie_posts_keep_playlist_cache_keys_distinct(self):
        self.source.cookie = 'TEST_FAKE=private'
        self.urlopen.side_effect = [response({'code': 200}), response({'code': 200})]
        self.source._request('/playlist/detail', {'id': '11'})
        self.source._request('/playlist/detail', {'id': '22'})
        queries = [parse_qs(urlsplit(call.args[0].full_url).query) for call in self.urlopen.call_args_list]
        self.assertEqual(queries, [{'id': ['11']}, {'id': ['22']}])

    def test_http_qr_state_is_decoded(self):
        self.urlopen.side_effect = urllib.error.HTTPError('http://localhost/login/qr/check', 801, 'wait', {}, response({'code': 801}))
        self.assertEqual(self.source.qr_check('test-key')['code'], 801)

    def test_qr_start_fresh_on_both_requests(self):
        self.urlopen.side_effect = [response({'data': {'unikey': 'test-key'}}),
                                   response({'data': {'qrurl': 'https://music.163.com/login', 'qrimg': 'data:image/png;base64,AA=='}})]
        self.assertEqual(self.source.qr_start()['unikey'], 'test-key')
        self.assertTrue(all('timestamp=' in call.args[0].full_url for call in self.urlopen.call_args_list))

    def test_login_status_whitelists_account_fields(self):
        self.urlopen.return_value = response({'data': {'code': 200, 'cookie': 'never-return',
            'profile': {'userId': 9, 'nickname': 'name', 'avatarUrl': 'http://cover/a', 'vipType': 11}}})
        result = self.source.login_status('TEST_FAKE=cookie')
        self.assertEqual(result, {'loggedIn': True, 'uid': '9', 'nickname': 'name', 'avatarUrl': 'https://cover/a', 'vipType': 11})
        self.assertNotIn('never-return', json.dumps(result))

    def test_logged_out_status(self):
        self.urlopen.return_value = response({'data': {'code': 200, 'account': None, 'profile': None}})
        self.assertFalse(self.source.login_status()['loggedIn'])

    def test_playlists_prefer_special_liked_type(self):
        self.urlopen.return_value = response({'playlist': [{'id': 1, 'name': 'other'},
            {'id': 2, 'name': 'liked', 'specialType': 5, 'creator': {'userId': 9}}]})
        lists = self.source.user_playlists('9')
        self.assertEqual([item['isLiked'] for item in lists], [False, True])
        self.assertEqual(lists[1]['creatorUid'], '9')

    def test_playlists_default_first_as_liked(self):
        self.urlopen.return_value = response({'playlist': [{'id': 1}]})
        self.assertTrue(self.source.user_playlists('9')[0]['isLiked'])

    def test_stream_url_https(self):
        self.urlopen.return_value = response({'data': [{'url': 'http://audio/track.mp3'}]})
        self.assertEqual(self.source.stream_url('5'), 'https://audio/track.mp3')
        self.assertIn('timestamp=', self.urlopen.call_args.args[0].full_url)

    def test_stream_falls_back_for_trial_empty_or_missing(self):
        for item in ({'url': 'https://audio/trial', 'freeTrialInfo': {'end': 30}}, {'url': None}, None):
            with self.subTest(item=item):
                self.urlopen.reset_mock()
                self.urlopen.side_effect = [response({'data': [item] if item else []}), response({'data': [{'url': 'http://audio/full'}]})]
                self.assertEqual(self.source.stream_url('5'), 'https://audio/full')
                levels = [parse_qs(urlsplit(call.args[0].full_url).query)['level'][0] for call in self.urlopen.call_args_list]
                self.assertEqual(levels, ['lossless', 'standard'])

    def test_unplayable_standard_does_not_loop(self):
        self.source.level = 'standard'
        self.urlopen.return_value = response({'data': [{'url': 'http://audio/trial', 'freeTrialInfo': {'end': 30}}]})
        self.assertIsNone(self.source.stream_url('5'))
        self.assertEqual(self.urlopen.call_count, 1)

    def test_upstream_errors_cannot_echo_cookie(self):
        self.urlopen.return_value = response({'code': 500, 'message': 'TEST_FAKE=secret', 'cookie': 'TEST_FAKE=secret'})
        with self.assertRaises(SourceError) as caught:
            self.source._request('/test')
        self.assertNotIn('TEST_FAKE', str(caught.exception))


class ProcessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manager = ncm_proc.NcmProcessManager('http://127.0.0.1:31234')
        self.manager.directory = Path(self.temp.name)
        self.addCleanup(self.manager.shutdown)

    def test_existing_service_is_never_spawned_or_owned(self):
        with mock.patch.object(self.manager, '_reachable', return_value=True), mock.patch.object(ncm_proc.subprocess, 'Popen') as popen:
            self.assertTrue(self.manager.ensure_running())
            self.assertFalse(self.manager.status()['managed'])
            popen.assert_not_called()

    def test_disabled_remote_and_missing_dependencies_do_not_spawn(self):
        with mock.patch.object(self.manager, '_reachable', return_value=False), mock.patch.object(ncm_proc.subprocess, 'Popen') as popen:
            self.assertFalse(self.manager.ensure_running())
            self.assertIn('npm install', self.manager.error)
            (self.manager.directory / 'node_modules').mkdir()
            self.manager.enabled = False
            self.assertFalse(self.manager.ensure_running())
            self.manager.enabled = True
            self.manager.url = 'http://192.168.1.50:3000'
            self.assertFalse(self.manager.ensure_running())
            popen.assert_not_called()

    def test_spawn_environment_and_shutdown(self):
        (self.manager.directory / 'node_modules').mkdir()
        proc = mock.Mock()
        proc.poll.return_value = None
        with mock.patch.object(self.manager, '_reachable', side_effect=[False, True]), \
                mock.patch.object(ncm_proc.shutil, 'which', return_value='node'), \
                mock.patch.object(ncm_proc.subprocess, 'Popen', return_value=proc) as popen, \
                mock.patch.dict(os.environ, {'NCM_COOKIE': 'TEST_FAKE=not-in-child'}):
            self.assertTrue(self.manager.ensure_running())
            kwargs = popen.call_args.kwargs
            self.assertEqual(kwargs['env']['NCM_HOST'], '127.0.0.1')
            self.assertEqual(kwargs['env']['NCM_PORT'], '31234')
            self.assertNotIn('NCM_COOKIE', kwargs['env'])
        self.manager.shutdown()
        proc.terminate.assert_called_once()
        self.assertIsNone(self.manager._logs)


class MusicTests(unittest.TestCase):
    jpeg = b'\xff\xd8\xfftest jpeg'
    png = b'\x89PNG\r\n\x1a\ntest png'
    cover_url = 'http://p3.music.126.net/abc/123.jpg?param=240y240'

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.settings = Settings({})
        with mock.patch.object(server, 'PlayQueue', return_value=PlayQueue(Path(self.temp.name) / 'state.json')), \
                mock.patch.object(server.Music, '_load_loop'):
            self.music = server.Music(self.settings)
        self.music.loader.join(1)
        self.addCleanup(self.music.stopped.set)
        self.addCleanup(self.music._cover_pool.shutdown)
        self.music._cover_dir = Path(self.temp.name) / 'covers'
        self.ncm = mock.Mock(name='fake_ncm')
        self.ncm.name = 'ncm'
        self.ncm.ping.return_value = True
        self.ncm.playlist.side_effect = lambda pid: ('list-' + pid, [{'id': pid, 'name': 'song'}])
        self.ncm.liked_playlist_id.return_value = '99'

    def load_covers(self, *urls):
        self.settings.night_id = '11'
        self.ncm.playlist.return_value = ('covers', [
            {'id': str(tid), 'cover': url} for tid, url in enumerate(urls, 1)
        ])
        self.ncm.playlist.side_effect = None
        with mock.patch.object(self.music, '_pick_source', return_value=self.ncm), \
                mock.patch.object(self.music, '_prefetch_visible_covers'), \
                mock.patch.object(self.music, '_prefetch_all_covers'):
            self.music.load()

    def test_rotating_cdn_covers_share_disk_file_and_prefetch(self):
        rotated = 'https://p4.music.126.net/abc/123.jpg?param=240y240'
        digest = hashlib.sha1(b'music.126.net/abc/123.jpg?param=240y240').hexdigest()[:20]
        disk = self.music._cover_disk_path(self.cover_url)
        self.assertEqual(disk, self.music._cover_dir / f'{digest}.img')
        self.assertEqual(self.music._cover_disk_path(rotated), disk)
        self.assertEqual(self.music._cover_disk_path(rotated.replace('p4.', '')), disk)
        self.assertNotEqual(self.music._cover_disk_path(rotated.replace('240y240', '480y480')), disk)
        self.assertNotEqual(self.music._cover_disk_path(rotated.replace('p4.', 'not-')), disk)
        self.assertNotEqual(self.music._cover_disk_path('http://images.test/a'),
                            self.music._cover_disk_path('https://images.test/a'))

        self.load_covers(self.cover_url, rotated)
        cover = f'/music/cover/1?v={digest[:12]}'
        self.assertEqual({track['cover'] for track in self.music.queue.pools['night']},
                         {cover, f'/music/cover/2?v={digest[:12]}'})
        with mock.patch.object(server.urllib.request, 'urlopen', return_value=io.BytesIO(self.jpeg)) as fetch:
            with mock.patch.object(self.music._cover_pool, 'submit', side_effect=lambda worker: worker()), \
                    mock.patch.object(self.music, 'cover_bytes', wraps=self.music.cover_bytes) as prefetch:
                self.music._prefetch_all_covers()
            prefetch.assert_called_once_with('1')
            self.load_covers(rotated)
            self.assertEqual(self.music.queue.current()['cover'], cover)
            self.music._cover_cache.clear()
            self.assertEqual(self.music.cover_bytes('1'), (self.jpeg, 'image/jpeg'))
        fetch.assert_called_once()
        self.assertEqual(list(self.music._cover_dir.iterdir()), [disk])

    def test_cover_reload_serves_new_image_at_versioned_http_url(self):
        class TestHandler(server.Handler):
            music = self.music

        with server.ThreadingHTTPServer(('127.0.0.1', 0), TestHandler) as httpd:
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            connection = http.client.HTTPConnection('127.0.0.1', httpd.server_port, timeout=5)
            try:
                urls = (self.cover_url, 'https://p3.music.126.net/abc/replacement.png')
                with mock.patch.object(server.urllib.request, 'urlopen',
                                       side_effect=[io.BytesIO(self.jpeg), io.BytesIO(self.png)]) as fetch:
                    for url, data, ctype in zip(urls, (self.jpeg, self.png), ('image/jpeg', 'image/png')):
                        self.load_covers(url)
                        versioned_url = self.music.queue.current()['cover']
                        digest = self.music._cover_disk_path(url).stem
                        self.assertEqual(versioned_url, f'/music/cover/1?v={digest[:12]}')
                        connection.request('GET', versioned_url)
                        result = connection.getresponse()
                        self.assertEqual(result.status, 200)
                        self.assertEqual(result.getheader('Content-Type'), ctype)
                        self.assertEqual(result.getheader('Cache-Control'), 'max-age=86400')
                        self.assertEqual(result.read(), data)
                        self.assertEqual(list(self.music._cover_cache), [digest])
                self.assertEqual([call.args[0].full_url for call in fetch.call_args_list], list(urls))
                self.load_covers(None)
                self.assertIsNone(self.music.cover_bytes('1'))
                self.assertFalse(self.music._cover_cache)
            finally:
                connection.close()
                httpd.shutdown()
                thread.join(5)

    def test_invalid_upstream_covers_are_not_cached(self):
        self.load_covers(self.cover_url)
        disk = self.music._cover_disk_path(self.cover_url)
        for data in (b'', b'<html>upstream error</html>', b'RIFF\x04\x00\x00\x00WAVE'):
            with self.subTest(data=data):
                upstream = io.BytesIO(data)
                upstream.headers = {'Content-Type': 'image/jpeg'}
                with mock.patch.object(server.urllib.request, 'urlopen', return_value=upstream):
                    self.assertIsNone(self.music.cover_bytes('1'))
                self.assertFalse(self.music._cover_cache)
                self.assertFalse(disk.exists())

    def test_corrupt_disk_covers_are_removed_and_replaced(self):
        self.load_covers(self.cover_url)
        disk = self.music._cover_disk_path(self.cover_url)
        disk.parent.mkdir()
        for corrupt, valid, ctype in (
            (b'', b'GIF87atest', 'image/gif'),
            (b'<html>bad cache</html>', b'GIF89atest', 'image/gif'),
            (b'RIFF\x04\x00\x00\x00WAVE', b'RIFF\x04\x00\x00\x00WEBP', 'image/webp'),
        ):
            with self.subTest(corrupt=corrupt):
                self.music._cover_cache.clear()
                disk.write_bytes(corrupt)

                def fetch_cover(*args, **kwargs):
                    self.assertFalse(disk.exists())
                    return io.BytesIO(valid)

                with mock.patch.object(server.urllib.request, 'urlopen', side_effect=fetch_cover) as fetch:
                    self.assertEqual(self.music.cover_bytes('1'), (valid, ctype))
                fetch.assert_called_once()
                self.assertEqual(disk.read_bytes(), valid)
                self.music._cover_cache.clear()
                with mock.patch.object(server.urllib.request, 'urlopen') as fetch:
                    self.assertEqual(self.music.cover_bytes('1'), (valid, ctype))
                fetch.assert_not_called()

    def test_concurrent_cover_fetches_use_unique_temp_files(self):
        self.load_covers(self.cover_url)
        disk = self.music._cover_disk_path(self.cover_url)
        both_fetching = threading.Barrier(2)

        def fetch_cover(*args, **kwargs):
            both_fetching.wait(timeout=5)
            return io.BytesIO(self.jpeg)

        with mock.patch.object(server.urllib.request, 'urlopen', side_effect=fetch_cover), \
                mock.patch.object(server.os, 'replace', wraps=os.replace) as replace, \
                ThreadPoolExecutor(max_workers=2) as pool:
            calls = [pool.submit(self.music.cover_bytes, '1') for _ in range(2)]
            self.assertEqual([call.result(timeout=10) for call in calls], [(self.jpeg, 'image/jpeg')] * 2)
        temps = [call.args[0] for call in replace.call_args_list]
        self.assertEqual(len(set(temps)), 2)
        self.assertTrue(all(path.suffix == '.part' and path.parent == disk.parent for path in temps))
        self.assertEqual(list(disk.parent.iterdir()), [disk])
        self.assertEqual(disk.read_bytes(), self.jpeg)

    def test_cover_write_failure_cleans_temp_file(self):
        self.load_covers(self.cover_url)
        with mock.patch.object(server.urllib.request, 'urlopen', return_value=io.BytesIO(self.jpeg)), \
                mock.patch.object(server.os, 'replace', side_effect=OSError):
            self.assertEqual(self.music.cover_bytes('1'), (self.jpeg, 'image/jpeg'))
        self.assertEqual(list(self.music._cover_dir.iterdir()), [])

    def test_in_flight_download_cannot_restore_old_cover_after_reload(self):
        self.load_covers(self.cover_url)
        fetching = threading.Event()
        finish = threading.Event()

        def fetch_cover(*args, **kwargs):
            fetching.set()
            if not finish.wait(timeout=5):
                raise TimeoutError('cover reload did not finish')
            return io.BytesIO(self.jpeg)

        with mock.patch.object(server.urllib.request, 'urlopen', side_effect=fetch_cover), \
                ThreadPoolExecutor(max_workers=1) as pool:
            old_cover = pool.submit(self.music.cover_bytes, '1')
            self.assertTrue(fetching.wait(timeout=5))
            self.load_covers('https://p3.music.126.net/abc/new.png')
            finish.set()
            self.assertIsNone(old_cover.result(timeout=5))
        self.assertFalse(self.music._cover_disk_path(self.cover_url).exists())
        self.assertFalse(self.music._cover_cache)

    def test_prunes_cover_files_only_on_clean_ncm_load_with_covers(self):
        referenced = self.music._cover_disk_path(self.cover_url)
        self.music._cover_dir.mkdir()
        orphan = self.music._cover_disk_path('https://p4.music.126.net/abc/old.jpg')
        stale_temp = self.music._cover_dir / 'stale.part'
        other_file = self.music._cover_dir / 'keep.txt'
        for path in (referenced, orphan, stale_temp, other_file):
            path.write_bytes(self.jpeg)

        self.settings.night_id, self.settings.fav_id = '11', '22'
        self.ncm.playlist.side_effect = [
            SourceError('offline'), ('covers', [{'id': '1', 'cover': self.cover_url}])
        ]
        with mock.patch.object(self.music, '_pick_source', return_value=self.ncm), \
                mock.patch.object(self.music, '_prefetch_visible_covers'), \
                mock.patch.object(self.music, '_prefetch_all_covers'):
            self.music.load()
        self.assertIn('offline', self.music.error)
        self.assertEqual(set(self.music._cover_dir.iterdir()), {referenced, orphan, stale_temp, other_file})

        self.settings.fav_id = ''
        self.load_covers()
        self.assertEqual(set(self.music._cover_dir.iterdir()), {referenced, orphan, stale_temp, other_file})
        self.load_covers(self.cover_url)
        self.assertIsNone(self.music.error)
        self.assertEqual(set(self.music._cover_dir.iterdir()), {referenced, other_file})

    def test_auto_accepts_any_configured_id(self):
        for key in ('night_id', 'fav_id', 'uid'):
            with self.subTest(key=key), mock.patch.object(server, 'NcmSource', return_value=self.ncm), \
                    mock.patch.object(self.music.ncm_process, 'ensure_running'):
                self.settings.night_id = self.settings.fav_id = self.settings.uid = ''
                setattr(self.settings, key, '11')
                self.assertIs(self.music._pick_source(), self.ncm)

    def test_single_playlist_keeps_other_pool_empty(self):
        for mode in ('night', 'fav'):
            with self.subTest(mode=mode), mock.patch.object(self.music, '_pick_source', return_value=self.ncm):
                self.settings.night_id = '11' if mode == 'night' else ''
                self.settings.fav_id = '22' if mode == 'fav' else ''
                self.music.load()
                other = 'fav' if mode == 'night' else 'night'
                self.assertEqual(len(self.music.queue.pools[mode]), 1)
                self.assertEqual(self.music.queue.pools[other], [])
                self.assertIn('未配置', self.music.queue.names[other])
                self.assertEqual(self.music.source.name, 'ncm')

    def test_uid_only_loads_liked_and_switches_to_populated_mode(self):
        self.settings.uid = '88'
        with mock.patch.object(self.music, '_pick_source', return_value=self.ncm):
            self.music.load()
        self.assertEqual(self.music.queue.mode, 'fav')
        self.assertEqual(self.music.queue.current()['id'], '99')
        self.assertEqual(self.music.queue.pools['night'], [])

    def test_failure_falls_back_without_changing_configured_source(self):
        self.settings.source, self.settings.night_id = 'ncm', '11'
        self.ncm.playlist.side_effect = SourceError('offline')
        with mock.patch.object(self.music, '_pick_source', return_value=self.ncm):
            self.music.load()
        self.assertEqual(self.music.source.name, 'mock')
        self.assertEqual(self.settings.source, 'ncm')
        self.assertTrue(self.music.error)

    def test_one_failed_playlist_does_not_discard_the_other(self):
        self.settings.night_id, self.settings.fav_id = '11', '22'
        self.ncm.playlist.side_effect = [SourceError('private'), ('favorites', [{'id': '22'}])]
        with mock.patch.object(self.music, '_pick_source', return_value=self.ncm):
            self.music.load()
        self.assertEqual(self.music.source.name, 'ncm')
        self.assertEqual(self.music.queue.pools['night'], [])
        self.assertEqual(len(self.music.queue.pools['fav']), 1)
        self.assertIn('private', self.music.error)

    def test_all_unplayable_tracks_stop_pc_playback(self):
        self.music.queue.set_pool('night', 'unplayable', [{'id': '1'}, {'id': '2'}])
        self.music.queue.report(playing=True)
        self.music.engine = mock.Mock()
        with mock.patch.object(self.music, '_url', return_value=None) as get_url:
            self.music._play_current()
        self.assertEqual(get_url.call_count, 2)
        self.assertFalse(self.music.queue.playing)
        self.music.engine.stop.assert_called_once()

    def test_config_reload_replaces_pc_engine_and_loads_immediately(self):
        path = Path(self.temp.name) / 'bridge.env'
        path.write_text('MUSIC_SOURCE=mock\nMUSIC_ENGINE=phone\nNCM_LEVEL=standard\n', encoding='utf-8')
        self.settings.env_path = path
        old_engine = mock.Mock()
        self.music.engine = old_engine
        with mock.patch.dict(os.environ, {}, clear=True):
            self.music.reload_config()
        old_engine.shutdown.assert_called_once()
        self.assertIsNone(self.music.engine)
        self.assertEqual(self.settings.ncm_level, 'standard')
        self.assertEqual(self.music.status, 'ready')


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name) / 'bridge.env'
        cls.path.write_text('MUSIC_SOURCE=mock\n', encoding='utf-8')
        with mock.patch.object(server, 'PlayQueue', return_value=PlayQueue(Path(cls.temp.name) / 'state.json')), \
                mock.patch.object(server.Music, '_load_loop'):
            cls.music = server.Music(Settings({'MUSIC_SOURCE': 'mock'}, cls.path))
        cls.music.loader.join(1)
        cls.music.load()

        class TestHandler(server.Handler):
            music = cls.music
            peer = None

            def _ncm_guard(self):
                if self.peer:
                    self.client_address = (self.peer, 12345)
                return super()._ncm_guard()

        cls.handler = TestHandler
        cls.httpd = server.ThreadingHTTPServer(('127.0.0.1', 0), TestHandler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(2)
        cls.music.stopped.set()
        cls.music.ncm_process.shutdown()
        cls.temp.cleanup()

    def setUp(self):
        self.handler.peer = None
        self.music.s.source = 'mock'
        self.music.s.ncm_cookie = 'TEST_FAKE=private'

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.httpd.server_port, timeout=5)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            result = connection.getresponse()
            return result.status, dict(result.getheaders()), result.read().decode('utf-8')
        finally:
            connection.close()

    def test_loopback_helper(self):
        for address in ('127.0.0.1', '::1', '::ffff:127.0.0.1'):
            self.assertTrue(server.is_loopback(address))
        self.assertFalse(server.is_loopback('192.168.1.50'))

    def test_all_setup_routes_and_options_deny_non_loopback(self):
        self.handler.peer = '192.168.1.50'
        for method, path in [('GET', '/ncm/setup'), ('HEAD', '/ncm/setup'), ('GET', '/ncm/api/status'),
                ('POST', '/ncm/api/qr/start'), ('GET', '/ncm/api/qr/check?key=test'), ('GET', '/ncm/api/playlists'),
                ('POST', '/ncm/api/save'), ('POST', '/ncm/api/logout'), ('OPTIONS', '/ncm/api/save'),
                ('PUT', '/ncm/api/save'), ('DELETE', '/ncm/api/logout')]:
            with self.subTest(method=method, path=path):
                self.assertEqual(self.request(method, path)[0], 403)

    def test_setup_page_and_mock_stream_remain_available(self):
        self.assertIn('网易云音乐配置', self.request('GET', '/ncm/setup')[2])
        status, headers, _ = self.request('GET', '/music/state')
        self.assertEqual(status, 200)
        self.assertEqual(headers['Access-Control-Allow-Origin'], '*')
        self.assertEqual(self.request('GET', '/api/local-assets/mindscapes')[0], 200)

    def test_mock_audio_and_local_static_byte_ranges(self):
        connection = http.client.HTTPConnection('127.0.0.1', self.httpd.server_port, timeout=5)
        try:
            connection.request('GET', '/music/stream/n0', headers={'Range': 'bytes=0-3'})
            result = connection.getresponse()
            self.assertEqual(result.status, 206)
            self.assertEqual(result.read(), b'RIFF')
            self.assertEqual(result.getheader('Content-Type'), 'audio/wav')
        finally:
            connection.close()
        fixture = Path(self.temp.name) / 'asset.txt'
        fixture.write_text('fixture', encoding='utf-8')
        with mock.patch.dict(server.STATIC, {'local-assets': fixture.parent}):
            status, headers, text = self.request('GET', '/local-assets/asset.txt', headers={'Range': 'bytes=0-2'})
            self.assertEqual((status, text), (206, 'fix'))
            self.assertEqual(headers['Content-Range'], 'bytes 0-2/7')
            self.assertEqual(self.request('GET', '/local-assets/../outside.txt')[0], 404)

    def test_cross_origin_setup_is_forbidden(self):
        self.assertEqual(self.request('POST', '/ncm/api/logout', headers={'Origin': 'https://other.test'})[0], 403)
        self.assertEqual(self.request('GET', '/ncm/setup', headers={'Host': 'rebinding.test'})[0], 403)

    def test_status_and_music_never_include_cookie(self):
        with mock.patch.object(self.music.ncm_process, 'ensure_running'), \
                mock.patch.object(self.music.ncm_process, '_reachable', return_value=False):
            for path in ('/ncm/api/status', '/healthz', '/music/state'):
                status, headers, text = self.request('GET', path)
                self.assertEqual(status, 200)
                self.assertNotIn('TEST_FAKE=private', text)
                if path.startswith('/ncm/'):
                    self.assertNotIn('Access-Control-Allow-Origin', headers)
                    self.assertEqual(headers['Cache-Control'], 'no-store')
                    self.assertTrue(json.loads(text)['account']['hasCookie'])

    def test_qr_success_persists_cookie_but_never_returns_it(self):
        fake = mock.Mock()
        fake.qr_check.return_value = {'code': 803, 'message': '登录成功', 'cookie': 'TEST_FAKE=qr; another=#value'}
        fake.login_status.return_value = {'loggedIn': True, 'uid': '88', 'nickname': 'tester', 'avatarUrl': '', 'vipType': 0}
        with mock.patch.object(server, 'NcmSource', return_value=fake), \
                mock.patch.object(self.music.ncm_process, 'ensure_running'), mock.patch.dict(os.environ, {}, clear=True):
            status, _, text = self.request('GET', '/ncm/api/qr/check?key=test-key')
        self.assertEqual(status, 200)
        self.assertNotIn('TEST_FAKE', text)
        self.assertEqual(json.loads(text)['account']['uid'], '88')
        settings = load_env(self.path)
        self.assertEqual(settings.ncm_cookie, fake.qr_check.return_value['cookie'])
        self.assertEqual(self.music.s.uid, '88')

    def test_save_normalizes_and_reloads_then_logout_clears_cookie(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(self.music.ncm_process, '_reachable', return_value=False):
            payload = json.dumps({'nightId': 'https://music.163.com/#/playlist?id=12', 'favId': '',
                                  'uid': 'https://music.163.com/user/home?id=88', 'source': 'mock', 'level': 'standard'})
            status, _, text = self.request('POST', '/ncm/api/save', payload, {'Content-Type': 'application/json'})
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(text)['config']['nightId'], '12')
            self.assertEqual(self.music.s.ncm_level, 'standard')
            self.assertEqual(self.request('POST', '/ncm/api/logout')[0], 200)
            self.assertEqual(load_env(self.path).ncm_cookie, '')

    def test_save_rejects_invalid_fields_and_newline_injection(self):
        for value in ({'source': 'bad'}, {'nightId': 'not-an-id'}, {'mpvPath': 'mpv\nNCM_UID=1'}, {'NCM_COOKIE': 'fake'}):
            with self.subTest(value=value):
                self.assertEqual(self.request('POST', '/ncm/api/save', json.dumps(value), {'Content-Type': 'application/json'})[0], 400)


if __name__ == '__main__':
    unittest.main()
