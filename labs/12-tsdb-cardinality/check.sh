#!/usr/bin/env bash
# Passes when the cart target exposes fewer than 500 series per scrape and the
# scrape job has a sample_limit, so a repeat can't take Prometheus down.
set -euo pipefail
cd "$(dirname "$0")"
prom=http://127.0.0.1:9091
q() { curl -sf "$prom/api/v1/query" --data-urlencode "query=$1" | sed -E 's/.*"value":\[[^,]*,"([^"]*)".*/\1/'; }
samples=$(q 'scrape_samples_post_metric_relabeling{job="cart"}')
head=$(q 'prometheus_tsdb_head_series')
echo "cart series per scrape: $samples   head series: $head"
curl -sf "$prom/api/v1/status/config" | grep -q sample_limit || { echo "FAIL: no sample_limit on the cart job"; exit 1; }
if [ "${samples%.*}" -lt 500 ]; then echo "PASS"; else echo "FAIL: the cart target still exposes too many series"; exit 1; fi
