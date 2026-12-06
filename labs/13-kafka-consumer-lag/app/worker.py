"""Billing worker: one consumer in the 'billing' group.

Each order takes 25 ms to process (a database write and a call to the
payments API), so one worker handles about 40 orders a second.
Offsets are stored only after an order is processed, then committed in the
background, so a crash re-processes at most a second or so of orders.
"""
import socket
import time

from confluent_kafka import Consumer

PROCESS_SECONDS = 0.025
name = socket.gethostname()

c = Consumer({
    "bootstrap.servers": "kafka:9092",
    "group.id": "billing",
    "auto.offset.reset": "earliest",
    "enable.auto.commit": True,
    "enable.auto.offset.store": False,
    "auto.commit.interval.ms": 1000,
    "topic.metadata.refresh.interval.ms": 5000,
})


def on_assign(consumer, partitions):
    print(f"{name} assigned partitions: {[p.partition for p in partitions]}", flush=True)


c.subscribe(["orders"], on_assign=on_assign)
done = 0
while True:
    msg = c.poll(1.0)
    if msg is None:
        continue
    if msg.error():
        print(f"{name} error: {msg.error()}", flush=True)
        continue
    time.sleep(PROCESS_SECONDS)          # the actual work
    c.store_offsets(msg)
    done += 1
    if done % 400 == 0:
        print(f"{name} processed {done}", flush=True)
