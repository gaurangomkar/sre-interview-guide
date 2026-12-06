#!/usr/bin/env bash
# Raise the CPU limit so a burst of 4 parallel requests fits in one 100 ms period.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
cat > compose.override.yaml <<'YAML'
services:
  api:
    cpus: 4
YAML
compose up -d >/dev/null 2>&1
echo "API restarted with a 4 CPU limit."
