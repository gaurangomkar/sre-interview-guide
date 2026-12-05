#!/usr/bin/env bash
# Passes when:
#   1. the CheckoutAny500 alert is gone,
#   2. no page-severity alert fires at the 0.5% baseline,
#   3. a page-severity alert fires within 4 minutes of a 50% error rate.
# Step 3 changes control/error_rate and puts it back afterwards.
set -euo pipefail
cd "$(dirname "$0")"
prom=http://127.0.0.1:9090
firing_pages() {
  curl -sf "$prom/api/v1/query" --data-urlencode 'query=ALERTS{alertstate="firing",severity="page"}' \
    | grep -o '"alertname":"[^"]*"' | sort -u || true
}

if curl -sf "$prom/api/v1/rules" | grep -q '"name":"CheckoutAny500"'; then
  echo "FAIL: CheckoutAny500 is still loaded. Edit prometheus/rules.yml and reload:"
  echo "      curl -X POST $prom/-/reload"
  exit 1
fi
echo "ok: the noisy alert is gone."

now=$(firing_pages)
if [ -n "$now" ]; then
  echo "FAIL: pages are firing at baseline traffic: $now"; exit 1
fi
echo "ok: nothing pages at the baseline error rate."

old=$(cat control/error_rate)
trap 'echo "$old" > control/error_rate' EXIT
echo 0.5 > control/error_rate
echo "Injecting a 50% error rate; waiting up to 4 minutes for a page..."
for i in $(seq 1 48); do
  hit=$(firing_pages)
  if [ -n "$hit" ]; then
    echo "PASS: paged after about $((i * 5))s: $hit"
    exit 0
  fi
  sleep 5
done
echo "FAIL: no page-severity alert fired in 4 minutes."
exit 1
