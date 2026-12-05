#!/usr/bin/env bash
# Spoiler. Issues a 90-day cert and reloads nginx.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
./make-certs.sh server-days 90
# nginx keeps the old cert in memory until it reloads.
compose exec -T web nginx -s reload
