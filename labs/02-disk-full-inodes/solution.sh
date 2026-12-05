#!/usr/bin/env bash
# Spoiler. Frees the deleted-but-open file and clears the session cache.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
# Part 1: restarting the process that holds the fd releases the blocks.
compose restart shipper >/dev/null 2>&1
# Part 2: remove the cache files. find+delete copes with huge directories.
compose exec -T app sh -c 'find /data/cache -type f -delete 2>/dev/null || true'
