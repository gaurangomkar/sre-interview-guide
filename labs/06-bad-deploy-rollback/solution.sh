#!/usr/bin/env bash
# Spoiler. Roll back first, then fix the probe that let v2 through.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
kubectl -n lab-deploy rollout undo deploy/checkout
kubectl -n lab-deploy rollout status deploy/checkout --timeout=120s
kubectl -n lab-deploy patch deploy checkout --type=json -p='[
  {"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe","value":{"httpGet":{"path":"/","port":8080},"periodSeconds":2}}
]'
kubectl -n lab-deploy annotate deploy checkout kubernetes.io/change-cause="v1: HTTP readiness probe" --overwrite
kubectl -n lab-deploy rollout status deploy/checkout --timeout=120s
