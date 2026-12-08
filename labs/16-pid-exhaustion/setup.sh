#!/usr/bin/env bash
# Starts the orders API (pids limit 64), a stuck audit sink and a load generator.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker curl
source ../lib/compose.sh
rm -rf compose.override.yaml app-fixed
compose up -d >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:8094/healthz >/dev/null 2>&1 && break
  sleep 1
done
echo "Lab ready. Try: curl -s 'localhost:8094/order?id=1'"
