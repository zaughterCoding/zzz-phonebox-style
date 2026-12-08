"""MUSIC_ENGINE=pc: the computer plays the music through mpv (https://mpv.io), driven over its JSON IPC.

The bridge starts one idle mpv, loads each song's fresh URL into it, and watches it once a second: when a song it
loaded finishes by itself, `on_end()` is called (the queue moves on). Nothing here runs with MUSIC_ENGINE=phone.
"""
import json
import os
import socket
import subprocess
import threading
import time

PIPE = r'\\.\pipe\zzz-phonebox-mpv' if os.name == 'nt' else '/tmp/zzz-phonebox-mpv.sock'


class MpvEngine:
    def __init__(self, mpv_path, on_end, log):
        self.mpv_path, self.on_end, self.log = mpv_path, on_end, log
        self.proc = None
        self.loaded = None          # track id mpv is playing
        self.state = {'position': 0.0, 'duration': 0.0, 'paused': True, 'idle': True}
        self.lock = threading.Lock()
        self._rid = 0
        self.stopped = threading.Event()
        threading.Thread(target=self._watch, daemon=True).start()

    # ------------------------------------------------------------------ process & IPC
    def _ensure(self):
        if self.proc and self.proc.poll() is None:
            return
        args = [self.mpv_path, '--idle=yes', '--no-video', '--no-terminal', '--force-window=no',
                f'--input-ipc-server={PIPE}', '--volume=80', '--audio-display=no']
        self.log(f'starting mpv: {self.mpv_path}')
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
        for _ in range(50):
            try:
                self._cmd(['get_property', 'idle-active'])
                return
            except OSError:
                time.sleep(0.1)
        raise RuntimeError('mpv did not open its IPC endpoint')

    def _cmd(self, command):
        with self.lock:
            self._rid += 1
            rid = self._rid
            line = (json.dumps({'command': command, 'request_id': rid}) + '\n').encode()
            if os.name == 'nt':
                with open(PIPE, 'r+b', buffering=0) as f:
                    f.write(line)
                    for _ in range(200):
                        resp = f.readline()
                        if not resp:
                            break
                        msg = json.loads(resp)
                        if msg.get('request_id') == rid:
                            return msg.get('data') if msg.get('error') == 'success' else None
            else:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                    s.settimeout(2)
                    s.connect(PIPE)
                    s.sendall(line)
                    buf = b''
                    while True:
                        chunk = s.recv(65536)
                        if not chunk:
                            break
                        buf += chunk
                        while b'\n' in buf:
                            resp, buf = buf.split(b'\n', 1)
                            msg = json.loads(resp)
                            if msg.get('request_id') == rid:
                                return msg.get('data') if msg.get('error') == 'success' else None
            return None

    # ------------------------------------------------------------------ control
    def load(self, tid, url, start=0.0):
        self._ensure()
        opts = f'start={start:.1f}' if start > 1 else ''
        self._cmd(['loadfile', url, 'replace', opts] if opts else ['loadfile', url, 'replace'])
        self._cmd(['set_property', 'pause', False])
        self.loaded = tid

    def toggle(self):
        if not self.proc or self.proc.poll() is not None:
            return False
        paused = bool(self._cmd(['get_property', 'pause']))
        self._cmd(['set_property', 'pause', not paused])
        return paused  # now playing?

    def set_paused(self, paused):
        if self.proc and self.proc.poll() is None:
            self._cmd(['set_property', 'pause', paused])

    def stop(self):
        self.loaded = None
        if self.proc and self.proc.poll() is None:
            self._cmd(['stop'])

    def shutdown(self):
        self.stopped.set()
        if self.proc and self.proc.poll() is None:
            try:
                self._cmd(['quit'])
            except OSError:
                self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=3)

    # ------------------------------------------------------------------ watcher
    def _watch(self):
        was_playing = False
        while not self.stopped.wait(1):
            if not self.proc or self.proc.poll() is not None:
                was_playing = False
                continue
            try:
                idle = bool(self._cmd(['get_property', 'idle-active']))
                pos = self._cmd(['get_property', 'time-pos']) or 0.0
                dur = self._cmd(['get_property', 'duration']) or 0.0
                paused = bool(self._cmd(['get_property', 'pause']))
            except (OSError, ValueError):
                continue
            self.state = {'position': float(pos), 'duration': float(dur), 'paused': paused, 'idle': idle}
            if was_playing and idle and self.loaded and not self.stopped.is_set():
                ended = self.loaded
                self.loaded = None
                try:
                    self.on_end(ended)
                except Exception as e:  # keep watching whatever happens
                    self.log(f'on_end failed: {e}')
            was_playing = not idle
