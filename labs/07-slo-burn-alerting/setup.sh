#!/usr/bin/env bash
# Starts checkout, a load generator, Prometheus (localhost:9090) and
# Grafana (localhost:3000) with the inherited, noisy alert rules.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker curl
source ../lib/compose.sh
mkdir -p control
echo 0.005 > control/error_rate   # 0.5% baseline errors: inside a 99% SLO
echo 0 > control/latency_ms
cp prometheus/rules.original.yml prometheus/rules.yml
compose up -d >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:9090/-/ready >/dev/null 2>&1 && break
  sleep 2
done
echo "Lab ready."
echo "  Prometheus alerts: http://localhost:9090/alerts"
echo "  Grafana dashboard: http://localhost:3000/d/checkout-slo-lab"
echo "Give it five minutes of traffic, then look at the alerts page."
