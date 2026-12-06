#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
compose down -v --rmi local >/dev/null 2>&1
rm -rf ansible keys
echo "Cleaned up."
