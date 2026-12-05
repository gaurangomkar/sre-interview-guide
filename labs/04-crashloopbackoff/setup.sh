#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
ensure_cluster
# Start from a clean slate if you're rerunning the lab.
kubectl delete namespace lab-crash --ignore-not-found >/dev/null
kubectl apply -f app.yaml >/dev/null
wait_for_pods lab-crash app=api
echo "Lab ready. Start with: kubectl -n lab-crash get pods -w"
