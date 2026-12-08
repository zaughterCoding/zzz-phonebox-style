#!/usr/bin/env sh
# ZZZ PhoneBox theme: stop the background bridge started by start.sh.
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then exec python3 scripts/start.py --stop "$@"; fi
exec python scripts/start.py --stop "$@"
