"""Where the songs come from: NetEase Cloud Music through a local NeteaseCloudMusicApi service, or built-in mock songs.

A track is a plain dict: {id, name, artist, album, cover, duration}. `stream_url(id)` returns a playable URL (fetched
fresh each time: NetEase links expire after a while) or None when the song cannot be played (region, VIP, removed).
"""
import io
import json
import math
import struct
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

    def _get(self, path, **params):
        params = {k: v for k, v in params.items() if v not in (None, '')}
        url = self.base + path + ('?' + urllib.parse.urlencode(params) if params else '')
        req = urllib.request.Request(url, headers={'User-Agent': 'zzz-bridge/1.0'})
        if self.cookie:
            req.add_header('Cookie', self.cookie)
        try:
            with urllib.request.urlopen(req, timeout=12) as r:
                data = json.loads(r.read().decode('utf-8'))
        except Exception as e:  # network, HTTP, JSON
            raise SourceError(f'{path}: {e.__class__.__name__}') from None
        if isinstance(data, dict) and data.get('code') not in (None, 200):
            raise SourceError(f'{path}: code {data.get("code")} {data.get("message") or data.get("msg") or ""}'.strip())
        return data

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
            cover = cover.replace('http://', 'https://', 1) + '?param=400y400'
        return {'id': str(s['id']), 'name': s.get('name') or '?', 'artist': ' / '.join(a.get('name') or '' for a in ar),
                'album': al.get('name') or '', 'cover': cover, 'duration': round((s.get('dt') or s.get('duration') or 0) / 1000)}

    def playlist(self, pid):
        name = ''
        try:
            name = (self._get('/playlist/detail', id=pid).get('playlist') or {}).get('name') or ''
        except SourceError:
            pass
        tracks, offset = [], 0
        while True:
            page = self._get('/playlist/track/all', id=pid, limit=500, offset=offset).get('songs') or []
            tracks += [self._track(s) for s in page]
            if len(page) < 500 or offset > 5000:
                break
            offset += 500
        if not tracks:
            raise SourceError(f'playlist {pid} is empty or private')
        return name, tracks

    def liked_playlist_id(self, uid):
        """The user's first playlist is "我喜欢的音乐"."""
        lists = self._get('/user/playlist', uid=uid, limit=1).get('playlist') or []
        if not lists:
            raise SourceError('no playlists for this uid')
        return str(lists[0]['id'])

    def stream_url(self, tid):
        data = self._get('/song/url/v1', id=tid, level=self.level).get('data') or []
        return (data[0].get('url') if data else None) or None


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
