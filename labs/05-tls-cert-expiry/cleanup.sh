#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
compose --profile tools down >/dev/null 2>&1
rm -rf certs
echo "Cleaned up."
