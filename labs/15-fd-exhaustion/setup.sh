#!/usr/bin/env bash
# Starts the profile API, its cache and a load generator. The API leaks a
# socket on one code path and has a 256 file descriptor limit.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker curl
source ../lib/compose.sh
rm -rf compose.override.yaml app-fixed
compose up -d >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:8093/healthz >/dev/null 2>&1 && break
  sleep 1
done
echo "Lab ready. Try: curl -s localhost:8093/healthz; curl -s localhost:8093/stats"
