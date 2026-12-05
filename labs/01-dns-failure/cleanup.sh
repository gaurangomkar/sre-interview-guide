#!/usr/bin/env bash
# Puts CoreDNS back the way it was and deletes the lab namespace.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
if [ -f .state/Corefile.orig ]; then
  kubectl -n kube-system create configmap coredns --from-file=Corefile=.state/Corefile.orig \
    --dry-run=client -o yaml | kubectl apply -f - >/dev/null 2>&1
  kubectl -n kube-system rollout restart deploy/coredns >/dev/null
  kubectl -n kube-system rollout status deploy/coredns --timeout=120s >/dev/null
fi
kubectl delete namespace lab-dns --ignore-not-found >/dev/null
rm -rf .state
echo "Cleaned up. Delete the whole cluster with: kind delete cluster --name $CLUSTER"
