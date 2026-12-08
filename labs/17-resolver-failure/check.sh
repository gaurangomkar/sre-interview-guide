#!/usr/bin/env bash
# Passes when five quotes in a row each succeed in under one second.
set -euo pipefail
cd "$(dirname "$0")"
bad=0
for i in 1 2 3 4 5; do
  out=$(curl -s -o /dev/null -m 15 -w '%{http_code} %{time_total}' "http://127.0.0.1:8095/quote?sku=check$i" || true)
  code=${out%% *}; t=${out##* }
  echo "quote $i: HTTP ${code:-000} in ${t:-?}s"
  if [ "$code" != "200" ] || ! awk -v t="$t" 'BEGIN{exit !(t+0 < 1.0)}'; then bad=$((bad+1)); fi
done
if [ "$bad" -eq 0 ]; then echo "PASS"; else echo "FAIL"; exit 1; fi
