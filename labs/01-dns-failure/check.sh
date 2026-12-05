#!/usr/bin/env bash
# Exits 0 when both internal and external names resolve from a pod.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
out=$(kubectl -n lab-dns run dnscheck-$RANDOM --rm -i --restart=Never --image=busybox:1.36 --quiet -- \
  sh -c 'nslookup -timeout=3 backend.lab-dns.svc.cluster.local >/dev/null 2>&1 && echo INTERNAL_OK; nslookup -timeout=3 example.com >/dev/null 2>&1 && echo EXTERNAL_OK' 2>/dev/null || true)
echo "$out"
if grep -q INTERNAL_OK <<<"$out" && grep -q EXTERNAL_OK <<<"$out"; then
  echo "PASS: cluster and external names resolve."
else
  echo "FAIL: DNS is still broken."; exit 1
fi
