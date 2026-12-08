#!/usr/bin/env sh
# Map the phone's 127.0.0.1:PORT to this computer's bridge over USB. ./adb-reverse.sh [port] [--watch]
PORT=${1:-37280}
set_rev() {
  for d in $(adb devices | awk '$2=="device"{print $1}'); do
    adb -s "$d" reverse --list | grep -q "tcp:$PORT tcp:$PORT" || { adb -s "$d" reverse "tcp:$PORT" "tcp:$PORT" >/dev/null && echo "$d -> tcp:$PORT"; }
  done
}
set_rev
[ "${2:-}" = "--watch" ] && while sleep 5; do set_rev; done
