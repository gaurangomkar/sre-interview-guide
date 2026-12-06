#!/usr/bin/env bash
# Starts the cart API and a Prometheus scraping it every 5 seconds.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker curl
source ../lib/compose.sh
mkdir -p control
echo 0 > control/normalize
cp prometheus/prometheus.original.yml prometheus/prometheus.yml
compose up -d >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:9091/-/ready >/dev/null 2>&1 && break
  sleep 2
done
echo "Lab ready. Prometheus: http://localhost:9091"
