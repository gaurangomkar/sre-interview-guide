#!/usr/bin/env bash
# Spoiler. Restores the forward line and restarts CoreDNS.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
kubectl -n kube-system get configmap coredns -o jsonpath='{.data.Corefile}' \
  | sed 's#forward \. 192\.0\.2\.53#forward . /etc/resolv.conf#' > /tmp/Corefile.fixed
kubectl -n kube-system create configmap coredns --from-file=Corefile=/tmp/Corefile.fixed \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null 2>&1
kubectl -n kube-system rollout restart deploy/coredns >/dev/null
kubectl -n kube-system rollout status deploy/coredns --timeout=120s
