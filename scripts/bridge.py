#!/usr/bin/env python3
"""Start the ZZZ theme bridge: local assets + music (NetEase or mock) + desktop preview.

    python scripts/bridge.py            # settings from .env (see .env.example)
    python scripts/bridge.py --mock     # force mock songs
    python scripts/bridge.py --pc       # play on this computer through mpv
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from zzz_bridge.env import load_env  # noqa: E402
from zzz_bridge.server import serve  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--env', help='path of the .env file (default: repository root)')
    ap.add_argument('--host', help='listen address (0.0.0.0 for Wi-Fi phones)')
    ap.add_argument('--port', type=int)
    ap.add_argument('--mock', action='store_true', help='use the built-in mock songs')
    ap.add_argument('--pc', action='store_true', help='play on this computer through mpv')
    ap.add_argument('--no-ncm-spawn', action='store_true', help='connect to an existing NCM API only')
    a = ap.parse_args()
    s = load_env(a.env)
    if a.host: s.host = a.host
    if a.port: s.port = a.port
    if a.mock:
        s.source = 'mock'
        s.cli_overrides['source'] = 'mock'
    if a.pc:
        s.engine = 'pc'
        s.cli_overrides['engine'] = 'pc'
    s.no_ncm_spawn = a.no_ncm_spawn
    serve(s)


if __name__ == '__main__':
    main()
