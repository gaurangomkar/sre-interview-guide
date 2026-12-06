#!/usr/bin/env bash
# The topic has one partition, and a partition is consumed by at most one
# member of a group, so two of the three workers sit idle. Add partitions so
# the work spreads, then wait for the backlog to drain.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/compose.sh
compose exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --alter --topic orders --partitions 6
echo "Partitions added. Waiting for the group to rebalance and the backlog to drain..."
for _ in $(seq 1 30); do
  if ./check.sh >/dev/null 2>&1; then echo "Drained."; exit 0; fi
  sleep 5
done
echo "Still draining; run ./check.sh again in a minute."
