#!/usr/bin/env bash
# Passes when the API is throttled in fewer than 10% of CFS periods over 15 seconds.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
read_stat() { compose exec -T api cat /sys/fs/cgroup/cpu.stat; }
field() { awk -v k="$1" '$1 == k {print $2}'; }
a=$(read_stat); sleep 15; b=$(read_stat)
periods=$(( $(echo "$b" | field nr_periods) - $(echo "$a" | field nr_periods) ))
throttled=$(( $(echo "$b" | field nr_throttled) - $(echo "$a" | field nr_throttled) ))
[ "$periods" -gt 0 ] || { echo "FAIL: no CFS periods counted. Is a CPU limit set at all? Is the API running?"; exit 1; }
pct=$(( throttled * 100 / periods ))
echo "throttled in $throttled of $periods periods ($pct%). $(curl -s localhost:8088/stats)"
if [ "$pct" -lt 10 ]; then echo "PASS"; else echo "FAIL: still throttled"; exit 1; fi
