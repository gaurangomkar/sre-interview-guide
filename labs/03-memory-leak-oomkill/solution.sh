#!/usr/bin/env bash
# Spoiler. Bounds the cache to 20 entries (LRU) and rolls the deployment.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
cat > /tmp/worker.py <<'PY'
import time
from collections import OrderedDict

MAX_ENTRIES = 20  # ~20 MiB, well under the 100Mi limit
response_cache = OrderedDict()

def handle(request_id):
    if request_id in response_cache:
        response_cache.move_to_end(request_id)
        return response_cache[request_id]
    body = "x" * (1024 * 1024)
    response_cache[request_id] = body
    if len(response_cache) > MAX_ENTRIES:
        response_cache.popitem(last=False)  # evict the least recently used
    return body

n = 0
while True:
    n += 1
    handle(f"req-{n}")
    if n % 10 == 0:
        print(f"processed {n} requests, cache size {len(response_cache)}", flush=True)
    time.sleep(0.25)
PY
kubectl -n lab-oom create configmap worker-code --from-file=worker.py=/tmp/worker.py \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
kubectl -n lab-oom rollout restart deploy/worker >/dev/null
kubectl -n lab-oom rollout status deploy/worker --timeout=120s
