"""Rate limiters: a token bucket (per key) and a sliding-window log.

The clock is injectable so tests don't sleep.
"""
import threading
import time
from collections import deque


class TokenBucket:
    """Allows bursts up to `capacity`, refilling at `rate` tokens per second."""

    def __init__(self, rate, capacity, clock=time.monotonic):
        self.rate = float(rate)
        self.capacity = float(capacity)
        self.clock = clock
        self.tokens = float(capacity)
        self.last = clock()
        self.lock = threading.Lock()

    def allow(self, cost=1.0):
        with self.lock:
            now = self.clock()
            self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
            self.last = now
            if self.tokens >= cost:
                self.tokens -= cost
                return True
            return False


class PerKeyLimiter:
    """One bucket per user or API key, created on first use.

    Follow-up worth mentioning: in production you'd evict idle buckets (an LRU
    or a TTL), or memory grows with the number of distinct keys.
    """

    def __init__(self, rate, capacity, clock=time.monotonic):
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.buckets = {}
        self.lock = threading.Lock()

    def allow(self, key):
        with self.lock:
            b = self.buckets.get(key)
            if b is None:
                b = self.buckets[key] = TokenBucket(self.rate, self.capacity, self.clock)
        return b.allow()


class SlidingWindowLog:
    """At most `limit` events in any `window` seconds. Exact, but memory is O(limit)."""

    def __init__(self, limit, window, clock=time.monotonic):
        self.limit, self.window, self.clock = limit, window, clock
        self.events = deque()

    def allow(self):
        now = self.clock()
        while self.events and self.events[0] <= now - self.window:
            self.events.popleft()
        if len(self.events) < self.limit:
            self.events.append(now)
            return True
        return False
