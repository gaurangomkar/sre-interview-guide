#!/usr/bin/env bash
# Usage: ./make-certs.sh ca                          create the lab CA
#        ./make-certs.sh server NOT_BEFORE NOT_AFTER   dates as YYYYMMDDHHMMSSZ
#        ./make-certs.sh server-days DAYS              valid from now for DAYS
# Runs openssl in a container so your host
# openssl version doesn't matter.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p certs
run_openssl() {
  docker run --rm -v "$PWD/certs:/certs" -w /certs alpine:3.22 \
    sh -c "apk add -q --no-cache openssl >/dev/null && $1 && chown -R $(id -u):$(id -g) /certs"
}
case "$1" in
  ca)
    run_openssl 'openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 3650 -subj "/CN=SRE Labs CA" 2>/dev/null'
    ;;
  server)
    run_openssl "openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj '/CN=web' 2>/dev/null &&
      openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
        -not_before $2 -not_after $3 -extfile /dev/stdin -out server.crt 2>/dev/null <<'EXT'
subjectAltName=DNS:web
EXT
      chmod 644 server.key"
    ;;
  server-days)
    run_openssl "openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj '/CN=web' 2>/dev/null &&
      openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
        -days $2 -extfile /dev/stdin -out server.crt 2>/dev/null <<'EXT'
subjectAltName=DNS:web
EXT
      chmod 644 server.key"
    ;;
  *) echo "usage: $0 ca | server NOT_BEFORE NOT_AFTER | server-days DAYS" >&2; exit 1 ;;
esac
