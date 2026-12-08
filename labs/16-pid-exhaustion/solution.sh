#!/usr/bin/env bash
# Spoiler. Replaces thread-per-event auditing with one worker, a bounded
# queue and a timeout, then restarts the API.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
rm -rf app-fixed && cp -r app app-fixed
python3 - <<'PY'
p = "app-fixed/server.py"
src = open(p).read()
old = src[src.index("def ship_audit(event):"):src.index("class Handler")]
new = '''AUDIT_QUEUE = queue.Queue(maxsize=1000)
DROPPED = 0


def ship_audit(event):
    # Send the audit record and wait for the sink's ack, but not forever.
    with socket.create_connection(("audit", 7100), timeout=2) as s:
        s.sendall((json.dumps(event) + "\\n").encode())
        s.recv(16)


def audit_worker():
    while True:
        event = AUDIT_QUEUE.get()
        try:
            ship_audit(event)
        except OSError as e:
            print(f"audit failed: {e}", flush=True)


def audit(event):
    # One worker thread, a bounded queue: when the sink is down we drop and
    # count audit events instead of growing without limit.
    global DROPPED
    try:
        AUDIT_QUEUE.put_nowait(event)
    except queue.Full:
        DROPPED += 1


threading.Thread(target=audit_worker, daemon=True).start()


'''
src = src.replace(old, new).replace("import json\n", "import json\nimport queue\n", 1)
open(p, "w").write(src)
PY
cat > compose.override.yaml <<'YAML'
services:
  api:
    volumes: !override
      - ./app-fixed:/app:ro
YAML
compose up -d --force-recreate api >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:8094/healthz >/dev/null 2>&1 && break
  sleep 1
done
echo "API restarted with the fix."
