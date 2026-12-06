#!/usr/bin/env bash
# Passes when both servers serve release 2 with the X-Served-By header, and a
# second run of the playbook changes nothing and doesn't restart nginx.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
fail() { echo "FAIL: $*"; exit 1; }
play() { compose exec -T control ansible-playbook -i inventory.ini site.yml; }
pids() { for h in web1 web2; do compose exec -T "$h" cat /run/nginx.pid 2>/dev/null || echo none; done | tr '\n' ' '; }
play >/dev/null || fail "the playbook failed"
before=$(pids)
recap=$(play | sed -n '/PLAY RECAP/,$p') || fail "the playbook failed on the second run"
after=$(pids)
echo "$recap"
for port in 8091 8092; do
  page=$(curl -si "localhost:$port/") || fail "nothing answering on $port"
  echo "$page" | grep -q 'shop v2' || fail "port $port doesn't serve release 2"
  echo "$page" | grep -qi '^X-Served-By:' || fail "port $port is missing the X-Served-By header"
done
echo "$recap" | grep -E '^web[12] ' | grep -qv 'changed=0' && fail "the second run still reports changes"
[ "$before" = "$after" ] || fail "nginx was restarted although nothing changed (pids $before -> $after)"
echo "PASS"
