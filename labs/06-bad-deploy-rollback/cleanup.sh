#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
kubectl delete namespace lab-deploy --ignore-not-found >/dev/null
echo "Cleaned up."
