#!/usr/bin/env bash
# Starts an Ansible control node and two web servers, then runs the team's
# deploy playbook twice, the way cron does every 10 minutes.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker
source ../lib/compose.sh
compose down >/dev/null 2>&1 || true
rm -rf ansible keys
cp -r ansible-broken ansible
mkdir -p keys
echo "Building images (first run takes a few minutes)..."
compose build >/dev/null
compose up -d >/dev/null 2>&1
compose exec -T control sh -c "ssh-keygen -q -t ed25519 -N '' -f /keys/id_ed25519 && chown $(id -u):$(id -g) /keys/id_ed25519 /keys/id_ed25519.pub && chmod 644 /keys/id_ed25519.pub"
sleep 3
for run in 1 2; do
  echo "=== deploy run $run"
  compose exec -T control ansible-playbook -i inventory.ini site.yml | sed -n '/PLAY RECAP/,$p'
done
echo "Lab ready. Pages: curl -si localhost:8091 ; curl -si localhost:8092"
