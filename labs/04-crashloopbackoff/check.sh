#!/usr/bin/env bash
# Exits 0 if the api is Ready, answers through its Service, and doesn't restart for 45s.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
if ! kubectl -n lab-crash rollout status deploy/api --timeout=90s >/dev/null 2>&1; then
  echo "FAIL: deployment never became available."; exit 1
fi
pod=$(settled_pod lab-crash app=api)
before=$(kubectl -n lab-crash get pod "$pod" -o jsonpath='{.status.containerStatuses[0].restartCount}')
sleep 45
after=$(kubectl -n lab-crash get pod "$pod" -o jsonpath='{.status.containerStatuses[0].restartCount}')
body=$(kubectl -n lab-crash run curl-$RANDOM --rm -i --restart=Never --image=busybox:1.36 --quiet -- wget -qO- -T 3 http://api 2>/dev/null || true)
if [ "$before" = "$after" ] && grep -q hello <<<"$body"; then
  echo "PASS: api is stable and serving: $body"
else
  echo "FAIL: restarts before=$before after=$after, response='$body'"; exit 1
fi
