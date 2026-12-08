"""The HTTP side of the bridge.

  GET  /healthz                     what is running (no secrets)
  GET  /assets/<path>               the theme's local files (images, fonts, avatars) for the sandboxed widgets
  GET  /local-assets/<path>         the private, git-ignored material library (never redistributed)
  GET  /api/local-assets/mindscapes {"files": ["local-assets/mindscapes/<file>", ...]}
  GET  /api/local-assets/tickets    {"months": {"1": "local-assets/check-in-tickets-v2/<file>", ...}}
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

Every answer carries CORS headers: a Custom HTML widget runs in an opaque origin ("null").
"""
import json
import re
import mimetypes
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .env import ROOT
from .playqueue import PlayQueue
from .sources import MockSource, NcmSource, SourceError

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


class Music:
    def __init__(self, settings):
        self.s = settings
        self.queue = PlayQueue(ROOT / 'scripts' / 'zzz_bridge' / '.state.json')
        self.source = MockSource()
        self.status = 'loading'
        self.error = None
        self.engine = None
        if settings.engine == 'pc':
            from .mpv_engine import MpvEngine
            self.engine = MpvEngine(settings.mpv, self._ended_on_pc, log)
        threading.Thread(target=self._load_loop, daemon=True).start()

    # ------------------------------------------------------------------ loading
    def _pick_source(self):
        s = self.s
        if s.source == 'mock':
            return MockSource()
        ncm = NcmSource(s.ncm_base, s.ncm_cookie, s.ncm_level)
        if s.source == 'ncm' or (s.night_id and ncm.ping()):
            return ncm
        if s.source == 'auto' and s.night_id:
            log(f'NeteaseCloudMusicApi not reachable at {s.ncm_base}: using mock songs')
        return MockSource()

    def load(self):
        src = self._pick_source()
        night_id = self.s.night_id if src.name == 'ncm' else 'mock-night'
        try:
            fav_id = (self.s.fav_id or (src.liked_playlist_id(self.s.uid) if self.s.uid else '')) if src.name == 'ncm' else 'mock-fav'
            name, tracks = src.playlist(night_id)
            self.queue.set_pool('night', name, tracks)
            if fav_id:
                fname, ftracks = src.playlist(fav_id)
                self.queue.set_pool('fav', fname, ftracks)
            self.source, self.status, self.error = src, 'ready', None
            log(f'music: {src.name}, night {len(tracks)} songs, fav {self.queue.snapshot()["playlists"]["fav"]["count"]} songs')
        except SourceError as e:
            self.error = str(e)
            log(f'music source failed: {e}')
            if src.name == 'ncm' and not self.queue.pools['night']:
                self.s.source = 'mock'
                self.load()
                self.error = f'NCM: {e} (showing mock songs)'

    def _load_loop(self):
        while True:
            self.load()
            if self.engine and self.queue.playing:
                self._play_current(resume=True)
            time.sleep(1800 if self.status == 'ready' else 60)

    # ------------------------------------------------------------------ pc engine
    def _url(self, tid, base=''):
        if self.source.name == 'mock':
            return f'http://127.0.0.1:{self.s.port}/music/stream/{tid}'
        return self.source.stream_url(tid)

    def _play_current(self, resume=False):
        cur = self.queue.current()
        if not cur:
            return
        try:
            url = self._url(cur['id'])
        except SourceError as e:
            url, self.error = None, str(e)
        if not url:
            log(f'cannot play {cur["id"]}: skipping')
            self.queue.next()
            return self._play_current()
        self.engine.load(cur['id'], url, self.queue.position if resume else 0)
        self.queue.report(playing=True)

    def _ended_on_pc(self, tid):
        cur = self.queue.current()
        if cur and cur['id'] == tid:
            self.queue.next()
            self._play_current()
            self.queue.save()

    # ------------------------------------------------------------------ API
    def state(self):
        snap = self.queue.snapshot()
        if self.engine:
            st = self.engine.state
            snap['position'] = round(st['position'], 1)
            snap['duration'] = round(st['duration'], 1)
            snap['playing'] = not st['paused'] and not st['idle']
        snap.update(source=self.source.name, engine='pc' if self.engine else 'phone', status=self.status, error=self.error)
        return snap

    def act(self, action, q):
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
        if changed and self.engine and action in ('mode', 'play', 'next', 'prev'):
            self._play_current()
        qu.save()
        return self.state()


class Handler(BaseHTTPRequestHandler):
    music: Music = None
    server_version = 'zzz-bridge/1.0'

    def log_message(self, fmt, *args):  # quiet: only errors
        pass

    def _cors(self):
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
            self.wfile.write(body)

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
        if path in ('/', '/healthz'):
            return self._send(200, {'ok': True, 'music': {'source': m.source.name, 'engine': 'pc' if m.engine else 'phone',
                                                          'status': m.status, 'error': m.error}})
        if path == '/music/state':
            return self._send(200, m.state())
        if path == '/api/local-assets/mindscapes':
            return self._send(200, {'files': local_mindscapes()}, extra={'Cache-Control': 'no-store'})
        if path == '/api/local-assets/tickets':
            return self._send(200, {'months': local_tickets()}, extra={'Cache-Control': 'no-store'})
        if path.startswith('/music/mock-cover/'):
            tid = path.rsplit('/', 1)[1].removesuffix('.svg')
            return self._send(200, MockSource.cover_svg(tid), 'image/svg+xml', {'Cache-Control': 'max-age=86400'})
        if path.startswith('/music/stream/'):
            return self._stream(path.rsplit('/', 1)[1])
        if parts[0] in STATIC and len(parts) == 2:
            return self._static(STATIC[parts[0]], parts[1])
        if path in ('/preview', '/preview/'):
            return self._static(STATIC['preview'], 'index.html')
        self._send(404, {'error': 'not found'})

    def do_POST(self):
        url = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        if url.path.startswith('/music/'):
            res = self.music.act(url.path[len('/music/'):], q)
            if res is not None:
                return self._send(200, res)
        self._send(404, {'error': 'not found'})

    def _stream(self, tid):
        src = self.music.source
        if src.name == 'mock':
            return self._send(200, src.wav(tid), 'audio/wav', {'Cache-Control': 'max-age=3600'})
        try:
            target = src.stream_url(tid)
        except SourceError as e:
            return self._send(502, {'error': str(e)})
        if not target:
            return self._send(404, {'error': 'not playable (VIP, region or removed)'})
        self.send_response(302)
        self._cors()
        self.send_header('Location', target)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', '0')
        self.end_headers()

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


def serve(settings):
    Handler.music = Music(settings)
    httpd = ThreadingHTTPServer((settings.host, settings.port), Handler)
    httpd.daemon_threads = True
    log(f'zzz-bridge on http://{settings.host}:{settings.port}  ({settings.describe()})')
    log(f'preview: http://127.0.0.1:{settings.port}/preview/')
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        Handler.music.queue.save()
        if Handler.music.engine:
            Handler.music.engine.shutdown()
