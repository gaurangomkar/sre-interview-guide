#!/usr/bin/env bash
# Spoiler. Gives the API a resolv.conf without the dead server and restarts it.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
cat > resolv.fixed.conf <<'CONF'
# Dead resolver removed. Docker's embedded DNS only.
nameserver 127.0.0.11
options ndots:0 timeout:1 attempts:2
CONF
cat > compose.override.yaml <<'YAML'
services:
  api:
    volumes: !override
      - ./app:/app:ro
      - ./resolv.fixed.conf:/etc/resolv.conf:ro
YAML
compose up -d --force-recreate api >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:8095/healthz >/dev/null 2>&1 && break
  sleep 1
done
echo "API restarted with the fixed resolv.conf."
