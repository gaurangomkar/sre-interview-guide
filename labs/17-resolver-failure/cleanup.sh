#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
compose down -v >/dev/null 2>&1
rm -f compose.override.yaml resolv.fixed.conf
echo "Cleaned up."
