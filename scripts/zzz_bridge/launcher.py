"""The local launcher page (/launcher): PhoneBox address, home profile (name + avatar), rebuild, adb reverse.

Everything here edits files on this computer only (theme.config.json, .env, local-assets/ui/avatar-custom.*),
so the server serves it behind the same loopback guard as /ncm/setup. The phone only ever reads /api/profile.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.parse
from contextlib import suppress
from pathlib import Path

from .env import ROOT

CONFIG = ROOT / 'theme.config.json'
EXAMPLE = ROOT / 'theme.config.example.json'
AVATAR_DIR = ROOT / 'local-assets' / 'ui'
AVATAR_STEM = 'avatar-custom'
AVATAR_TYPES = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/gif': '.gif'}
MAX_AVATAR = 8 * 1024 * 1024
DEFAULT_OPERATOR = 'Zaughter'
DEFAULT_MINDSCAPE_SECONDS = 15
MINDSCAPE_SECONDS_RANGE = (5, 3600)

_lock = threading.RLock()
_build_lock = threading.Lock()


def image_type(data):
    if data.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return 'image/webp'
    if data.startswith((b'GIF87a', b'GIF89a')):
        return 'image/gif'
    return None


# ---------------------------------------------------------------------------- theme.config.json
def read_config():
    for path in (CONFIG, EXAMPLE):
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding='utf-8-sig'))
                if isinstance(data, dict):
                    return data
            except ValueError:
                if path == CONFIG:
                    raise ValueError('theme.config.json is not valid JSON; fix or delete it first')
    return {}


def write_config(cfg):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=ROOT, prefix='theme.config-',
                                         suffix='.tmp', delete=False) as handle:
            tmp = Path(handle.name)
            handle.write(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n')
        os.replace(tmp, CONFIG)
    finally:
        if tmp is not None:
            with suppress(OSError):
                tmp.unlink(missing_ok=True)


def _custom_avatar():
    for ext in AVATAR_TYPES.values():
        path = AVATAR_DIR / (AVATAR_STEM + ext)
        if path.is_file():
            return path
    return None


def _rel(path):
    return path.relative_to(ROOT).as_posix()


def mindscape_seconds(home):
    """home.mindscapeSeconds clamped to the supported range (the default when missing or invalid)."""
    try:
        value = int(home.get('mindscapeSeconds'))
    except (TypeError, ValueError):
        return DEFAULT_MINDSCAPE_SECONDS
    lo, hi = MINDSCAPE_SECONDS_RANGE
    return min(hi, max(lo, value))


def profile():
    """What the phone needs: the name, the mindscape interval and, when uploaded here, the custom avatar
    (versioned by mtime)."""
    with _lock:
        home = read_config().get('home') or {}
        out = {'operator': str(home.get('operator') or DEFAULT_OPERATOR), 'avatar': '', 'v': 0,
               'mindscapeSeconds': mindscape_seconds(home)}
        path = _custom_avatar()
        if path:
            out['avatar'] = _rel(path)
            with suppress(OSError):
                out['v'] = int(path.stat().st_mtime)
        return out


def _url_for(rel):
    rel = rel.replace('\\', '/').lstrip('./')
    if not rel.startswith('local-assets/'):
        rel = 'assets/' + rel.removeprefix('assets/')
    base = (ROOT / rel.split('/', 1)[0]).resolve()
    target = (ROOT / rel).resolve()
    if base not in target.parents or not target.is_file():
        return ''
    return '/' + '/'.join(urllib.parse.quote(p) for p in rel.split('/'))


def avatar_preview():
    """URL (on this bridge) of the avatar the home page would show first."""
    p = profile()
    if p['avatar']:
        return _url_for(p['avatar']) + f'?v={p["v"]}'
    home = read_config().get('home') or {}
    for cand in home.get('avatar') or []:
        if isinstance(cand, str) and not re.match(r'^(https?:|data:)', cand):
            url = _url_for(cand)
            if url and not cand.lower().endswith(('.webm', '.mp4', '.json')):
                return url
    return ''


def set_operator(name):
    if not isinstance(name, str):
        raise ValueError('Invalid name')
    name = name.strip()
    if not 1 <= len(name) <= 24 or any(ord(c) < 32 for c in name):
        raise ValueError('名字需为 1–24 个字符')
    with _lock:
        cfg = read_config()
        cfg.setdefault('home', {})['operator'] = name
        write_config(cfg)


def set_mindscape_seconds(value):
    lo, hi = MINDSCAPE_SECONDS_RANGE
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError('Invalid interval')
    try:
        seconds = float(str(value).strip())
    except ValueError:
        raise ValueError(f'切换间隔需为 {lo}–{hi} 之间的整数秒')
    if seconds != int(seconds) or not lo <= seconds <= hi:
        raise ValueError(f'切换间隔需为 {lo}–{hi} 之间的整数秒')
    with _lock:
        cfg = read_config()
        cfg.setdefault('home', {})['mindscapeSeconds'] = int(seconds)
        write_config(cfg)


def _set_avatar_entry(rel):
    cfg = read_config()
    home = cfg.setdefault('home', {})
    paths = [p for p in (home.get('avatar') or []) if isinstance(p, str) and Path(p).stem != AVATAR_STEM]
    home['avatar'] = ([rel] if rel else []) + paths
    write_config(cfg)


def _remove_custom_files():
    for ext in AVATAR_TYPES.values():
        with suppress(OSError):
            (AVATAR_DIR / (AVATAR_STEM + ext)).unlink()


def save_avatar(data):
    if not data or len(data) > MAX_AVATAR:
        raise ValueError('头像需小于 8 MB')
    ctype = image_type(data)
    if not ctype:
        raise ValueError('仅支持 PNG / JPG / WebP / GIF 图片')
    with _lock:
        AVATAR_DIR.mkdir(parents=True, exist_ok=True)
        _remove_custom_files()
        target = AVATAR_DIR / (AVATAR_STEM + AVATAR_TYPES[ctype])
        target.write_bytes(data)
        _set_avatar_entry(_rel(target))


def reset_avatar():
    with _lock:
        _remove_custom_files()
        _set_avatar_entry('')


def set_bridge(url):
    url = validate_http_url(url, 'bridge')
    with _lock:
        cfg = read_config()
        cfg['bridge'] = url
        write_config(cfg)


def validate_http_url(raw, what='address'):
    value = str(raw or '').strip().rstrip('/')
    if value and '://' not in value:
        value = 'http://' + value
    try:
        url = urllib.parse.urlsplit(value)
        port = url.port
    except ValueError:
        raise ValueError(f'Invalid {what}')
    if (url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.query
            or url.fragment or (port is not None and not 1 <= port <= 65535) or any(c.isspace() for c in value)):
        raise ValueError(f'Invalid {what}: use http(s)://host:port')
    return value


# ---------------------------------------------------------------------------- build / adb
def dist_info():
    f = ROOT / 'dist' / 'zzz-pages.json'
    if not f.is_file():
        return {'exists': False}
    return {'exists': True, 'builtAt': int(f.stat().st_mtime * 1000), 'size': f.stat().st_size}


def run_build():
    if not _build_lock.acquire(blocking=False):
        return {'ok': False, 'output': 'A build is already running'}
    try:
        r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build.py')], cwd=ROOT, stdin=subprocess.DEVNULL,
                           capture_output=True, encoding='utf-8', errors='replace', timeout=120,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return {'ok': r.returncode == 0, 'output': (r.stdout + r.stderr).strip()[-4000:]}
    except (OSError, subprocess.SubprocessError) as e:
        return {'ok': False, 'output': f'build failed: {e.__class__.__name__}'}
    finally:
        _build_lock.release()


def adb_reverse(adb, port):
    if not adb:
        return {'ok': False, 'output': '未找到 adb：安装 platform-tools 或在 .env 设置 ADB_PATH'}
    try:
        r = subprocess.run([adb, 'reverse', f'tcp:{port}', f'tcp:{port}'], stdin=subprocess.DEVNULL,
                           capture_output=True, encoding='utf-8', errors='replace', timeout=15,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        out = (r.stdout + r.stderr).strip()
        return {'ok': r.returncode == 0, 'output': out or f'tcp:{port} -> tcp:{port} OK'}
    except (OSError, subprocess.SubprocessError) as e:
        return {'ok': False, 'output': f'adb failed: {e.__class__.__name__}'}


def _adb(adb, *args, timeout=5):
    return subprocess.run([adb, *args], stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8',
                          errors='replace', timeout=timeout, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def ensure_reverse(adb, port):
    """Add `adb reverse tcp:port tcp:port` on every connected phone that lacks it (a replugged phone loses it).
    Returns the serials it was added to; never touches other rules (PhoneBox keeps its own tcp:8765)."""
    added = []
    devices = _adb(adb, 'devices')
    for line in devices.stdout.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 2 or parts[1] != 'device':
            continue
        serial = parts[0]
        rules = _adb(adb, '-s', serial, 'reverse', '--list')
        if rules.returncode == 0 and re.search(rf'\btcp:{port}\s+tcp:{port}\b', rules.stdout):
            continue
        if _adb(adb, '-s', serial, 'reverse', f'tcp:{port}', f'tcp:{port}', timeout=10).returncode == 0:
            added.append(serial)
    return added
