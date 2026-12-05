#!/usr/bin/env bash
# Exits 0 when the app can create files and write its log again.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
compose exec -T app sh -c 'df -h /data | tail -1; df -i /data | tail -1'
if compose exec -T app sh -c 'echo ok > /data/uploads/check.tmp && rm /data/uploads/check.tmp && echo ok >> /data/app.log' 2>/dev/null; then
  echo "PASS: /data is writable and has free inodes."
else
  echo "FAIL: writes to /data still fail."; exit 1
fi
