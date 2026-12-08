#!/usr/bin/env python3
"""One-step start: prepare configs, build, start the bridge and open the launcher page.

    python scripts/start.py              # = start.bat (Windows, double-click) / ./start.sh (macOS / Linux)
    python scripts/start.py --mock       # any bridge.py option is passed through (--mock / --pc / --host / --port ...)
    python scripts/start.py --no-browser # don't open the launcher page
    python scripts/start.py --no-adb     # don't try `adb reverse` for a USB phone
"""
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))


def say(msg):
    print('[start]', msg, flush=True)


def ensure_file(name, example):
    target, seed = ROOT / name, ROOT / example
    if not target.exists() and seed.is_file():
        shutil.copyfile(seed, target)
        say(f'created {name} from {example}')


def probe(port):
    """None: nothing listens on the port; 'launcher': a current bridge; 'old': something else answers."""
    base = f'http://127.0.0.1:{port}'
    try:
        urllib.request.urlopen(base + '/healthz', timeout=2).close()
    except urllib.error.HTTPError:
        return 'old'
    except Exception:
        return None
    try:
        urllib.request.urlopen(base + '/launcher/', timeout=2).close()
        return 'launcher'
    except Exception:
        return 'old'


def open_when_ready(port):
    url = f'http://127.0.0.1:{port}/launcher/'
    for _ in range(60):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/healthz', timeout=1):
                break
        except Exception:
            time.sleep(0.5)
    say(f'launcher: {url}')
    webbrowser.open(url)


def main():
    args = sys.argv[1:]
    browser = '--no-browser' not in args
    adb = '--no-adb' not in args
    args = [a for a in args if a not in ('--no-browser', '--no-adb')]

    ensure_file('theme.config.json', 'theme.config.example.json')
    ensure_file('.env', '.env.example')

    say('building dist/zzz-pages.json ...')
    if subprocess.run([sys.executable, str(HERE / 'build.py')], cwd=ROOT).returncode != 0:
        say('build failed; fix the error above and run again')
        return 1

    from zzz_bridge.env import load_env
    from zzz_bridge.telemetry import _resolve_adb
    s = load_env()
    port = s.port
    if '--port' in args[:-1]:
        port = int(args[args.index('--port') + 1])

    running = probe(port)
    if running == 'launcher':
        say(f'a bridge is already running on port {port}; opening its launcher')
        if browser:
            webbrowser.open(f'http://127.0.0.1:{port}/launcher/')
        return 0
    if running == 'old':
        say(f'port {port} is taken by an older bridge without the launcher page.')
        say('close that bridge (its terminal window, or end the python process in Task Manager) and run start again.')
        return 1

    if adb:
        exe = _resolve_adb(s.adb_path)
        if exe:
            try:
                r = subprocess.run([exe, 'reverse', f'tcp:{port}', f'tcp:{port}'], capture_output=True, text=True,
                                   timeout=10, stdin=subprocess.DEVNULL)
                say('adb reverse ' + ('ok' if r.returncode == 0 else 'skipped (no phone connected?)'))
            except (OSError, subprocess.SubprocessError):
                say('adb reverse skipped')

    if browser:
        threading.Thread(target=open_when_ready, args=(port,), daemon=True).start()

    sys.argv = [str(HERE / 'bridge.py')] + args
    import bridge
    bridge.main()
    return 0


if __name__ == '__main__':
    sys.exit(main())
