#!/usr/bin/env bash
# Pick "docker compose" (v2 plugin) or the standalone "docker-compose".
if docker compose version >/dev/null 2>&1; then
  compose() { docker compose "$@"; }
elif command -v docker-compose >/dev/null 2>&1; then
  compose() { docker-compose "$@"; }
else
  echo "missing: docker compose (see labs/README.md)" >&2
  exit 1
fi
