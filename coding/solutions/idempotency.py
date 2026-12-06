"""Idempotent payment handler.

A client sends an Idempotency-Key with each charge. Retrying with the same key
must return the first result, never charge twice, even when two copies of the
request arrive at the same moment.

This in-memory version uses a lock per key. In production the "store" is a
database table with a unique constraint on the key (insert-first wins), and
records expire after a retention period. Stripe's docs say keys can be pruned once
they are at least 24 hours old, and a request that clashes with a concurrent
one using the same key gets an error instead of waiting (wait=False here).
"""
import hashlib
import json
import threading
import time


class KeyReuseError(Exception):
    """Same key sent with a different request body."""


class InProgressError(Exception):
    """Another request with this key is still running (caller should retry later)."""


class PaymentHandler:
    def __init__(self, charge_fn, ttl=24 * 3600, clock=time.time, wait=True):
        self.charge_fn = charge_fn
        self.ttl = ttl
        self.clock = clock
        self.wait = wait            # block duplicates until the first finishes
        self.records = {}           # key -> {"hash", "state", "result", "at"}
        self.cond = threading.Condition()

    @staticmethod
    def _hash(body):
        return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()

    def _expire(self, now):
        for k in [k for k, r in self.records.items()
                  if r["state"] == "done" and now - r["at"] > self.ttl]:
            del self.records[k]

    def handle(self, key, body):
        h = self._hash(body)
        with self.cond:
            self._expire(self.clock())
            rec = self.records.get(key)
            while rec and rec["state"] == "running":
                if rec["hash"] != h:
                    raise KeyReuseError(key)
                if not self.wait:
                    raise InProgressError(key)
                self.cond.wait()
                rec = self.records.get(key)
            if rec:
                if rec["hash"] != h:
                    raise KeyReuseError(key)
                return rec["result"]
            self.records[key] = {"hash": h, "state": "running", "result": None, "at": 0}
        try:
            result = self.charge_fn(body)       # the slow external call, outside the lock
        except Exception:
            with self.cond:
                del self.records[key]           # failed: allow a clean retry
                self.cond.notify_all()
            raise
        with self.cond:
            self.records[key].update(state="done", result=result, at=self.clock())
            self.cond.notify_all()
        return result
