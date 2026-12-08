#!/usr/bin/env bash
# Passes when 20 orders in a row succeed and the API's process/thread count
# stays well under its limit of 64 and isn't growing.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
pids() { docker stats --no-stream --format '{{.PIDs}}' lab-pids-api-1 2>/dev/null || echo 999; }
a=$(pids)
fails=0
for i in $(seq 1 20); do
  curl -sf -m 2 "http://127.0.0.1:8094/order?id=check$i" >/dev/null 2>&1 || fails=$((fails+1))
  sleep 1
done
b=$(pids)
echo "pids: $a -> $b (limit 64); failed orders: $fails of 20"
if [ "$fails" -eq 0 ] && [ "$b" -lt 32 ] && [ $((b - a)) -lt 5 ]; then
  echo "PASS"
else
  echo "FAIL"; exit 1
fi
