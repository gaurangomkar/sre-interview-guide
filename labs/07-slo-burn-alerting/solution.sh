#!/usr/bin/env bash
# Spoiler. Swaps in SLO burn-rate alerts and reloads Prometheus.
set -euo pipefail
cd "$(dirname "$0")"
cp solution/rules.yml prometheus/rules.yml
curl -sf -X POST http://127.0.0.1:9090/-/reload
echo "Loaded solution/rules.yml."
