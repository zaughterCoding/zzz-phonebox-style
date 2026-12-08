#!/usr/bin/env sh
# Report an AI agent's stage to the ZZZ Work page (needs curl).
#   scripts/push-task.sh codex "正在跑测试" 2 4        # agent stage [step total]
#   scripts/push-task.sh claude "等待审查" "" "" waiting  # ... [level]
#   scripts/push-task.sh codex --clear
# PHONEBOX_URL (default http://127.0.0.1:8765) and PHONEBOX_WEBHOOK_KEY (only for https://<pc>:8766) come from the env.
set -eu
agent=$1; stage=${2:-}; step=${3:-}; total=${4:-}; level=${5:-}
case "$agent" in gemini|antigravity) agent=antigravity;; gpt|codex) agent=codex;; claude|claude-code) agent=claude;;
  *) echo "unknown agent: $agent" >&2; exit 2;; esac
url="${PHONEBOX_URL:-http://127.0.0.1:8765}/api/push/zzz-task-$agent"
auth=""; [ -n "${PHONEBOX_WEBHOOK_KEY:-}" ] && auth="Authorization: Bearer $PHONEBOX_WEBHOOK_KEY"
if [ "$stage" = "--clear" ]; then
  curl -fsS -X DELETE ${auth:+-H "$auth"} "$url"; echo; exit 0
fi
esc() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }
json="{\"value\":\"$(esc "$stage")\",\"title\":\"$agent\""
[ -n "$step" ] && json="$json,\"step\":$step"
[ -n "$total" ] && json="$json,\"total\":$total"
[ -n "$level" ] && json="$json,\"level\":\"$level\""
json="$json}"
curl -fsS -X POST ${auth:+-H "$auth"} -H "Content-Type: application/json" --data-binary "$json" "$url?ttl=3600"; echo
