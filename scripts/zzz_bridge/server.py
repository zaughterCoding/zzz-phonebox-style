"""The HTTP side of the bridge.

  GET  /healthz                     what is running (no secrets)
  GET  /assets/<path>               the theme's local files (images, fonts, avatars) for the sandboxed widgets
  GET  /local-assets/<path>         the private, git-ignored material library (never redistributed);
                                    ?w=<width> serves a cached copy with Pillow; &blur=1 pre-blurs it
  GET  /api/local-assets/mindscapes {"files": ["local-assets/mindscapes/<file>", ...], "scaled": bool, "preblur": bool}
  GET  /api/local-assets/tickets    {"months": {"1": "local-assets/check-in-tickets-v2/<file>", ...}}
  GET  /api/phone/battery          Android phone battery reading via adb
  GET  /api/quotas/antigravity     Antigravity quota provider via agy
  GET  /music/state                 queue snapshot
  POST /music/mode?m=night|fav      switch playlist tab
  POST /music/play?id=<track>       play a slot disc
  POST /music/next | /music/prev
  POST /music/ended?id=<track>      the phone's <audio> finished (or failed: &skip=1); ignored if not the current song
  POST /music/toggle                play / pause
  POST /music/report?pos=<s>&playing=0|1   the phone's position, so a rebuilt widget resumes
  POST /music/reload                fetch the playlists again
  GET  /music/stream/<id>           302 to a fresh song URL (mock: a generated WAV)
  GET  /music/mock-cover/<id>.svg
  GET  /preview/… /dist/… /mock/…   the desktop preview (read-only)
  GET  /api/profile                 home name, avatar + mindscape interval set in the launcher (the widgets poll it)
  GET  /launcher/  /launcher/api/*  local launcher page: PhoneBox address, profile, rebuild, adb (loopback only)

Every answer carries CORS headers: a Custom HTML widget runs in an opaque origin ("null").
"""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
import hashlib
import json
import re
import mimetypes
import os
import socket
import subprocess
from pathlib import Path
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import launcher, scaled
from .env import ROOT, parse_playlist_id, parse_uid, update_env_file
from .ncm_proc import NcmProcessManager
from .playqueue import PlayQueue
from .sources import MockSource, NcmSource, SourceError
from .telemetry import AntigravityQuotaMonitor, PhoneBatteryMonitor, _resolve_adb

mimetypes.add_type('image/apng', '.apng')
mimetypes.add_type('image/webp', '.webp')
mimetypes.add_type('video/webm', '.webm')
mimetypes.add_type('font/woff2', '.woff2')
mimetypes.add_type('font/ttf', '.ttf')
mimetypes.add_type('application/json', '.json')
mimetypes.add_type('text/javascript', '.js')

STATIC = {'assets': ROOT / 'assets', 'local-assets': ROOT / 'local-assets',
          'preview': ROOT / 'preview', 'dist': ROOT / 'dist', 'mock': ROOT / 'mock'}

IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.webp'}
SCALED_CACHE = ROOT / 'local-assets' / '.scaled-cache'
MINDSCAPE_SPECS = ((1280, False), (240, True))
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
          'July', 'August', 'September', 'October', 'November', 'December']


def local_mindscapes():
    """local-assets/mindscapes2/* (preferred) or mindscapes/* images, sorted, as paths relative to ROOT."""
    for folder in ('mindscapes2', 'mindscapes'):
        d = ROOT / 'local-assets' / folder
        if not d.is_dir():
            continue
        files = [f'local-assets/{folder}/{f.name}' for f in sorted(d.iterdir(), key=lambda f: f.name.lower())
                 if f.is_file() and f.suffix.lower() in IMAGE_EXT]
        if files:
            return files
    return []


def local_tickets():
    """{"1": "local-assets/check-in-tickets-v2/...January 2026.png", ...}; the newest year wins for a repeated month."""
    d = ROOT / 'local-assets' / 'check-in-tickets-v2'
    out, years = {}, {}
    if not d.is_dir():
        return out
    for f in sorted(d.iterdir(), key=lambda f: f.name):
        if not f.is_file() or f.suffix.lower() not in IMAGE_EXT:
            continue
        for i, name in enumerate(MONTHS, 1):
            if re.search(rf'\b{name}\b', f.name, re.I):
                y = re.search(r'(19|20)\d\d', f.name)
                y = int(y.group(0)) if y else 0
                if str(i) not in out or y >= years[str(i)]:
                    out[str(i)], years[str(i)] = f'local-assets/check-in-tickets-v2/{f.name}', y
                break
    return out


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def is_loopback(address):
    return address in ('127.0.0.1', '::1', '::ffff:127.0.0.1')


def _cover_cache_key(url):
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ''
    if host == 'music.126.net' or host.endswith('.music.126.net'):
        return urllib.parse.urlunsplit(('', '', 'music.126.net' + parts.path, parts.query, ''))
    return parts.geturl()


def _cover_digest(url):
    return hashlib.sha1(_cover_cache_key(url).encode('utf-8')).hexdigest()[:20]


def _cover_image_type(data):
    if data.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return 'image/webp'
    if data.startswith((b'GIF87a', b'GIF89a')):
        return 'image/gif'
    return None


class Music:
    def __init__(self, settings):
        self.s = settings
        self.config_lock = threading.RLock()
        self.stopped = threading.Event()
        self.ncm_process = NcmProcessManager(settings.ncm_base, enabled=not settings.no_ncm_spawn and settings.source != 'mock')
        self.queue = PlayQueue(ROOT / 'scripts' / 'zzz_bridge' / '.state.json')
        self.source = MockSource()
        self.status = 'loading'
        self.error = None
        self.engine = None
        self._engine_path = settings.mpv
        self._media_lock = threading.Lock()
        self._cover_urls = {}
        self._cover_cache = OrderedDict()
        self._cover_dir = ROOT / 'local-assets' / '.cover-cache'
        self._cover_pool = ThreadPoolExecutor(max_workers=4)
        self._stream_cache = {}
        if settings.engine == 'pc':
            from .mpv_engine import MpvEngine
            self.engine = MpvEngine(settings.mpv, self._ended_on_pc, log)
        self.loader = threading.Thread(target=self._load_loop, daemon=True)
        self.loader.start()

    # ------------------------------------------------------------------ loading
    def _pick_source(self):
        s = self.s
        if s.source == 'mock':
            return MockSource()
        self.ncm_process.ensure_running()
        ncm = NcmSource(s.ncm_base, s.ncm_cookie, s.ncm_level)
        if s.source == 'ncm' or (s.source == 'auto' and (s.night_id or s.fav_id or s.uid) and ncm.ping()):
            return ncm
        if s.source == 'auto' and (s.night_id or s.fav_id or s.uid):
            log(f'NeteaseCloudMusicApi not reachable at {s.ncm_base}: using mock songs')
        return MockSource()

    def load(self):
        with self.config_lock:
            if self.stopped.is_set():
                return
            self.status = 'loading'
            src = self._pick_source()
            errors = []
            ids = {'night': self.s.night_id, 'fav': self.s.fav_id}
            if src.name == 'ncm' and not ids['fav'] and self.s.uid:
                try:
                    ids['fav'] = src.liked_playlist_id(self.s.uid)
                except SourceError as e:
                    errors.append(str(e))
            if src.name == 'mock':
                ids = {'night': 'mock-night', 'fav': 'mock-fav'}
                if self.s.source != 'mock' and (self.s.night_id or self.s.fav_id or self.s.uid):
                    errors.append('NCM API unavailable (showing mock songs)')
            pools = {}
            for mode, pid in ids.items():
                pools[mode] = (('夜鹿歌单' if mode == 'night' else '喜爱歌单') + ' · 未配置', [])
                if pid:
                    try:
                        pools[mode] = src.playlist(pid)
                    except SourceError as e:
                        pools[mode] = (('夜鹿歌单' if mode == 'night' else '喜爱歌单') + ' · 加载失败', [])
                        errors.append(str(e))
            if src.name == 'ncm' and errors and not any(tracks for _, tracks in pools.values()):
                src = MockSource()
                pools = {mode: src.playlist('mock-' + mode) for mode in ('night', 'fav')}
                errors.append('showing mock songs; reload to retry NCM')
            cover_urls = {}
            cover_digests = {}
            if src.name == 'ncm':
                cover_urls = {t['id']: t['cover'] for _, tracks in pools.values() for t in tracks if t.get('cover')}
                cover_digests = {tid: _cover_digest(url) for tid, url in cover_urls.items()}
                for mode, (name, tracks) in pools.items():
                    rewritten = []
                    for t in tracks:
                        item = dict(t)
                        if item.get('cover'):
                            digest = cover_digests[item['id']]
                            item['cover'] = f'/music/cover/{item["id"]}?v={digest[:12]}'
                        rewritten.append(item)
                    pools[mode] = (name, rewritten)
            referenced_digests = set(cover_digests.values())
            with self._media_lock:
                self._cover_urls = cover_urls
                for digest in self._cover_cache.keys() - referenced_digests:
                    del self._cover_cache[digest]
                if src.name == 'ncm':
                    self._stream_cache.clear()
                    if not errors and cover_urls:
                        self._prune_cover_files(referenced_digests)
            with self.queue.lock:
                for mode, (name, tracks) in pools.items():
                    self.queue.set_pool(mode, name, tracks)
                if not self.queue.pools[self.queue.mode]:
                    other = 'fav' if self.queue.mode == 'night' else 'night'
                    if self.queue.pools[other]:
                        self.queue.set_mode(other)
                self.source, self.status, self.error = src, 'ready', '; '.join(errors) or None
            if src.name == 'ncm':
                self._prefetch_visible_covers()
                self._prefetch_all_covers()
            counts = self.queue.snapshot()['playlists']
            log(f'music: {src.name}, night {counts["night"]["count"]} songs, fav {counts["fav"]["count"]} songs')

    def reload_config(self):
        with self.config_lock:
            self.s.reload()
            if self.ncm_process.url != self.s.ncm_base:
                self.ncm_process.shutdown()
                self.ncm_process = NcmProcessManager(self.s.ncm_base)
            self.ncm_process.enabled = not self.s.no_ncm_spawn and self.s.source != 'mock'
            if self.engine and (self.s.engine != 'pc' or self._engine_path != self.s.mpv):
                self.engine.shutdown()
                self.engine = None
            if self.s.engine == 'pc' and not self.engine:
                from .mpv_engine import MpvEngine
                self.engine = MpvEngine(self.s.mpv, self._ended_on_pc, log)
                self._engine_path = self.s.mpv
            self.load()
            if self.engine:
                if self.queue.playing:
                    self._play_current(resume=True)
                else:
                    self.engine.stop()
            self.queue.save()

    def _load_loop(self):
        while not self.stopped.is_set():
            with self.config_lock:
                if self.stopped.is_set():
                    return
                self.load()
                if self.engine and self.queue.playing:
                    self._play_current(resume=True)
            self.stopped.wait(1800 if self.status == 'ready' and not self.error else 60)

    def _cover_disk_path(self, url):
        return self._cover_dir / f'{_cover_digest(url)}.img'

    def _prune_cover_files(self, digests):
        with suppress(OSError):
            for path in self._cover_dir.iterdir():
                if path.suffix == '.part' or (path.suffix == '.img' and path.stem not in digests):
                    with suppress(OSError):
                        path.unlink()

    def _prefetch_visible_covers(self):
        snap = self.queue.snapshot()
        tids = [t['id'] for t in ([snap.get('current')] + (snap.get('slots') or [])) if t and t.get('id')]
        for tid in tids:
            if not self.stopped.is_set():
                self._cover_pool.submit(self.cover_bytes, tid)

    def _prefetch_all_covers(self):
        with self._media_lock:
            seen, tids = set(), []
            for tid, url in self._cover_urls.items():
                key = _cover_cache_key(url)
                if key not in seen:
                    seen.add(key)
                    tids.append(tid)
        def worker():
            for tid in tids:
                if self.stopped.is_set():
                    return
                self.cover_bytes(tid)
        self._cover_pool.submit(worker)

    def cover_bytes(self, tid):
        with self._media_lock:
            url = self._cover_urls.get(tid)
            if not url:
                return None
            disk = self._cover_disk_path(url)
            digest = disk.stem
            if digest in self._cover_cache:
                self._cover_cache.move_to_end(digest)
                return self._cover_cache[digest]
            with suppress(OSError):
                data = disk.read_bytes()
                ctype = _cover_image_type(data)
                if ctype:
                    self._remember_cover(digest, data, ctype)
                    return data, ctype
                disk.unlink()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as r:
                data = r.read()
        except Exception:
            return None
        ctype = _cover_image_type(data)
        if not ctype:
            return None
        with self._media_lock:
            current_url = self._cover_urls.get(tid)
            if not current_url or _cover_digest(current_url) != digest:
                return None
            # Keep writes and pruning under the same lock so pruning can't remove an active temp file.
            self._write_cover(disk, data)
            self._remember_cover(digest, data, ctype)
        return data, ctype

    def _write_cover(self, disk, data):
        tmp = None
        try:
            self._cover_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=self._cover_dir, suffix='.part', delete=False) as handle:
                tmp = Path(handle.name)
                handle.write(data)
            os.replace(tmp, disk)
        except OSError:
            pass
        finally:
            if tmp is not None:
                with suppress(OSError):
                    tmp.unlink(missing_ok=True)

    def _remember_cover(self, digest, data, ctype):
        self._cover_cache[digest] = (data, ctype)
        self._cover_cache.move_to_end(digest)
        if len(self._cover_cache) > 200:
            self._cover_cache.popitem(last=False)

    def resolve_stream_url(self, tid, force=False):
        now = time.monotonic()
        if not force:
            with self._media_lock:
                hit = self._stream_cache.get(tid)
                if hit and hit[1] > now:
                    return hit[0]
        target = self.source.stream_url(tid)
        if target:
            with self._media_lock:
                self._stream_cache[tid] = (target, now + 300)
                if len(self._stream_cache) > 200:
                    oldest = min(self._stream_cache, key=lambda k: self._stream_cache[k][1])
                    self._stream_cache.pop(oldest, None)
        return target

    # ------------------------------------------------------------------ pc engine
    def _url(self, tid, base=''):
        if self.source.name == 'mock':
            return f'http://127.0.0.1:{self.s.port}/music/stream/{tid}'
        return self.source.stream_url(tid)

    def _play_current(self, resume=False):
        with self.config_lock:
            return self._play_current_locked(resume)

    def _play_current_locked(self, resume=False):
        # Bound retries when every song is unavailable, rather than recursing forever.
        for _ in range(len(self.queue.pools[self.queue.mode])):
            cur = self.queue.current()
            if not cur or not self.engine:
                return
            try:
                url = self._url(cur['id'])
                if url:
                    self.engine.load(cur['id'], url, self.queue.position if resume else 0)
                    self.queue.report(playing=True)
                    return
            except SourceError as e:
                self.error = str(e)
            except (OSError, RuntimeError):
                self.error = 'mpv could not start or accept playback; check MPV_PATH'
                break
            self.queue.next()
            resume = False
        self.queue.report(playing=False)
        if self.engine:
            self.engine.stop()

    def _ended_on_pc(self, tid):
        with self.config_lock:
            if self.stopped.is_set():
                return
            cur = self.queue.current()
            if cur and cur['id'] == tid:
                self.queue.next()
                self._play_current()
                self.queue.save()

    # ------------------------------------------------------------------ API
    def state(self):
        with self.queue.lock:
            snap = self.queue.snapshot()
            snap.update(source=self.source.name, status=self.status, error=self.error)
        engine = self.engine
        if engine:
            st = engine.state
            snap['position'] = round(st['position'], 1)
            snap['duration'] = round(st['duration'], 1)
            snap['playing'] = not st['paused'] and not st['idle']
        snap['engine'] = 'pc' if engine else 'phone'
        return snap

    def act(self, action, q):
        with self.config_lock:
            return self._act_locked(action, q)

    def _act_locked(self, action, q):
        qu = self.queue
        changed = True
        if action == 'mode':
            qu.set_mode(q.get('m', ''))
        elif action == 'play':
            changed = qu.play(q.get('id', ''))
        elif action == 'next':
            qu.next(); qu.report(playing=True)
        elif action == 'prev':
            qu.prev(); qu.report(playing=True)
        elif action == 'ended':
            cur = qu.current()
            changed = bool(cur and cur['id'] == q.get('id'))
            if changed:
                qu.next(); qu.report(playing=True)
        elif action == 'toggle':
            if self.engine:
                if self.engine.loaded:
                    qu.report(playing=self.engine.toggle())
                else:
                    self._play_current(resume=True)
                changed = False
            else:
                qu.report(playing=not qu.playing)
        elif action == 'report':
            pos = q.get('pos')
            qu.report(position=float(pos) if pos else None, playing=q.get('playing') == '1' if 'playing' in q else None)
            changed = False
        elif action == 'reload':
            threading.Thread(target=self.load, daemon=True).start()
            changed = False
        else:
            return None
        if changed and self.source.name == 'ncm':
            self._prefetch_visible_covers()
        if changed and self.engine and action in ('mode', 'play', 'next', 'prev'):
            self._play_current()
        qu.save()
        return self.state()


class Handler(BaseHTTPRequestHandler):
    music: Music = None
    phone_battery: PhoneBatteryMonitor
    antigravity_quota: AntigravityQuotaMonitor
    server_version = 'zzz-bridge/1.0'

    def log_message(self, fmt, *args):  # quiet: only errors
        pass

    def parse_request(self):
        if not super().parse_request():
            return False
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        # Guard before method dispatch, including unsupported verbs on setup endpoints.
        return self._ncm_guard() if self._is_ncm_path(path) or self._is_launcher_path(path) else True

    def _cors(self):
        if getattr(self, '_ncm_request', False):
            return
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Allow-Private-Network', 'true')

    def _send(self, code, body=b'', ctype='application/json; charset=utf-8', extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        elif isinstance(body, str):
            body = body.encode('utf-8')
        extra = dict(extra or {})
        if getattr(self, '_ncm_request', False):
            extra.update({'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
                          'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY'})
        # byte ranges: <audio>/<video> can only seek when the server answers them
        rng = self.headers.get('Range', '') if code == 200 else ''
        m = re.match(r'bytes=(\d*)-(\d*)$', rng.strip())
        if m and body and (m.group(1) or m.group(2)):
            size = len(body)
            if m.group(1):
                start, end = int(m.group(1)), int(m.group(2) or size - 1)
            else:
                start, end = max(0, size - int(m.group(2))), size - 1
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self._cors()
                self.send_header('Content-Range', f'bytes */{size}')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            body, code = body[start:end + 1], 206
            extra['Content-Range'] = f'bytes {start}-{end}/{size}'
        if ctype.startswith(('audio/', 'video/')):
            extra['Accept-Ranges'] = 'bytes'
        self.send_response(code)
        self._cors()
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        for k, v in extra.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header('Access-Control-Max-Age', '600')
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(url.path)
        parts = path.strip('/').split('/', 1)
        m = self.music
        if self._is_launcher_path(path):
            if path.rstrip('/') == '/launcher':
                return self._send(200, (ROOT / 'scripts' / 'zzz_bridge' / 'launcher.html').read_bytes(),
                                  'text/html; charset=utf-8')
            return self._launcher_api(path)
        if self._is_ncm_path(path):
            if path.rstrip('/') == '/ncm/setup':
                return self._send(200, (ROOT / 'scripts' / 'zzz_bridge' / 'ncm_setup.html').read_bytes(),
                                  'text/html; charset=utf-8')
            return self._ncm_api(path, dict(urllib.parse.parse_qsl(url.query)))
        if path == '/api/phone/battery':
            return self._send(200, self.phone_battery.get(), extra={'Cache-Control': 'no-store'})
        if path == '/api/quotas/antigravity':
            return self._send(200, self.antigravity_quota.get(), extra={'Cache-Control': 'no-store'})
        if path == '/api/profile':
            return self._send(200, launcher.profile(), extra={'Cache-Control': 'no-store'})
        if path == '/' and 'text/html' in self.headers.get('Accept', '') and is_loopback(self.client_address[0]):
            self.send_response(302)
            self.send_header('Location', '/launcher/')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        if path in ('/', '/healthz'):
            return self._send(200, {'ok': True, 'music': {'source': m.source.name, 'engine': 'pc' if m.engine else 'phone',
                                                          'status': m.status, 'error': m.error}})
        if path == '/music/state':
            return self._send(200, m.state())
        if path == '/api/local-assets/mindscapes':
            return self._send(200, {'files': local_mindscapes(), 'scaled': scaled.available(), 'preblur': scaled.available()},
                              extra={'Cache-Control': 'no-store'})
        if path == '/api/local-assets/tickets':
            return self._send(200, {'months': local_tickets()}, extra={'Cache-Control': 'no-store'})
        if path.startswith('/music/mock-cover/'):
            tid = path.rsplit('/', 1)[1].removesuffix('.svg')
            return self._send(200, MockSource.cover_svg(tid), 'image/svg+xml', {'Cache-Control': 'max-age=86400'})
        if path.startswith('/music/cover/'):
            tid = path.rsplit('/', 1)[1]
            hit = m.cover_bytes(tid)
            if not hit:
                return self._send(404, {'error': 'cover not found'})
            return self._send(200, hit[0], hit[1], {'Cache-Control': 'max-age=86400'})
        if path.startswith('/music/stream/'):
            return self._stream(path.rsplit('/', 1)[1])
        if parts[0] in STATIC and len(parts) == 2:
            if parts[0] == 'local-assets':
                qs = urllib.parse.parse_qs(url.query)
                width = qs.get('w', [''])[0]
                if width.isdecimal():
                    blur = qs.get('blur', [''])[0].lower() in ('1', 'true')
                    return self._static_scaled(parts[1], int(width), blur=blur)
            return self._static(STATIC[parts[0]], parts[1])
        if path in ('/preview', '/preview/'):
            return self._static(STATIC['preview'], 'index.html')
        self._send(404, {'error': 'not found'})

    def do_POST(self):
        url = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(url.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        if self._is_ncm_path(path):
            return self._ncm_api(path, q)
        if self._is_launcher_path(path):
            return self._launcher_api(path)
        if url.path.startswith('/music/'):
            res = self.music.act(url.path[len('/music/'):], q)
            if res is not None:
                return self._send(200, res)
        self._send(404, {'error': 'not found'})

    @staticmethod
    def _is_ncm_path(path):
        return path.rstrip('/') == '/ncm/setup' or path == '/ncm/api' or path.startswith('/ncm/api/')

    @staticmethod
    def _is_launcher_path(path):
        return path.rstrip('/') == '/launcher' or path.startswith('/launcher/api/')

    def _read_body(self, limit, json_body=True):
        if json_body and self.headers.get_content_type() != 'application/json':
            raise ValueError('Use application/json')
        length = int(self.headers.get('Content-Length', '0'))
        if not 0 < length <= limit:
            raise ValueError('Invalid body size')
        data = self.rfile.read(length)
        if not json_body:
            return data
        body = json.loads(data)
        if not isinstance(body, dict):
            raise ValueError('Invalid JSON body')
        return body

    def _launcher_state(self):
        m, s = self.music, self.music.s
        cfg = launcher.read_config()
        return {'phonebox': s.phonebox_url, 'port': s.port, 'host': s.host,
                'bridge': str(cfg.get('bridge') or f'http://127.0.0.1:{s.port}'),
                'profile': dict(launcher.profile(), preview=launcher.avatar_preview()),
                'music': {'source': m.source.name, 'status': m.status, 'error': m.error,
                          'engine': 'pc' if m.engine else 'phone'},
                'dist': launcher.dist_info(), 'configExists': launcher.CONFIG.is_file()}

    def _launcher_api(self, path):
        s = self.music.s
        route = (path, self.command)
        try:
            if route in (('/launcher/api/state', 'GET'), ('/launcher/api/state', 'HEAD')):
                return self._send(200, self._launcher_state())
            if route == ('/launcher/api/phonebox', 'POST'):
                url = launcher.validate_http_url(self._read_body(4096).get('url'), 'PhoneBox address')
                with self.music.config_lock:
                    update_env_file(s.env_path, {'PHONEBOX_URL': url})
                    s.phonebox_url = url
                return self._send(200, self._launcher_state())
            if route == ('/launcher/api/profile', 'POST'):
                launcher.set_operator(self._read_body(4096).get('operator'))
                return self._send(200, self._launcher_state())
            if route == ('/launcher/api/mindscape', 'POST'):
                launcher.set_mindscape_seconds(self._read_body(4096).get('seconds'))
                return self._send(200, self._launcher_state())
            if route == ('/launcher/api/avatar', 'POST'):
                launcher.save_avatar(self._read_body(launcher.MAX_AVATAR, json_body=False))
                return self._send(200, self._launcher_state())
            if route == ('/launcher/api/avatar/reset', 'POST'):
                launcher.reset_avatar()
                return self._send(200, self._launcher_state())
            if route == ('/launcher/api/build', 'POST'):
                body = self._read_body(4096)
                if body.get('bridge'):
                    launcher.set_bridge(body['bridge'])
                return self._send(200, dict(launcher.run_build(), state=self._launcher_state()))
            if route == ('/launcher/api/shutdown', 'POST'):
                log('stop requested from the launcher')
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return self._send(200, {'ok': True})
            if route == ('/launcher/api/adb', 'POST'):
                return self._send(200, launcher.adb_reverse(_resolve_adb(s.adb_path), s.port))
            return self._send(404, {'error': 'not found'})
        except ValueError as e:
            return self._send(400, {'error': str(e) or 'Invalid request'})
        except OSError:
            return self._send(500, {'error': 'Could not save; check file permissions.'})

    def _ncm_guard(self):
        self._ncm_request = True
        if not is_loopback(self.client_address[0]):
            self._send(403, {'error': 'Forbidden: local access only'})
            return False
        # Keep the local account/configuration API inaccessible to other websites and DNS rebinding.
        host = self.headers.get('Host', '')
        try:
            hostname = urllib.parse.urlsplit('http://' + host).hostname
            origin = self.headers.get('Origin')
            allowed_origin = not origin or origin == 'http://' + host
            if hostname not in ('localhost', '127.0.0.1', '::1', '::ffff:127.0.0.1') or not allowed_origin or self.headers.get('Sec-Fetch-Site') == 'cross-site':
                raise ValueError
        except ValueError:
            self._send(403, {'error': 'Forbidden: open setup using the local bridge address'})
            return False
        return True

    def _ncm_status(self):
        m, s = self.music, self.music.s
        ncm = m.ncm_process.status()
        account = {'loggedIn': False, 'uid': '', 'nickname': '', 'avatarUrl': '', 'vipType': 0}
        if ncm['running']:
            try:
                account = NcmSource(s.ncm_base, s.ncm_cookie, s.ncm_level).login_status()
            except SourceError:
                account['error'] = 'Could not verify login; retry or scan a new QR code.'
        account['hasCookie'] = bool(s.ncm_cookie)
        snap = m.state()
        return {'ncm': ncm, 'account': account,
                'config': {'source': s.source, 'engine': s.engine, 'level': s.ncm_level,
                           'nightId': s.night_id, 'favId': s.fav_id, 'uid': s.uid, 'mpvPath': s.mpv},
                'music': {key: snap[key] for key in ('source', 'status', 'error', 'playlists')}}

    def _save_ncm_config(self):
        if self.headers.get_content_type() != 'application/json':
            raise ValueError('Use application/json')
        length = int(self.headers.get('Content-Length', '0'))
        if not 0 < length <= 65536:
            raise ValueError('Invalid body size')
        body = json.loads(self.rfile.read(length))
        fields = {'nightId': 'NCM_NIGHT_PLAYLIST_ID', 'favId': 'NCM_FAV_PLAYLIST_ID', 'uid': 'NCM_UID',
                  'level': 'NCM_LEVEL', 'engine': 'MUSIC_ENGINE', 'source': 'MUSIC_SOURCE', 'mpvPath': 'MPV_PATH'}
        if not isinstance(body, dict) or set(body) - fields.keys():
            raise ValueError('Unknown configuration field')
        choices = {'level': ('standard', 'higher', 'exhigh', 'lossless'),
                   'engine': ('phone', 'pc'), 'source': ('auto', 'ncm', 'mock')}
        updates = {}
        for key, value in body.items():
            if not isinstance(value, str) or any(c in value for c in '\r\n\0') or len(value) > 4096:
                raise ValueError('Invalid configuration value')
            value = value.strip()
            if key in choices and value not in choices[key]:
                raise ValueError('Invalid playback option')
            if key in ('nightId', 'favId', 'uid'):
                parsed = parse_uid(value) if key == 'uid' else parse_playlist_id(value)
                if value and not parsed:
                    raise ValueError('Invalid NetEase ID or share URL')
                value = parsed
            if key == 'mpvPath' and not value:
                value = 'mpv'
            updates[fields[key]] = value
        update_env_file(self.music.s.env_path, updates)
        self.music.reload_config()

    def _ncm_api(self, path, query):
        m = self.music
        try:
            with m.config_lock:
                if path == '/ncm/api/save' and self.command == 'POST':
                    self._save_ncm_config()
                    return self._send(200, self._ncm_status())
                if path == '/ncm/api/logout' and self.command == 'POST':
                    update_env_file(m.s.env_path, {'NCM_COOKIE': ''})
                    m.reload_config()
                    return self._send(200, self._ncm_status())
                if path == '/ncm/api/cookie' and self.command == 'POST':
                    if self.headers.get_content_type() != 'application/json':
                        raise ValueError('Use application/json')
                    length = int(self.headers.get('Content-Length', '0'))
                    if not 0 < length <= 65536:
                        raise ValueError('Invalid body size')
                    body = json.loads(self.rfile.read(length))
                    raw = body.get('cookie') if isinstance(body, dict) else None
                    if not isinstance(raw, str) or any(c in raw for c in '\r\n\0'):
                        raise ValueError('Invalid cookie')
                    cookie = raw.strip()
                    if not cookie:
                        raise ValueError('Empty cookie')
                    if '=' not in cookie:
                        cookie = 'MUSIC_U=' + cookie
                    m.ncm_process.ensure_running()
                    src = NcmSource(m.s.ncm_base, cookie, m.s.ncm_level)
                    account = src.login_status(cookie)
                    if not account['loggedIn']:
                        return self._send(400, {'error': 'Cookie 无效或已过期，请确认已复制完整的 MUSIC_U 值'})
                    updates = {'NCM_COOKIE': cookie}
                    if account['uid']:
                        updates['NCM_UID'] = parse_uid(account['uid'])
                    update_env_file(m.s.env_path, updates)
                    m.reload_config()
                    return self._send(200, self._ncm_status())
                routes = {('/ncm/api/status', 'GET'), ('/ncm/api/qr/start', 'POST'),
                          ('/ncm/api/qr/check', 'GET'), ('/ncm/api/playlists', 'GET')}
                if (path, self.command) not in routes and not (path == '/ncm/api/status' and self.command == 'HEAD'):
                    return self._send(404, {'error': 'not found'})
                m.ncm_process.ensure_running()
                src = NcmSource(m.s.ncm_base, m.s.ncm_cookie, m.s.ncm_level)
                if path == '/ncm/api/status':
                    return self._send(200, self._ncm_status())
                if path == '/ncm/api/qr/start':
                    return self._send(200, src.qr_start())
                if path == '/ncm/api/qr/check':
                    key = query.get('key', '')
                    if not re.fullmatch(r'[A-Za-z0-9_-]{1,512}', key):
                        raise ValueError('Invalid QR key')
                    result = src.qr_check(key)
                    response = {'code': result['code'], 'message': result['message']}
                    if result['code'] == 803 and result['cookie']:
                        cookie = result['cookie']
                        try:
                            account = src.login_status(cookie)
                        except SourceError:
                            account = {'loggedIn': False, 'uid': '', 'nickname': '', 'avatarUrl': '', 'vipType': 0}
                        updates = {'NCM_COOKIE': cookie}
                        if account['uid']:
                            updates['NCM_UID'] = parse_uid(account['uid'])
                        update_env_file(m.s.env_path, updates)
                        m.reload_config()
                        response['account'] = dict(account, hasCookie=True)
                    return self._send(200, response)
                if path == '/ncm/api/playlists':
                    uid = parse_uid(query.get('uid', m.s.uid))
                    if not uid:
                        uid = src.login_status()['uid']
                    if not uid:
                        raise ValueError('Log in or enter a NetEase UID first')
                    return self._send(200, {'playlists': src.user_playlists(uid)})
        except SourceError:
            return self._send(502, {'error': 'NCM API request failed; check service status and login.'})
        except (ValueError, TypeError):
            return self._send(400, {'error': 'Invalid request: check IDs, options and JSON body.'})
        except OSError:
            return self._send(500, {'error': 'Could not save configuration; check file permissions.'})

    def _stream(self, tid):
        src = self.music.source
        if src.name == 'mock':
            return self._send(200, src.wav(tid), 'audio/wav', {'Cache-Control': 'max-age=3600'})
        rng = self.headers.get('Range', '').strip()
        upstream = None
        for attempt in range(2):
            try:
                target = self.music.resolve_stream_url(tid, force=(attempt > 0))
            except SourceError as e:
                return self._send(502, {'error': str(e)})
            if not target:
                return self._send(404, {'error': 'not playable (VIP, region or removed)'})
            hdrs = {'User-Agent': 'Mozilla/5.0'}
            if rng:
                hdrs['Range'] = rng
            try:
                upstream = urllib.request.urlopen(urllib.request.Request(target, headers=hdrs), timeout=15)
                break
            except urllib.error.HTTPError as e:
                e.close()
                if e.code in (403, 404, 410) and attempt == 0:
                    continue
                return self._send(502, {'error': f'upstream audio HTTP {e.code}'})
            except Exception as e:
                return self._send(502, {'error': f'upstream audio {e.__class__.__name__}'})
        with upstream as r:
            ctype = (r.headers.get('Content-Type') or 'audio/mpeg').split(';')[0].strip()
            self.send_response(r.status)
            self._cors()
            self.send_header('Content-Type', ctype)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Cache-Control', 'no-store')
            for h in ('Content-Length', 'Content-Range'):
                val = r.headers.get(h)
                if val:
                    self.send_header(h, val)
            self.end_headers()
            if self.command != 'HEAD':
                try:
                    while True:
                        chunk = r.read(65536)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass

    def _static_scaled(self, rel, width, blur=False):
        base = STATIC['local-assets'].resolve()
        target = (base / rel).resolve()
        if base not in target.parents or not target.is_file():
            return self._send(404, {'error': 'not found'})
        out = None
        if target.suffix.lower() in IMAGE_EXT:
            try:
                with scaled.request_priority():
                    out = scaled.scaled(SCALED_CACHE, target, width, blur=blur)
            except (OSError, ValueError, MemoryError) as e:
                log(f'scale: {target.name} failed ({e.__class__.__name__}); serving the original')
        if not out:
            return self._static(base, rel)
        ctype = 'image/webp' if out.suffix == '.webp' else 'image/jpeg'
        self._send(200, out.read_bytes(), ctype, {'Cache-Control': 'max-age=86400'})

    def _static(self, base, rel):
        base = base.resolve()
        target = (base / rel).resolve()
        if base not in target.parents or not target.is_file():
            return self._send(404, {'error': 'not found'})
        ctype = mimetypes.guess_type(target.name)[0] or 'application/octet-stream'
        data = target.read_bytes()
        cache = ('no-store' if base.name in ('preview', 'dist', 'mock')
                 else 'max-age=3600' if base.name == 'local-assets' else 'max-age=300')
        self._send(200, data, ctype, {'Cache-Control': cache})


class AdbReverseWatcher:
    """Keeps `adb reverse tcp:<port>` on every USB phone: unplugging the cable drops the rule, so without this the
    phone pages lose the bridge until someone runs adb reverse again. Polls quietly; no adb means nothing happens."""
    INTERVAL = 3

    def __init__(self, settings):
        self.settings = settings
        self.stopped = threading.Event()
        self._adb, self._next_resolve = None, 0.0

    def start(self):
        threading.Thread(target=self._loop, name='adb-reverse', daemon=True).start()

    def _loop(self):
        while not self.stopped.wait(self.INTERVAL):
            now = time.monotonic()
            if not self._adb and now >= self._next_resolve:
                self._adb = _resolve_adb(self.settings.adb_path)
                self._next_resolve = now + 30
            if not self._adb:
                continue
            try:
                for serial in launcher.ensure_reverse(self._adb, self.settings.port):
                    log(f'adb reverse tcp:{self.settings.port} -> {serial}')
            except FileNotFoundError:
                self._adb = None
            except (OSError, subprocess.SubprocessError):
                pass


class BridgeServer(ThreadingHTTPServer):
    """Owns its port exclusively. On Windows SO_REUSEADDR lets a second bridge bind the same port while the old one
    keeps answering, so a stale bridge would silently serve old code; fail loudly instead."""
    daemon_threads = True
    allow_reuse_address = os.name != 'nt'

    def server_bind(self):
        if os.name == 'nt' and hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def serve(settings):
    Handler.phone_battery = PhoneBatteryMonitor(settings)
    Handler.antigravity_quota = AntigravityQuotaMonitor(settings)
    Handler.music = Music(settings)
    adb_watch = AdbReverseWatcher(settings)
    warmer = scaled.Warmer(SCALED_CACHE, lambda: [ROOT / p for p in local_mindscapes()], MINDSCAPE_SPECS, log)
    httpd = None
    try:
        try:
            httpd = BridgeServer((settings.host, settings.port), Handler)
        except OSError as e:
            log(f'port {settings.port} is already in use ({e}). Another bridge may still be running: '
                f'close it (or its terminal window) and start again, or use --port <other>.')
            raise SystemExit(1)
        log(f'zzz-bridge on http://{settings.host}:{settings.port}  ({settings.describe()})')
        log(f'launcher: http://127.0.0.1:{settings.port}/launcher/')
        log(f'preview: http://127.0.0.1:{settings.port}/preview/')
        adb_watch.start()
        warmer.start()
        if not scaled.available():
            log('scale: Pillow is not installed, so large mindscapes go to the phone full size '
                '(slow switching on big pictures): pip install pillow')
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        adb_watch.stopped.set()
        warmer.stopped.set()
        m = Handler.music
        m.stopped.set()
        with m.config_lock:
            m.queue.save()
            if m.engine:
                m.engine.shutdown()
            m.ncm_process.shutdown()
        if httpd:
            httpd.server_close()
