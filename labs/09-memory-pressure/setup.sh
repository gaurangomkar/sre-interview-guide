#!/usr/bin/env bash
# Starts the lookup service with a memory limit smaller than its working set.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker curl
source ../lib/compose.sh
rm -f compose.override.yaml
compose up -d >/dev/null 2>&1
for _ in $(seq 1 60); do
  curl -sf http://127.0.0.1:8089/stats >/dev/null 2>&1 && break
  sleep 1
done
echo "Lab ready. Latency: curl -s localhost:8089/stats"
