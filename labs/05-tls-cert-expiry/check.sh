#!/usr/bin/env bash
# Exits 0 if the client can call https://web/ and the served cert has 7+ days left.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
if ! compose exec -T client curl -sS --max-time 3 --cacert /ca.crt https://web/; then
  echo "FAIL: TLS call from the client still fails."; exit 1
fi
served=$(compose run --rm -T --entrypoint sh tools -c 'apk add -q openssl >/dev/null; echo | openssl s_client -connect web:443 -servername web 2>/dev/null | openssl x509 -noout -checkend 604800 && echo VALID_7D' 2>/dev/null || true)
if grep -q VALID_7D <<<"$served"; then
  echo "PASS: nginx is serving a cert with at least 7 days left."
else
  echo "FAIL: the cert nginx is serving expires within 7 days."; exit 1
fi
