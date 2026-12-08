#!/usr/bin/env python3
"""One-step start: prepare configs, build, start the bridge in the background and open the launcher page.

    python scripts/start.py              # = start.bat (Windows, double-click) / ./start.sh (macOS / Linux)
    python scripts/start.py --mock       # any bridge.py option is passed through (--mock / --pc / --host / --port ...)
    python scripts/start.py --no-browser # don't open the launcher page
    python scripts/start.py --no-adb     # don't try `adb reverse` for a USB phone
    python scripts/start.py --foreground # keep the bridge in this window (Ctrl+C stops it), as before
    python scripts/start.py --stop       # stop the background bridge (= stop.bat / ./stop.sh)

The background bridge has no window; its output goes to logs/bridge.log. It keeps `adb reverse` on a USB phone
by itself, so replugging the cable needs no extra step.
"""
import os
import shutil
import subprocess
import sys
import threading
from contextlib import suppress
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


LOG = ROOT / 'logs' / 'bridge.log'


def healthy(port, timeout=1):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/healthz', timeout=timeout):
            return True
    except Exception:
        return False


def spawn_background(args, port):
    """Start bridge.py detached and windowless, wait for /healthz. Returns True once it answers."""
    LOG.parent.mkdir(exist_ok=True)
    out = open(LOG, 'w', encoding='utf-8')
    kw = {}
    if os.name == 'nt':
        kw['creationflags'] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw['start_new_session'] = True
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1')
    proc = subprocess.Popen([sys.executable, str(HERE / 'bridge.py'), *args], cwd=ROOT, env=env,
                            stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, **kw)
    out.close()
    for _ in range(120):
        if proc.poll() is not None:
            return False
        if healthy(port):
            return True
        time.sleep(0.5)
    return False


def stop(port):
    if not healthy(port):
        say(f'no bridge is running on port {port}')
        return 0
    req = urllib.request.Request(f'http://127.0.0.1:{port}/launcher/api/shutdown', data=b'', method='POST')
    try:
        urllib.request.urlopen(req, timeout=5).close()
    except urllib.error.HTTPError as e:
        say(f'this bridge cannot be stopped remotely (HTTP {e.code}); an older version may still be running.')
        return 1
    except Exception:
        pass
    for _ in range(40):
        if not healthy(port):
            say('bridge stopped')
            return 0
        time.sleep(0.25)
    say('the bridge did not stop; end the python process in Task Manager')
    return 1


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
    foreground = '--foreground' in args
    stopping = '--stop' in args
    args = [a for a in args if a not in ('--no-browser', '--no-adb', '--foreground', '--stop')]

    if stopping:
        from zzz_bridge.env import load_env
        port = load_env().port
        if '--port' in args[:-1]:
            port = int(args[args.index('--port') + 1])
        return stop(port)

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

    if foreground:
        if browser:
            threading.Thread(target=open_when_ready, args=(port,), daemon=True).start()
        sys.argv = [str(HERE / 'bridge.py')] + args
        import bridge
        bridge.main()
        return 0

    say('starting the bridge in the background ...')
    if not spawn_background(args, port):
        say(f'the bridge did not start. Last lines of {LOG.relative_to(ROOT)}:')
        with suppress(OSError):
            print(''.join(LOG.read_text(encoding='utf-8', errors='replace').splitlines(True)[-20:]))
        return 1
    url = f'http://127.0.0.1:{port}/launcher/'
    say(f'bridge running in the background (log: {LOG.relative_to(ROOT)}). This window can be closed.')
    say(f'launcher: {url}   stop: stop.bat / ./stop.sh, or the stop button in the launcher')
    if browser:
        webbrowser.open(url)
    return 0


if __name__ == '__main__':
    sys.exit(main())
