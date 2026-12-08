#!/usr/bin/env bash
# Spoiler. Fixes the leak (close the socket on every path) and restarts the API.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
rm -rf app-fixed && cp -r app app-fixed
python3 - <<'PY'
import re
p = "app-fixed/server.py"
src = open(p).read()
old = src[src.index("def lookup(user):"):src.index("class Handler")]
new = '''def lookup(user):
    with socket.create_connection(("cache", 7000), timeout=2) as s:
        with LOCK:
            IN_FLIGHT.append(s)
        try:
            s.sendall(f"GET user:{user}\\n".encode())
            reply = s.recv(200).decode().strip()
        finally:
            with LOCK:
                IN_FLIGHT.remove(s)
    if reply.startswith("ERR"):
        raise CacheBusy(reply)
    return reply[3:]


'''
open(p, "w").write(src.replace(old, new))
PY
cat > compose.override.yaml <<'YAML'
services:
  api:
    volumes: !override
      - ./app-fixed:/app:ro
YAML
compose up -d --force-recreate api >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:8093/healthz >/dev/null 2>&1 && break
  sleep 1
done
echo "API restarted with the fix."
