#!/usr/bin/env bash
# Creates a lab CA and a server certificate that expired on 1 Dec 2025,
# then starts nginx and a client that calls it.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker
source ../lib/compose.sh
compose down >/dev/null 2>&1 || true
rm -rf certs
./make-certs.sh ca
./make-certs.sh server 20250101000000Z 20251201000000Z
compose up -d web client >/dev/null 2>&1
echo "Lab ready. Start with: docker compose -p lab-tls logs -f client"
