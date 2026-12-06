#!/usr/bin/env bash
# Passes when the producer is still running, all three workers own at least
# one partition, and the billing group's total lag is under 300 messages.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
[ "$(compose ps --status running -q producer | wc -l)" -ge 1 ] || { echo "FAIL: the producer isn't running (stopping the orders isn't a fix)"; exit 1; }
[ "$(compose ps --status running -q worker | wc -l)" -eq 3 ] || { echo "FAIL: expected 3 running workers"; exit 1; }
out=$(compose exec -T kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server kafka:9092 --describe --group billing 2>/dev/null)
echo "$out"
read -r lag owners < <(echo "$out" | awk '$1=="billing" && $2=="orders" { if ($6 ~ /^[0-9]+$/) lag += $6; if ($7 != "-") own[$7]=1 } END { n=0; for (k in own) n++; print lag+0, n }')
echo "total lag: $lag   workers with partitions: $owners"
[ "$owners" -ge 3 ] || { echo "FAIL: only $owners worker(s) are consuming; the others are idle"; exit 1; }
if [ "$lag" -lt 300 ]; then echo "PASS"; else echo "FAIL: lag is still $lag messages"; exit 1; fi
