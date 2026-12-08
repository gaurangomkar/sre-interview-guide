#!/usr/bin/env bash
# Passes when the API answers every health check over 20 seconds of load and
# its open file descriptor count stays well under the limit and isn't growing.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
fds() { compose exec -T api sh -c 'ls /proc/1/fd | wc -l' 2>/dev/null || echo 9999; }
a=$(fds)
fails=0
for _ in $(seq 1 20); do
  curl -sf -m 2 http://127.0.0.1:8093/healthz >/dev/null 2>&1 || fails=$((fails+1))
  sleep 1
done
b=$(fds)
echo "open fds: $a -> $b (limit 256); failed health checks: $fails of 20"
if [ "$fails" -eq 0 ] && [ "$b" -lt 100 ] && [ $((b - a)) -lt 20 ]; then
  echo "PASS"
else
  echo "FAIL"; exit 1
fi
