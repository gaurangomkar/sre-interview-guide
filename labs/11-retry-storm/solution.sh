#!/usr/bin/env bash
# Break the loop: the backend drops requests whose caller has already given up,
# and the client retries with backoff, jitter and a 10% retry budget.
set -euo pipefail
cd "$(dirname "$0")"
cat > control/policy.json <<'JSON'
{"attempts": 3, "backoff": true, "retry_budget": 0.1, "drop_expired": true}
JSON
echo "Policy changed. Recovery takes a few seconds once the queue drains."
sleep 20
