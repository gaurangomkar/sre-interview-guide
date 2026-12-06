#!/usr/bin/env bash
# 1. Fix the controller so it only writes when the content changes.
# 2. Turn on automatic compaction so old revisions don't pile up again.
# 3. Compact up to the current revision, defragment to give the space back,
#    and disarm the NOSPACE alarm.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
echo on-change > control/mode
cat > compose.override.yaml <<'YAML'
services:
  etcd:
    command:
      - etcd
      - --name=lab
      - --data-dir=/var/lib/etcd
      - --listen-client-urls=http://0.0.0.0:2379
      - --advertise-client-urls=http://etcd:2379
      - --quota-backend-bytes=67108864
      - --auto-compaction-mode=revision
      - --auto-compaction-retention=1000
YAML
compose up -d etcd >/dev/null 2>&1
ctl() { compose exec -T etcd etcdctl "$@"; }
for _ in $(seq 1 30); do ctl endpoint health >/dev/null 2>&1 && break; sleep 1; done
rev=$(ctl endpoint status -w json | grep -o '"revision":[0-9]*' | head -1 | cut -d: -f2)
ctl compact "$rev" >/dev/null 2>&1 || true
ctl defrag >/dev/null
ctl alarm disarm >/dev/null
echo "Controller fixed. Compacted to revision $rev, defragmented, alarm disarmed, auto-compaction on."
