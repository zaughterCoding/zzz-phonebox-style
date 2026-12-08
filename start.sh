#!/usr/bin/env sh
# ZZZ PhoneBox theme: build, start the bridge and open the launcher. Extra options go to bridge.py (e.g. --mock).
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then exec python3 scripts/start.py "$@"; fi
exec python scripts/start.py "$@"
