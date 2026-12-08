"""Own only the local sidecar we start; never stop an existing API service."""
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from urllib.parse import urlsplit

from .env import ROOT


class NcmProcessManager:
    def __init__(self, ncm_base, enabled=True):
        self.url = ncm_base
        self.enabled = enabled
        self.directory = ROOT / 'scripts' / 'ncm-api'
        self.proc = None
        self.error = None
        self._logs = None
        self._lock = threading.RLock()

    def _reachable(self):
        try:
            url = urlsplit(self.url)
            with socket.create_connection((url.hostname, url.port or (443 if url.scheme == 'https' else 80)), timeout=.35):
                return True
        except (OSError, ValueError):
            return False

    def status(self):
        with self._lock:
            running = self._reachable()
            managed = bool(self.proc and self.proc.poll() is None)
            if self.proc and not managed and not self.error:
                self.error = 'NCM API process exited; check Node.js and reinstall dependencies.'
            return {'url': self.url, 'installed': (self.directory / 'node_modules').is_dir(),
                    'running': running, 'managed': managed, 'error': None if running else self.error}

    def ensure_running(self):
        with self._lock:
            if self._reachable():
                self.error = None
                return True
            url = urlsplit(self.url)
            if not self.enabled or url.hostname not in ('127.0.0.1', 'localhost') or url.scheme != 'http':
                return False
            if not (self.directory / 'node_modules').is_dir():
                self.error = 'Install dependencies: cd scripts/ncm-api && npm install'
                return False
            if not self.proc or self.proc.poll() is not None:
                node = shutil.which('node')
                if not node:
                    self.error = 'Node.js was not found on PATH.'
                    return False
                if self._logs:
                    self._logs.close()
                try:
                    # A private, auto-deleted file avoids pipe deadlocks and decoding failures on Windows.
                    self._logs = tempfile.TemporaryFile()
                    env = dict(os.environ, NCM_HOST='127.0.0.1', NCM_PORT=str(url.port or 80))
                    env.pop('NCM_COOKIE', None)
                    self.proc = subprocess.Popen([node, str(self.directory / 'server.mjs')], cwd=self.directory,
                        env=env, stdin=subprocess.DEVNULL, stdout=self._logs, stderr=subprocess.STDOUT,
                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                except (OSError, ValueError):
                    self.error = 'Could not start NCM API; check Node.js and installation.'
                    if self._logs:
                        self._logs.close()
                        self._logs = None
                    return False
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                if self._reachable():
                    self.error = None
                    return True
                if self.proc.poll() is not None:
                    break
                time.sleep(.3)
            self.error = 'NCM API did not become ready; check Node.js, dependencies and port.'
            return False

    def shutdown(self):
        with self._lock:
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=3)
            self.proc = None
            if self._logs:
                self._logs.close()
                self._logs = None
