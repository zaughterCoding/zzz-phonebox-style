"""Where the songs come from: NetEase Cloud Music through a local NeteaseCloudMusicApi service, or built-in mock songs.

A track is a plain dict: {id, name, artist, album, cover, duration}. `stream_url(id)` returns a playable URL (fetched
fresh each time: NetEase links expire after a while) or None when the song cannot be played (region, VIP, removed).
"""
import io
import json
import math
import struct
import time
import urllib.error
import urllib.parse
import urllib.request
import wave


class SourceError(Exception):
    pass


class NcmSource:
    """Talks to NeteaseCloudMusicApi (https://github.com/ → a maintained fork, run locally). The login cookie stays here."""
    name = 'ncm'

    def __init__(self, base, cookie='', level='exhigh'):
        self.base, self.cookie, self.level = base, cookie, level
        self._v1_missing = False

    def _request(self, path, params=None, cookie=None, post=False, fresh=False):
        params = {k: v for k, v in (params or {}).items() if v not in (None, '') and k != 'cookie'}
        cookie = self.cookie if cookie is None else cookie
        # The sidecar caches by URL, so non-secret parameters must distinguish playlists/pages even on POST.
        query = dict(params)
        if fresh:
            query['timestamp'] = time.time_ns() // 1_000_000
        headers = {'User-Agent': 'zzz-bridge/1.0'}
        body = None
        if cookie or post:
            if cookie:
                params['cookie'] = cookie
                headers['Cookie'] = cookie
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            body = urllib.parse.urlencode(params).encode('utf-8')
        url = self.base + path + ('?' + urllib.parse.urlencode(query) if query else '')
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            try:
                response = urllib.request.urlopen(req, timeout=12)
            except urllib.error.HTTPError as exc:
                # Some compatible sidecars use QR states as HTTP status codes as well.
                if path != '/login/qr/check' or exc.code not in (800, 801, 802, 803):
                    exc.close()
                    raise
                response = exc
            with response as r:
                data = json.loads(r.read().decode('utf-8'))
        except Exception as e:  # network, HTTP, JSON
            raise SourceError(f'{path}: {e.__class__.__name__}') from None
        if not isinstance(data, dict):
            raise SourceError(f'{path}: invalid response')
        code = data.get('code')
        allowed = (None, 200, 400, 800, 801, 802, 803) if path == '/login/qr/check' else (None, 200)
        if path == '/login/status':
            allowed += (301,)
        if code not in allowed:
            # Upstream messages can contain request data, including login cookies.
            raise SourceError(f'{path}: upstream request failed')
        return data

    def _get(self, path, **params):
        return self._request(path, params)

    def qr_start(self):
        data = self._request('/login/qr/key', cookie='', fresh=True).get('data') or {}
        key = data.get('unikey')
        if not key:
            raise SourceError('/login/qr/key: missing key')
        qr = self._request('/login/qr/create', {'key': key, 'qrimg': 'true'}, cookie='', fresh=True).get('data') or {}
        if not qr.get('qrurl') or not qr.get('qrimg'):
            raise SourceError('/login/qr/create: missing QR image')
        return {'unikey': key, 'qrurl': qr['qrurl'], 'qrimg': qr['qrimg']}

    def qr_check(self, key):
        data = self._request('/login/qr/check', {'key': key}, cookie='', fresh=True)
        code = data.get('code')
        messages = {
            400: '网易云返回「登录环境异常」（常见于代理节点或非 App 扫码），请用手机网易云 App 扫码，或在下方直接粘贴浏览器 MUSIC_U 登录',
            800: '二维码已过期',
            801: '等待扫码',
            802: '已扫码请在手机确认',
            803: '登录成功',
        }
        return {'code': code, 'message': messages.get(code, '请刷新二维码'), 'cookie': data.get('cookie') or ''}

    def login_status(self, cookie=None):
        data = self._request('/login/status', cookie=cookie, fresh=True)
        data = data.get('data') or data
        profile, account = data.get('profile') or {}, data.get('account') or {}
        uid = profile.get('userId') or account.get('id')
        return {'loggedIn': bool(uid), 'uid': str(uid) if uid else '', 'nickname': profile.get('nickname') or '',
                'avatarUrl': (profile.get('avatarUrl') or '').replace('http://', 'https://', 1),
                'vipType': profile.get('vipType') or 0}

    def user_playlists(self, uid, cookie=None):
        lists = self._request('/user/playlist', {'uid': uid, 'limit': 100}, cookie=cookie, fresh=True).get('playlist') or []
        liked = next((i for i, item in enumerate(lists) if item.get('specialType') == 5), 0)
        return [{'id': str(item['id']), 'name': item.get('name') or '', 'trackCount': item.get('trackCount') or 0,
                 'cover': (item.get('coverImgUrl') or '').replace('http://', 'https://', 1),
                 'creatorUid': str((item.get('creator') or {}).get('userId') or ''), 'isLiked': i == liked}
                for i, item in enumerate(lists)]

    def ping(self):
        try:
            urllib.request.urlopen(self.base + '/', timeout=3).close()
            return True
        except Exception:
            return False

    @staticmethod
    def _track(s):
        al = s.get('al') or s.get('album') or {}
        ar = s.get('ar') or s.get('artists') or []
        cover = al.get('picUrl') or ''
        if cover:
            cover = cover.replace('http://', 'https://', 1) + '?param=240y240'
        return {'id': str(s['id']), 'name': s.get('name') or '?', 'artist': ' / '.join(a.get('name') or '' for a in ar),
                'album': al.get('name') or '', 'cover': cover, 'duration': round((s.get('dt') or s.get('duration') or 0) / 1000)}

    def playlist(self, pid):
        name = ''
        try:
            name = (self._request('/playlist/detail', {'id': pid}, fresh=True).get('playlist') or {}).get('name') or ''
        except SourceError:
            pass
        tracks, offset = [], 0
        while True:
            page = self._request('/playlist/track/all', {'id': pid, 'limit': 500, 'offset': offset}, fresh=True).get('songs') or []
            tracks += [self._track(s) for s in page]
            if len(page) < 500 or offset > 5000:
                break
            offset += 500
        if not tracks:
            raise SourceError(f'playlist {pid} is empty or private')
        return name, tracks

    def liked_playlist_id(self, uid):
        """The user's first playlist is "我喜欢的音乐"."""
        lists = self.user_playlists(uid)
        if not lists:
            raise SourceError('no playlists for this uid')
        return next((item['id'] for item in lists if item['isLiked']), lists[0]['id'])

    def stream_url(self, tid):
        br_map = {'standard': 128000, 'higher': 192000, 'exhigh': 320000, 'lossless': 999000}
        levels = [self.level] + (['standard'] if self.level != 'standard' else [])
        last_err = None
        if not self._v1_missing:
            for level in levels:
                try:
                    data = self._request('/song/url/v1', {'id': tid, 'level': level}, fresh=True).get('data') or []
                except SourceError as e:
                    last_err = e
                    self._v1_missing = True
                    break
                item = data[0] if data else {}
                url = item.get('url')
                if url and not item.get('freeTrialInfo'):
                    return url.replace('http://', 'https://', 1)
            if not self._v1_missing:
                return None
        for level in levels:
            try:
                data = self._request('/song/url', {'id': tid, 'br': br_map.get(level, 320000)}, fresh=True).get('data') or []
            except SourceError as e:
                last_err = e
                continue
            item = data[0] if data else {}
            url = item.get('url')
            if url and not item.get('freeTrialInfo'):
                return url.replace('http://', 'https://', 1)
        if last_err and not self._v1_missing:
            raise last_err
        return None


# ------------------------------------------------------------------------------------------------ mock
MOCK_NIGHT = [
    ('霓虹回声', 'Static Ferry'), ('六分街雨夜', 'Hollow Tape'), ('空洞边缘', 'Cassette Hounds'), ('Proxy Drive', 'NEON/KID'),
    ('深夜录像带', 'Lo-Fi Ether'), ('地铁末班', 'Rail Ghost'), ('磁带未来', 'Chrome Saint'), ('Bang! Bang! Boo', 'Toy Engine'),
    ('电波残响', 'Signal Lost'), ('Acid Lemon', 'Sour Volt'), ('第七区天台', 'Skyline 07'), ('无人街机厅', 'Pixel Monk'),
]
MOCK_FAV = [
    ('晨光咖啡', 'Morning Unit'), ('City Pop 83', 'Tokyo Mirage'), ('慢速心跳', 'Slow BPM'), ('Vinyl Rain', 'Groove Cat'),
    ('海边便利店', 'Late Shift'), ('Retro Arcade', 'Coin Op'), ('橙色警报', 'Siren Club'), ('Polaroid', 'Kodak Kid'),
    ('合成器之梦', 'Juno Dream'), ('回家路上', 'Bus 22'),
]
COLORS = ['#D8FA00', '#FF4D00', '#4C8DFF', '#10C9A0', '#FF8A3D', '#B36BFF', '#FF3D8B', '#F2F2F4']


class MockSource:
    """Built-in songs with drawn covers and a short synthetic tune, so the whole page works without NetEase."""
    name = 'mock'
    SECONDS = 30

    def __init__(self, base_path=''):
        self.base_path = base_path  # e.g. "" → covers at /music/mock-cover/<id>.svg (made absolute by the UI)
        self._wav = {}

    def ping(self):
        return True

    def playlist(self, pid):
        rows = MOCK_NIGHT if pid == 'mock-night' else MOCK_FAV
        prefix = 'n' if pid == 'mock-night' else 'f'
        name = '示例歌单 · 夜' if prefix == 'n' else '示例歌单 · 爱'
        return name, [{'id': f'{prefix}{i}', 'name': n, 'artist': a, 'album': 'Mock Tape', 'cover': f'/music/mock-cover/{prefix}{i}.svg',
                       'duration': self.SECONDS} for i, (n, a) in enumerate(rows)]

    def liked_playlist_id(self, uid):
        return 'mock-fav'

    def stream_url(self, tid):
        return None  # served by the bridge itself: see wav()

    @staticmethod
    def cover_svg(tid):
        i = int(tid[1:]) if tid[1:].isdigit() else 0
        a, b = COLORS[i % len(COLORS)], COLORS[(i * 3 + 2) % len(COLORS)]
        rows = MOCK_NIGHT if tid.startswith('n') else MOCK_FAV
        title = rows[i % len(rows)][0] if rows else tid
        title = title.replace('&', '&amp;').replace('<', '&lt;')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400"><rect width="400" height="400" fill="#18181C"/>'
                f'<g transform="rotate({i * 37 % 360} 200 200)"><rect x="-100" y="150" width="600" height="70" fill="{a}"/>'
                f'<rect x="-100" y="240" width="600" height="22" fill="{b}"/></g>'
                f'<circle cx="200" cy="200" r="120" fill="none" stroke="#000" stroke-width="10" opacity=".55"/>'
                f'<text x="24" y="372" font-family="sans-serif" font-weight="900" font-size="40" fill="#F2F2F4" stroke="#000" '
                f'stroke-width="2">{title}</text><text x="24" y="58" font-family="monospace" font-size="26" fill="{a}">'
                f'MOCK-{tid.upper()}</text></svg>')

    def wav(self, tid):
        """A gentle 30-second arpeggio (16-bit mono), different per song; cached. Built from one rendered copy of
        each note, so it takes milliseconds and never holds up other requests."""
        if tid in self._wav:
            return self._wav[tid]
        rate, secs = 16000, self.SECONDS
        i = int(tid[1:]) if tid[1:].isdigit() else 0
        root = 196.0 * 2 ** ((i * 5 % 12) / 12)
        steps = [0, 4, 7, 12, 7, 4] if tid.startswith('n') else [0, 3, 7, 10, 7, 3]
        note_len = int(rate * 0.25)
        notes = {}
        for st in set(steps):
            f = root * 2 ** (st / 12)
            notes[st] = [0.22 * math.exp(-(n / rate) * 6) * (math.sin(2 * math.pi * f * n / rate) + 0.3 * math.sin(4 * math.pi * f * n / rate))
                         for n in range(note_len)]
        total = rate * secs
        samples = []
        k = 0
        while len(samples) < total:
            samples.extend(notes[steps[k % len(steps)]])
            k += 1
        samples = samples[:total]
        fade_in, fade_out = int(rate * .5), rate
        for n in range(fade_in):
            samples[n] *= n / fade_in
        for n in range(fade_out):
            samples[total - 1 - n] *= n / fade_out
        frames = struct.pack(f'<{total}h', *(int(max(-1.0, min(1.0, v)) * 32767) for v in samples))
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
            w.writeframes(frames)
        self._wav[tid] = buf.getvalue()
        return self._wav[tid]
