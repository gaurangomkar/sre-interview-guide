#!/usr/bin/env bash
# Starts the backend and the client at a healthy 60% load, then makes the
# backend slow for 20 seconds (a GC pause, a slow disk, a noisy neighbour).
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker curl
source ../lib/compose.sh
mkdir -p control
echo 0 > control/slow_ms
echo '{}' > control/policy.json
compose up -d >/dev/null 2>&1
sleep 10
echo "Healthy: $(curl -s localhost:9000/)"
echo "Trigger: the backend gets 300 ms slower for 20 seconds..."
echo 300 > control/slow_ms
sleep 20
echo 0 > control/slow_ms
echo "Trigger removed. Now: $(curl -s localhost:9000/)"
echo "Lab ready. Watch it: watch -n2 curl -s localhost:9000/"
