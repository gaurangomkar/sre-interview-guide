"""Sends 60 order events a second to the 'orders' topic, keyed by customer."""
import json
import os
import random
import time

from confluent_kafka import Producer

RATE = int(os.environ.get("RATE", "60"))
p = Producer({
    "bootstrap.servers": "kafka:9092",
    "topic.metadata.refresh.interval.ms": 5000,   # notice new partitions within seconds
})
n = 0
start = time.monotonic()
while True:
    n += 1
    key = f"customer-{random.randint(1, 500)}"
    p.produce("orders", key=key, value=json.dumps({"order": n, "customer": key, "ts": time.time()}))
    p.poll(0)
    # pace to RATE messages per second without drifting
    delay = start + n / RATE - time.monotonic()
    if delay > 0:
        time.sleep(delay)
    if n % (RATE * 10) == 0:
        print(f"produced {n}", flush=True)
