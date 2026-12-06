#!/usr/bin/env bash
# Starts a one-member etcd with a 64 MB quota and a controller that rewrites a big key.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker
source ../lib/compose.sh
rm -f compose.override.yaml
mkdir -p control
echo every-loop > control/mode
compose up -d >/dev/null 2>&1
echo "Lab ready. Watch the controller: docker compose logs -f writer"
echo "It takes under a minute to break."
