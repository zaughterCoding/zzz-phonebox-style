#!/usr/bin/env python3
"""Report an AI agent's task stage to the ZZZ Work page through PhoneBox's webhook API.

    python scripts/push-task.py codex "正在跑测试" --step 2 --total 4
    python scripts/push-task.py antigravity "方案完成" --level ok
    python scripts/push-task.py claude "等待审查" --level waiting --project zzz-theme
    python scripts/push-task.py codex "构建失败" --level error
    python scripts/push-task.py codex --clear

Agents: antigravity (alias gemini), codex (alias gpt), claude. The value lands in push key "zzz-task-<agent>".
From this PC no key is needed (http://127.0.0.1:8765). From another machine use the PC's https://<pc>:8766 with
PHONEBOX_WEBHOOK_KEY in the environment (never pass the key on the command line where shell history keeps it).
"""
import argparse
import json
import os
import ssl
import sys
import time
import urllib.request
from pathlib import Path

ALIAS = {'gemini': 'antigravity', 'antigravity': 'antigravity', 'gpt': 'codex', 'codex': 'codex', 'claude': 'claude', 'claude-code': 'claude'}


def default_url():
    """PHONEBOX_URL from the environment, else from .env (the launcher saves it there), else the local agent."""
    if os.environ.get('PHONEBOX_URL'):
        return os.environ['PHONEBOX_URL']
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from zzz_bridge.env import load_env
        return load_env().phonebox_url
    except Exception:
        return 'http://127.0.0.1:8765'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('agent', help='antigravity | codex | claude')
    ap.add_argument('stage', nargs='?', default='', help='what it is doing, e.g. "正在跑测试"')
    ap.add_argument('--step', type=int)
    ap.add_argument('--total', type=int)
    ap.add_argument('--progress', type=float, help='0-1 or 0-100 instead of step/total')
    ap.add_argument('--level', choices=['ok', 'running', 'waiting', 'warn', 'error'], help='colours the row and the banner')
    ap.add_argument('--project', help='project name shown next to the agent')
    ap.add_argument('--start', action='store_true', help='start the elapsed-time clock now')
    ap.add_argument('--ttl', type=int, default=3600, help='seconds until the stage disappears (default 3600)')
    ap.add_argument('--clear', action='store_true', help='remove the stage')
    ap.add_argument('--url', default=default_url())
    ap.add_argument('--insecure', action='store_true', help="accept the agent's self-signed certificate (https://<pc>:8766)")
    a = ap.parse_args()

    agent = ALIAS.get(a.agent.lower())
    if not agent:
        ap.error(f'unknown agent {a.agent!r}')
    key = f'zzz-task-{agent}'
    url = f'{a.url.rstrip("/")}/api/push/{key}'
    if a.clear:
        req = urllib.request.Request(url, method='DELETE')
    else:
        body = {'value': a.stage, 'title': agent}
        for k in ('step', 'total', 'progress', 'level', 'project'):
            if getattr(a, k) is not None:
                body[k] = getattr(a, k)
        if a.start:
            body['startedAt'] = int(time.time() * 1000)
        req = urllib.request.Request(f'{url}?ttl={a.ttl}', data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
                                     method='POST', headers={'Content-Type': 'application/json'})
    token = os.environ.get('PHONEBOX_WEBHOOK_KEY')
    if token:
        req.add_header('Authorization', f'Bearer {token}')
    ctx = ssl._create_unverified_context() if a.insecure else None
    try:
        with urllib.request.urlopen(req, timeout=5, context=ctx) as r:
            print(f'{key}: HTTP {r.status}')
    except Exception as e:
        print(f'{key}: failed: {e}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
