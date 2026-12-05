#!/usr/bin/env bash
# Usage: ./check.sh             passes when checkout serves 20/20 requests
#        ./check.sh --hardened  also requires an HTTP readiness probe
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
if ! kubectl -n lab-deploy rollout status deploy/checkout --timeout=120s >/dev/null 2>&1; then
  echo "FAIL: the checkout rollout hasn't finished. Check: kubectl -n lab-deploy rollout status deploy/checkout"; exit 1
fi
settled_pod lab-deploy app=checkout >/dev/null
fails=$(kubectl -n lab-deploy run probe-$RANDOM --rm -i --restart=Never --image=busybox:1.36 --quiet -- \
  sh -c 'f=0; for i in $(seq 1 20); do wget -q -T 2 -O /dev/null http://checkout || f=$((f+1)); done; echo "FAILS=$f"' 2>/dev/null | grep -o 'FAILS=[0-9]*' | cut -d= -f2)
if [ "${fails:-20}" != "0" ]; then
  echo "FAIL: ${fails:-20}/20 requests failed."; exit 1
fi
echo "PASS: 20/20 requests succeeded."
if [ "${1:-}" = "--hardened" ]; then
  probe=$(kubectl -n lab-deploy get deploy checkout -o jsonpath='{.spec.template.spec.containers[0].readinessProbe.httpGet.port}')
  if [ -z "$probe" ]; then
    echo "FAIL: readiness probe still only checks the TCP port."; exit 1
  fi
  echo "PASS: readiness probe checks HTTP."
fi
