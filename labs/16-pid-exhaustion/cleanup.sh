#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
compose down -v >/dev/null 2>&1
rm -rf compose.override.yaml app-fixed
echo "Cleaned up."
