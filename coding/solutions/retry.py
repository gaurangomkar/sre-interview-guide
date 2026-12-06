"""Retry with exponential backoff, full jitter and an overall deadline."""
import random
import time


class RetryError(Exception):
    """Raised when all attempts fail; wraps the last error."""


def retry(fn, *, attempts=3, base=0.1, cap=5.0, deadline=None,
          retry_on=(ConnectionError, TimeoutError), idempotent=True,
          sleep=time.sleep, clock=time.monotonic, rand=random.random):
    """Call fn() until it succeeds.

    - Only retries exceptions in `retry_on`; anything else is raised at once.
    - Refuses to retry non-idempotent calls (a retried POST can charge twice).
    - Backoff is "full jitter": sleep a random time in [0, min(cap, base * 2**n)].
    - `deadline` (seconds) bounds the total time including sleeps.
    """
    if not idempotent:
        attempts = 1
    start = clock()
    last = None
    for n in range(attempts):
        try:
            return fn()
        except retry_on as e:
            last = e
            if n == attempts - 1:
                break
            delay = rand() * min(cap, base * (2 ** n))
            if deadline is not None and clock() - start + delay > deadline:
                break
            sleep(delay)
    raise RetryError(f"gave up after {n + 1} attempt(s)") from last
