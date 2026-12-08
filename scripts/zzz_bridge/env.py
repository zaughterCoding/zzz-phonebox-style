"""Local configuration. Cookies are read here and never included in descriptions."""
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
_KEY = re.compile(r'^(\s*(?:export\s+)?)([A-Za-z_]\w*)(\s*=\s*)(.*)$')


def _parse_id(raw, kind):
    value = str(raw or '').strip()
    if re.fullmatch(r'[0-9]+', value):
        return value
    try:
        url = urlsplit(value)
        if url.scheme not in ('http', 'https') or not (url.hostname == 'music.163.com' or
                (url.hostname or '').endswith('.music.163.com')):
            return ''
        route = urlsplit(url.fragment) if url.fragment.startswith('/') else url
        expected = '/playlist' if kind == 'playlist' else '/user/home'
        if route.path.rstrip('/') not in (expected, '/m' + expected):
            return ''
        value = parse_qs(route.query).get('id', [''])[0]
        return value if re.fullmatch(r'[0-9]+', value) else ''
    except ValueError:
        return ''


def parse_playlist_id(raw):
    return _parse_id(raw, 'playlist')


def parse_uid(raw):
    return _parse_id(raw, 'uid')


def _value_comment(raw):
    """Inline comments start at # outside quotes, after whitespace (or at the start)."""
    quote, escaped = '', False
    for i, char in enumerate(raw):
        if escaped:
            escaped = False
        elif char == '\\' and quote == '"':
            escaped = True
        elif quote:
            if char == quote:
                quote = ''
        elif char in ('"', "'"):
            quote = char
        elif char == '#' and (i == 0 or raw[i - 1].isspace()):
            start = i
            while start and raw[start - 1].isspace():
                start -= 1
            return raw[:start].strip(), raw[start:]
    return raw.strip(), ''


def load_env(path=None):
    path = Path(path) if path else ROOT / '.env'
    values = {}
    if path.is_file():
        for raw in path.read_text(encoding='utf-8-sig').splitlines():
            match = _KEY.match(raw)
            if not match:
                continue
            val, _ = _value_comment(match[4])
            if len(val) >= 2 and val[0] == val[-1] and val[0] in '"\'':
                # Decode our quoted values without turning Windows \t / \n paths into control characters.
                val = re.sub(r'\\(["\\])', r'\1', val[1:-1]) if val[0] == '"' else val[1:-1]
            values[match[2]] = val
    values.update({k: v for k, v in os.environ.items()
                   if k.startswith(('BRIDGE_', 'NCM_', 'MUSIC_', 'MPV_')) or k in ('ADB_PATH', 'AGY_PATH', 'AGY_BIN', 'PHONEBOX_URL')})
    return Settings(values, path)


def update_env_file(path: Path, updates: dict[str, str]):
    path = Path(path)
    for key, value in updates.items():
        if not re.fullmatch(r'[A-Za-z_]\w*', key) or not isinstance(value, str) or any(c in value for c in '\r\n\0'):
            raise ValueError('Invalid configuration value')
    seed = path if path.exists() else ROOT / '.env.example'
    content = seed.read_text(encoding='utf-8-sig') if seed.is_file() else ''
    remaining, lines = dict(updates), []
    for line in content.splitlines():
        match = _KEY.match(line)
        if match and match[2] in updates:
            key = match[2]
            value = updates[key]
            encoded = json.dumps(value, ensure_ascii=False) if any(c.isspace() or c in '#;"\'' for c in value) else value
            _, comment = _value_comment(match[4])
            if comment and not comment[0].isspace():
                comment = ' ' + comment
            line = match[1] + key + match[3] + encoded + comment
            remaining.pop(key, None)
        lines.append(line)
    for key, value in remaining.items():
        encoded = json.dumps(value, ensure_ascii=False) if any(c.isspace() or c in '#;"\'' for c in value) else value
        lines.append(key + '=' + encoded)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=path.parent,
                                         prefix=path.name + '-', suffix='.tmp', delete=False) as handle:
            temp_path = Path(handle.name)
            handle.write('\n'.join(lines) + '\n')
        os.replace(temp_path, path)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()


class Settings:
    def __init__(self, v, env_path=None):
        self.env_path = Path(env_path) if env_path else ROOT / '.env'
        self.cli_overrides = {}
        self.no_ncm_spawn = False
        self.host = v.get('BRIDGE_HOST', '127.0.0.1')
        self.port = int(v.get('BRIDGE_PORT', '37280'))
        self.source = v.get('MUSIC_SOURCE', 'auto').lower()          # auto | ncm | mock
        self.engine = v.get('MUSIC_ENGINE', 'phone').lower()         # phone | pc
        self.mpv = v.get('MPV_PATH', 'mpv')
        self.adb_path = v.get('ADB_PATH', '').strip()
        self.agy_path = v.get('AGY_PATH', '').strip() or v.get('AGY_BIN', '').strip()
        self.ncm_base = v.get('NCM_API_BASE', 'http://127.0.0.1:3000').rstrip('/')
        url = urlsplit(self.ncm_base)
        if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.query or url.fragment:
            raise ValueError('NCM_API_BASE must be an HTTP(S) URL without credentials, query or fragment')
        if url.port is not None and not 1 <= url.port <= 65535:
            raise ValueError('NCM_API_BASE has an invalid port')
        self.ncm_cookie = v.get('NCM_COOKIE', '')
        self.ncm_level = v.get('NCM_LEVEL', 'exhigh')
        self.night_id = parse_playlist_id(v.get('NCM_NIGHT_PLAYLIST_ID', ''))
        self.fav_id = parse_playlist_id(v.get('NCM_FAV_PLAYLIST_ID', ''))
        self.uid = parse_uid(v.get('NCM_UID', ''))
        self.phonebox_url = (v.get('PHONEBOX_URL', '').strip() or 'http://127.0.0.1:8765').rstrip('/')

    def reload(self):
        overrides = dict(self.cli_overrides)
        overrides.update(host=self.host, port=self.port, no_ncm_spawn=self.no_ncm_spawn)
        updated = load_env(self.env_path)
        self.__dict__.update(updated.__dict__)
        self.__dict__.update(overrides)
        self.cli_overrides = {k: v for k, v in overrides.items() if k in ('source', 'engine')}
        return self

    def describe(self):
        return (f'host={self.host} port={self.port} source={self.source} engine={self.engine} '
                f'ncm={self.ncm_base} cookie={"set" if self.ncm_cookie else "none"} '
                f'night={self.night_id or "-"} fav={self.fav_id or ("uid:" + self.uid if self.uid else "-")}')
