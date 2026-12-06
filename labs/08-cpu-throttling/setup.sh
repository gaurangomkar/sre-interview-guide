#!/usr/bin/env bash
# Starts the API with a 0.5 CPU limit and a bursty load generator.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker curl
source ../lib/compose.sh
rm -f compose.override.yaml
compose up -d >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:8088/stats >/dev/null 2>&1 && break
  sleep 1
done
echo "Lab ready. Latency: curl -s localhost:8088/stats"
