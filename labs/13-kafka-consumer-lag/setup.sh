#!/usr/bin/env bash
# Starts a one-broker Kafka, a producer sending 60 orders a second and three
# billing workers that can each process about 40 a second. Nobody created the
# topic, so the broker made it on first use with its default settings.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
need docker
source ../lib/compose.sh
echo "Building the app image and starting Kafka (first run pulls about 500 MB)..."
compose build >/dev/null
compose up -d >/dev/null 2>&1
sleep 30
echo "Lab ready. The billing team says orders are being billed later and later."
echo "Look at the consumer group:"
echo "  docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server kafka:9092 --describe --group billing"
