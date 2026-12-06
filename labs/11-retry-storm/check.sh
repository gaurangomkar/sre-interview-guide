#!/usr/bin/env bash
# Passes when the trigger is gone and at least 95% of user requests succeed.
set -euo pipefail
cd "$(dirname "$0")"
[ "$(cat control/slow_ms)" = "0" ] || { echo "FAIL: the backend is still slowed down (control/slow_ms)"; exit 1; }
s=$(curl -s localhost:9000/)
echo "$s"
rate=$(echo "$s" | sed -E 's/.*"success_rate": ([0-9.]+).*/\1/')
if awk -v r="$rate" 'BEGIN { exit !(r >= 0.95) }'; then echo "PASS"; else echo "FAIL: users are still failing"; exit 1; fi
