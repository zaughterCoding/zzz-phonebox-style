"""Settings from the environment and an optional .env file in the repository root. Nothing secret is ever logged."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_env(path=None):
    path = Path(path) if path else ROOT / '.env'
    values = {}
    if path.is_file():
        for raw in path.read_text(encoding='utf-8').splitlines():
            line = raw.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, _, val = line.partition('=')
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in '"\'':
                val = val[1:-1]
            values[key.strip()] = val
    values.update({k: v for k, v in os.environ.items() if k.startswith(('BRIDGE_', 'NCM_', 'MUSIC_', 'MPV_'))})
    return Settings(values)


class Settings:
    def __init__(self, v):
        self.host = v.get('BRIDGE_HOST', '127.0.0.1')
        self.port = int(v.get('BRIDGE_PORT', '37280'))
        self.source = v.get('MUSIC_SOURCE', 'auto').lower()          # auto | ncm | mock
        self.engine = v.get('MUSIC_ENGINE', 'phone').lower()         # phone | pc
        self.mpv = v.get('MPV_PATH', 'mpv')
        self.ncm_base = v.get('NCM_API_BASE', 'http://127.0.0.1:3000').rstrip('/')
        self.ncm_cookie = v.get('NCM_COOKIE', '')
        self.ncm_level = v.get('NCM_LEVEL', 'exhigh')
        self.night_id = v.get('NCM_NIGHT_PLAYLIST_ID', '').strip()
        self.fav_id = v.get('NCM_FAV_PLAYLIST_ID', '').strip()
        self.uid = v.get('NCM_UID', '').strip()

    def describe(self):
        return (f'host={self.host} port={self.port} source={self.source} engine={self.engine} '
                f'ncm={self.ncm_base} cookie={"set" if self.ncm_cookie else "none"} '
                f'night={self.night_id or "-"} fav={self.fav_id or ("uid:" + self.uid if self.uid else "-")}')
