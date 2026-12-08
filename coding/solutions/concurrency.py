"""Concurrency problems in the style of an SRE coding round.

1. fetch_all: check many endpoints at once with a bounded number of workers,
   a per-call timeout, an overall deadline and retries. Returns one result per
   input, in input order, and never hangs.
2. Pipeline: a producer-consumer log pipeline with a bounded queue (so a slow
   consumer slows the producer instead of eating memory), several workers and
   a clean shutdown.
3. parallel_count: count words or status codes across many files, with one
   Counter per worker merged at the end instead of a shared, locked Counter.

Threads are the right tool here because the work waits on I/O. For CPU-bound
work in CPython, use processes (concurrent.futures.ProcessPoolExecutor).
"""
from __future__ import annotations

import queue
import threading
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait


def fetch_all(targets, fetch, workers: int = 8, timeout: float = 2.0,
              deadline: float = 10.0, retries: int = 1, clock=time.monotonic):
    """Call fetch(target, timeout) for every target. Return a list of (target, ok, value_or_error).

    fetch must honour its timeout argument (pass it to your HTTP client); a
    thread can't be killed from outside, so a fetch that ignores it keeps a
    worker busy. The overall deadline is enforced here regardless: anything not
    finished by then is reported as "deadline exceeded" and the call returns.
    """
    start = clock()
    results = {}
    attempts = {t: 0 for t in targets}
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        pending = {pool.submit(fetch, t, timeout): t for t in targets}
        for t in targets:
            attempts[t] = 1
        while pending:
            left = deadline - (clock() - start)
            if left <= 0:
                break
            done, _ = wait(pending, timeout=left, return_when=FIRST_COMPLETED)
            for fut in done:
                t = pending.pop(fut)
                try:
                    results[t] = (t, True, fut.result())
                except Exception as e:  # noqa: BLE001 - report every failure, don't crash the batch
                    if attempts[t] <= retries:
                        attempts[t] += 1
                        pending[pool.submit(fetch, t, timeout)] = t
                    else:
                        results[t] = (t, False, f"{type(e).__name__}: {e}")
        for fut, t in pending.items():
            fut.cancel()
            results.setdefault(t, (t, False, "deadline exceeded"))
    finally:
        # Don't wait for stragglers; their results are already discarded.
        pool.shutdown(wait=False, cancel_futures=True)
    return [results[t] for t in targets]


_STOP = object()


class Pipeline:
    """Read lines -> parse in N workers -> collect results.

        p = Pipeline(parse_fn, workers=4, maxsize=1000)
        results, errors = p.run(lines)

    A line that makes parse_fn raise is counted as an error, not a crash.
    The queue is bounded, so put() blocks when workers fall behind: that's
    backpressure. Each worker gets its own stop sentinel, so shutdown is clean
    and every queued line is processed before run() returns.
    """

    def __init__(self, parse_fn, workers: int = 4, maxsize: int = 1000):
        self.parse_fn = parse_fn
        self.workers = workers
        self.q: queue.Queue = queue.Queue(maxsize=maxsize)
        self.lock = threading.Lock()
        self.results: list = []
        self.errors = 0

    def _worker(self):
        local, bad = [], 0
        while True:
            item = self.q.get()
            if item is _STOP:
                break
            try:
                local.append(self.parse_fn(item))
            except Exception:  # noqa: BLE001
                bad += 1
        # One lock per worker at the end, not one per line.
        with self.lock:
            self.results.extend(local)
            self.errors += bad

    def run(self, lines):
        threads = [threading.Thread(target=self._worker, daemon=True) for _ in range(self.workers)]
        for t in threads:
            t.start()
        for line in lines:
            self.q.put(line)
        for _ in threads:
            self.q.put(_STOP)
        for t in threads:
            t.join()
        return self.results, self.errors


def parallel_count(paths, key_fn, workers: int = 4):
    """Count key_fn(line) over every line of every file, in parallel. Return a Counter.

    key_fn returns a key to count, or None to skip the line.
    """
    def count_file(path):
        c = Counter()
        with open(path, errors="replace") as f:
            for line in f:
                k = key_fn(line)
                if k is not None:
                    c[k] += 1
        return c

    total = Counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for c in pool.map(count_file, paths):
            total.update(c)
    return total
