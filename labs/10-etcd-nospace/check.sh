#!/usr/bin/env bash
# Passes when: no alarm is raised, a write succeeds, and the database stays
# under half the quota for 20 seconds while the controller keeps writing.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
ctl() { compose exec -T etcd etcdctl "$@"; }
dbsize() { ctl endpoint status -w json | grep -o '"dbSize":[0-9]*' | cut -d: -f2; }
alarms=$(ctl alarm list)
[ -z "$alarms" ] || { echo "FAIL: alarm raised: $alarms"; exit 1; }
ctl put /lab/probe ok >/dev/null || { echo "FAIL: writes are refused"; exit 1; }
a=$(dbsize); sleep 20; b=$(dbsize)
echo "db size: $((a / 1048576)) MB -> $((b / 1048576)) MB (quota 64 MB)"
alarms=$(ctl alarm list)
[ -z "$alarms" ] || { echo "FAIL: alarm raised again: $alarms"; exit 1; }
if [ "$b" -lt 33554432 ]; then echo "PASS"; else echo "FAIL: the database is still growing towards the quota"; exit 1; fi
