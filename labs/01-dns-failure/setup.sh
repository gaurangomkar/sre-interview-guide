#!/usr/bin/env bash
# Deploys the app, then breaks cluster DNS. Run from anywhere.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
ensure_cluster
mkdir -p .state

# Keep the original CoreDNS config so cleanup can put it back.
if [ ! -f .state/Corefile.orig ]; then
  kubectl -n kube-system get configmap coredns -o jsonpath='{.data.Corefile}' > .state/Corefile.orig
fi

# Start from a clean slate if you're rerunning the lab.
kubectl delete namespace lab-dns --ignore-not-found >/dev/null
kubectl apply -f app.yaml >/dev/null
kubectl -n lab-dns rollout status deploy/backend --timeout=120s >/dev/null
kubectl -n lab-dns rollout status deploy/client --timeout=120s >/dev/null

# The break: someone "pointed DNS at the new resolvers" with a bad address.
# 192.0.2.0/24 is TEST-NET-1, so nothing answers there.
sed 's#forward \. /etc/resolv\.conf#forward . 192.0.2.53#' .state/Corefile.orig > .state/Corefile.broken
if cmp -s .state/Corefile.orig .state/Corefile.broken; then
  echo "Couldn't find 'forward . /etc/resolv.conf' in the CoreDNS config; this lab expects a stock kind cluster." >&2
  exit 1
fi
kubectl -n kube-system create configmap coredns --from-file=Corefile=.state/Corefile.broken \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null 2>&1
kubectl -n kube-system rollout restart deploy/coredns >/dev/null
kubectl -n kube-system rollout status deploy/coredns --timeout=120s >/dev/null

echo "Lab ready. Start with: kubectl -n lab-dns logs deploy/client -f"
