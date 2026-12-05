#!/usr/bin/env bash
# Deploys checkout v1 with traffic, then ships v2.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
ensure_cluster
# Start from a clean slate if you're rerunning the lab.
kubectl delete namespace lab-deploy --ignore-not-found >/dev/null
kubectl apply -f base.yaml -f checkout-v1.yaml >/dev/null
kubectl -n lab-deploy rollout status deploy/checkout --timeout=120s >/dev/null
kubectl -n lab-deploy rollout status deploy/loadgen --timeout=120s >/dev/null
echo "v1 is live. Letting traffic run for 20 seconds..."
sleep 20
echo "Deploying v2..."
kubectl apply -f checkout-v2.yaml >/dev/null
kubectl -n lab-deploy rollout status deploy/checkout --timeout=120s >/dev/null
echo "Lab ready. Start with: kubectl -n lab-deploy logs deploy/loadgen -f"
