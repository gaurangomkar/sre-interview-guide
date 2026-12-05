#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
ensure_cluster
# Start from a clean slate if you're rerunning the lab.
kubectl delete namespace lab-oom --ignore-not-found >/dev/null
kubectl apply -f app.yaml >/dev/null
wait_for_pods lab-oom app=worker
echo "Lab ready. Give it a minute, then start with: kubectl -n lab-oom get pods -w"
