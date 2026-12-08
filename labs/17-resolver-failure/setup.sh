#!/usr/bin/env bash
# Starts the quote API, the price service, and a DNS server that reads
# queries and never answers. The API's resolv.conf lists that server first.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker curl
source ../lib/compose.sh
rm -f compose.override.yaml resolv.fixed.conf
compose up -d >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:8095/healthz >/dev/null 2>&1 && break
  sleep 1
done
echo "Lab ready. Try: time curl -s 'localhost:8095/quote?sku=abc'"
