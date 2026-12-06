#!/usr/bin/env bash
# 1. Fix the instrumentation: label by route template, not raw path.
# 2. Put a sample_limit on the job so the next mistake fails one scrape, not the server.
set -euo pipefail
cd "$(dirname "$0")"
echo 1 > control/normalize
cat > prometheus/prometheus.yml <<'YAML'
global:
  scrape_interval: 5s
scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ["localhost:9090"]
  - job_name: cart
    sample_limit: 2000
    static_configs:
      - targets: ["cart:8000"]
YAML
source ../lib/compose.sh
# Old per-user series stay in the app's memory until it restarts, like a real client library.
compose restart cart >/dev/null 2>&1
curl -sf -X POST http://127.0.0.1:9091/-/reload
sleep 10
echo "Instrumentation fixed and sample_limit set."
