#!/usr/bin/env bash
# Passes when the container spends less than 5% of time stalled on memory
# (memory.pressure "some" avg10) and refaults fewer than 1,000 pages a second.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
refaults() { compose exec -T api awk '$1 == "workingset_refault_file" {print $2}' /sys/fs/cgroup/memory.stat; }
a=$(refaults); sleep 10; b=$(refaults)
rate=$(( (b - a) / 10 ))
some=$(compose exec -T api awk '/^some/ {split($2, x, "="); print int(x[2])}' /sys/fs/cgroup/memory.pressure)
echo "memory.pressure some avg10=${some}%  file refaults=${rate}/s  $(curl -s localhost:8089/stats)"
if [ "$some" -lt 5 ] && [ "$rate" -lt 1000 ]; then echo "PASS"; else echo "FAIL: the working set doesn't fit"; exit 1; fi
