"""The play queue: the single source of truth for both playlists, saved between runs.

night (夜鹿歌单): random. Six slot discs show six other random songs; tapping one plays it; when a song ends, a new random
               song plays (not one of the last few) and the six slots are drawn again.
fav   (喜爱歌单): in order. Slots 0-2 are the 1st/2nd/3rd song before the current one, slots 3-5 the 1st/2nd/3rd after it;
               when a song ends, the next one plays and the slots move along.
Each playlist keeps its own current song, so switching tabs and back continues where it was.
"""
import json
import random
import threading
import time
from pathlib import Path

MODES = ('night', 'fav')


class PlayQueue:
    def __init__(self, store: Path):
        self.store = store
        self.lock = threading.RLock()
        self.pools = {'night': [], 'fav': []}
        self.names = {'night': '', 'fav': ''}
        self.mode = 'night'
        self.night_cur = None
        self.night_hist = []
        self.night_slots = []
        self.fav_index = 0
        self.fav_id = None
        self.playing = False
        self.position = 0.0
        self.rev = 0
        self._load()

    # ------------------------------------------------------------------ persistence
    def _load(self):
        try:
            d = json.loads(self.store.read_text(encoding='utf-8'))
        except Exception:
            return
        self.mode = d.get('mode') if d.get('mode') in MODES else 'night'
        self.night_cur = d.get('night_cur')
        self.night_hist = list(d.get('night_hist') or [])[-50:]
        self.night_slots = list(d.get('night_slots') or [])
        self.fav_index = int(d.get('fav_index') or 0)
        self.fav_id = d.get('fav_id')
        self.playing = bool(d.get('playing'))
        self.position = float(d.get('position') or 0)

    def save(self):
        with self.lock:
            fav = self.pools['fav']
            if fav:
                self.fav_id = fav[self.fav_index % len(fav)]['id']
            d = {'mode': self.mode, 'night_cur': self.night_cur, 'night_hist': self.night_hist[-50:], 'night_slots': self.night_slots,
                 'fav_index': self.fav_index, 'fav_id': self.fav_id,
                 'playing': self.playing, 'position': round(self.position, 1)}
        try:
            self.store.write_text(json.dumps(d), encoding='utf-8')
        except OSError:
            pass

    # ------------------------------------------------------------------ pools
    def set_pool(self, mode, name, tracks):
        with self.lock:
            self.pools[mode] = tracks
            self.names[mode] = name
            ids = {t['id'] for t in tracks}
            if mode == 'night':
                if self.night_cur not in ids:
                    self.night_cur = random.choice(tracks)['id'] if tracks else None
                    self.position = 0
                self.night_slots = [i for i in self.night_slots if i in ids and i != self.night_cur]
                if len(self.night_slots) < min(6, len(tracks) - 1):
                    self._draw_slots()
            else:
                pos = next((k for k, t in enumerate(tracks) if t['id'] == self.fav_id), None)
                self.fav_index = pos if pos is not None else (self.fav_index % len(tracks) if tracks else 0)
            self._bump()

    def _find(self, mode, tid):
        return next((t for t in self.pools[mode] if t['id'] == tid), None)

    def _bump(self):
        self.rev += 1

    def _draw_slots(self):
        pool = [t['id'] for t in self.pools['night'] if t['id'] != self.night_cur]
        random.shuffle(pool)
        self.night_slots = pool[:6]

    # ------------------------------------------------------------------ reading
    def current(self):
        with self.lock:
            if self.mode == 'night':
                return self._find('night', self.night_cur)
            pool = self.pools['fav']
            return pool[self.fav_index % len(pool)] if pool else None

    def slots(self):
        with self.lock:
            if self.mode == 'night':
                out = [self._find('night', i) for i in self.night_slots]
            else:
                pool, n = self.pools['fav'], len(self.pools['fav'])
                if n < 2:
                    out = []
                else:
                    i = self.fav_index
                    # before: -1, -2, -3 ; after: +1, +2, +3 (only as many as there are other songs)
                    before = [pool[(i - k) % n] if k < n else None for k in (1, 2, 3)]
                    after = [pool[(i + k) % n] if k < n else None for k in (1, 2, 3)]
                    out = before + after
            return (out + [None] * 6)[:6]

    # ------------------------------------------------------------------ actions
    def set_mode(self, mode):
        with self.lock:
            if mode in MODES and mode != self.mode:
                self.mode = mode
                self.position = 0
                self._bump()

    def next(self):
        with self.lock:
            self.position = 0
            if self.mode == 'night':
                pool = [t['id'] for t in self.pools['night']]
                if not pool:
                    return
                if self.night_cur:
                    self.night_hist.append(self.night_cur)
                recent = set(self.night_hist[-min(10, max(0, len(pool) // 2)):]) | {self.night_cur}
                choices = [i for i in pool if i not in recent] or [i for i in pool if i != self.night_cur] or pool
                self.night_cur = random.choice(choices)
                self._draw_slots()
            else:
                if self.pools['fav']:
                    self.fav_index = (self.fav_index + 1) % len(self.pools['fav'])
            self._bump()

    def prev(self):
        with self.lock:
            self.position = 0
            if self.mode == 'night':
                ids = {t['id'] for t in self.pools['night']}
                while self.night_hist:
                    back = self.night_hist.pop()
                    if back in ids:
                        self.night_cur = back
                        self._draw_slots()
                        break
            else:
                if self.pools['fav']:
                    self.fav_index = (self.fav_index - 1) % len(self.pools['fav'])
            self._bump()

    def play(self, tid):
        with self.lock:
            if self.mode == 'night':
                if not self._find('night', tid) or tid == self.night_cur:
                    return False
                if self.night_cur:
                    self.night_hist.append(self.night_cur)
                self.night_cur = tid
                self._draw_slots()
            else:
                pos = next((k for k, t in enumerate(self.pools['fav']) if t['id'] == tid), None)
                if pos is None:
                    return False
                self.fav_index = pos
            self.position = 0
            self.playing = True
            self._bump()
            return True

    def report(self, position=None, playing=None):
        with self.lock:
            if position is not None:
                self.position = max(0.0, position)
            if playing is not None and playing != self.playing:
                self.playing = playing
                self._bump()

    def snapshot(self):
        with self.lock:
            return {'mode': self.mode, 'current': self.current(), 'slots': self.slots(), 'playing': self.playing,
                    'position': round(self.position, 1), 'rev': self.rev,
                    'playlists': {m: {'name': self.names[m], 'count': len(self.pools[m])} for m in MODES},
                    'at': int(time.time() * 1000)}
