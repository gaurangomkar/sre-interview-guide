#!/usr/bin/env bash
# Exits 0 if the worker runs for 60 seconds without restarting.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
kubectl -n lab-oom rollout status deploy/worker --timeout=120s >/dev/null
pod=$(settled_pod lab-oom app=worker)
before=$(kubectl -n lab-oom get pod "$pod" -o jsonpath='{.status.containerStatuses[0].restartCount}')
echo "Watching $pod for 60s (restarts so far: $before)..."
sleep 60
after=$(kubectl -n lab-oom get pod "$pod" -o jsonpath='{.status.containerStatuses[0].restartCount}')
if [ "$before" = "$after" ]; then
  echo "PASS: no restarts in 60s."
else
  echo "FAIL: restarted $((after - before)) time(s) in 60s."; exit 1
fi
