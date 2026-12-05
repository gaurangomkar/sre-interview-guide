#!/usr/bin/env bash
# Usage: ./setup.sh          part 1: disk full, but du doesn't add up
#        ./setup.sh inodes   part 2: "No space left on device" with free space
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker
source ../lib/compose.sh

part="${1:-space}"
compose up -d >/dev/null 2>&1
sleep 2

case "$part" in
  space)
    # Write a big "rotated" log, delete it, keep the file descriptor open.
    compose exec -d shipper sh -c 'exec 3>/data/app.log.1; dd if=/dev/zero bs=1M count=100 >&3 2>/dev/null; rm -f /data/app.log.1; exec sleep infinity' 
    ;;
  inodes)
    # A "session cache" that writes one tiny file per session and never cleans up.
    compose exec -T app sh -c 'mkdir -p /data/cache/sessions; i=0; while touch /data/cache/sessions/s-$i 2>/dev/null; do i=$((i+1)); done; echo "cache wrote $i files"'
    ;;
  *) echo "unknown part: $part (use 'space' or 'inodes')" >&2; exit 1 ;;
esac

echo "Lab ready ($part). Start with: docker compose -p lab-disk logs -f app"
