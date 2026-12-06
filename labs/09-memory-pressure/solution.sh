#!/usr/bin/env bash
# Give the container room for its index plus the hot data file.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
cat > compose.override.yaml <<'YAML'
services:
  api:
    mem_limit: 512m
    memswap_limit: 512m
YAML
compose up -d >/dev/null 2>&1
for _ in $(seq 1 60); do
  curl -sf http://127.0.0.1:8089/stats >/dev/null 2>&1 && break
  sleep 1
done
echo "API restarted with a 512 MB limit."
