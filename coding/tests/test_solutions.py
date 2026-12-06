"""Tests for the worked coding solutions. Run from coding/: python3 -m unittest discover -s tests -v"""
import os
import sys
import tempfile
import threading
import time
import unittest
import warnings

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from solutions import (
    buffered_writer,
    buggy_parser,
    csv_merge,
    idempotency,
    log_query,
    log_status,
    rate_limiter,
    retry,
    router,
)


class FakeClock:
    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t


LOG = [
    '10.0.0.1 - - [06/Dec/2026:10:00:01 +0000] "GET /a HTTP/1.1" 200 12 "-" "curl"\n',
    '10.0.0.2 - - [06/Dec/2026:10:00:02 +0000] "GET /b HTTP/1.1" 500 0 "-" "curl"\n',
    'garbage line\n',
    '10.0.0.1 - - [06/Dec/2026:10:01:00 +0000] "POST /a HTTP/1.1" 200 5 "-" "curl"\n',
    '10.0.0.3 - - [06/Dec/2026:10:01:09 +0000] "GET /a HTTP/1.1" 404 5\n',
    '\n',
]


class TestLogStatus(unittest.TestCase):
    def test_counts_and_malformed(self):
        counts, bad = log_status.count_status(LOG)
        self.assertEqual(counts, {"200": 2, "500": 1, "404": 1})
        self.assertEqual(bad, 2)

    def test_top_per_minute(self):
        top = log_status.top_paths_per_minute(LOG, n=1)
        self.assertEqual(top["06/Dec/2026:10:00"][0][1], 1)
        self.assertEqual(top["06/Dec/2026:10:01"], [("/a", 2)])

    def test_streams_a_generator(self):
        gen = (line for line in LOG * 1000)
        counts, _ = log_status.count_status(gen)
        self.assertEqual(counts["200"], 2000)


class TestCsvMerge(unittest.TestCase):
    LEFT = "id,name,qty,price\n1,bolt,10,0.5\n2,nut,5,0.2\n,orphan,1,1\n"
    RIGHT = "id,name,qty,price\n2,nut,,0.3\n3,washer,100,0.1\n"

    def test_merge_rules(self):
        merged, conflicts = csv_merge.merge(self.LEFT, self.RIGHT)
        self.assertEqual(set(merged), {"1", "2", "3"})
        self.assertEqual(merged["2"]["qty"], "5")        # empty right value doesn't win
        self.assertEqual(merged["2"]["price"], "0.3")    # non-empty right value wins
        self.assertEqual(conflicts, [("2", "price", "0.2", "0.3")])

    def test_sorted_by_total(self):
        merged, _ = csv_merge.merge(self.LEFT, self.RIGHT)
        lines = csv_merge.to_csv(merged).splitlines()
        self.assertEqual(lines[0], "id,name,price,qty,total")
        self.assertEqual([line.split(",")[0] for line in lines[1:]], ["3", "1", "2"])


class TestRateLimiter(unittest.TestCase):
    def test_bucket_burst_then_refill(self):
        clk = FakeClock()
        b = rate_limiter.TokenBucket(rate=2, capacity=3, clock=clk)
        self.assertEqual([b.allow() for _ in range(4)], [True, True, True, False])
        clk.t = 0.5                                   # one token back
        self.assertTrue(b.allow())
        self.assertFalse(b.allow())
        clk.t = 100                                   # never above capacity
        self.assertEqual(sum(b.allow() for _ in range(10)), 3)

    def test_per_key_isolated(self):
        lim = rate_limiter.PerKeyLimiter(rate=1, capacity=1, clock=FakeClock())
        self.assertTrue(lim.allow("alice"))
        self.assertFalse(lim.allow("alice"))
        self.assertTrue(lim.allow("bob"))

    def test_sliding_window(self):
        clk = FakeClock()
        w = rate_limiter.SlidingWindowLog(limit=2, window=10, clock=clk)
        self.assertTrue(w.allow())
        clk.t = 5
        self.assertTrue(w.allow())
        self.assertFalse(w.allow())
        clk.t = 10                                    # first event falls out
        self.assertTrue(w.allow())
        self.assertFalse(w.allow())

    def test_thread_safe(self):
        b = rate_limiter.TokenBucket(rate=0.0001, capacity=100)
        results = []

        def worker():
            for _ in range(50):
                results.append(b.allow())
        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sum(results), 100)


class TestRetry(unittest.TestCase):
    def flaky(self, failures, exc=ConnectionError):
        state = {"n": 0}

        def fn():
            state["n"] += 1
            if state["n"] <= failures:
                raise exc("boom")
            return "ok"
        return fn, state

    def test_succeeds_after_retries(self):
        fn, state = self.flaky(2)
        sleeps = []
        self.assertEqual(retry.retry(fn, attempts=3, sleep=sleeps.append, rand=lambda: 1.0), "ok")
        self.assertEqual(state["n"], 3)
        self.assertEqual(sleeps, [0.1, 0.2])            # base * 2**n with jitter = 1.0

    def test_gives_up(self):
        fn, _ = self.flaky(5)
        with self.assertRaises(retry.RetryError) as cm:
            retry.retry(fn, attempts=3, sleep=lambda s: None)
        self.assertIsInstance(cm.exception.__cause__, ConnectionError)

    def test_non_retryable_raised_at_once(self):
        fn, state = self.flaky(1, exc=ValueError)
        with self.assertRaises(ValueError):
            retry.retry(fn, attempts=5, sleep=lambda s: None)
        self.assertEqual(state["n"], 1)

    def test_not_idempotent_single_attempt(self):
        fn, state = self.flaky(1)
        with self.assertRaises(retry.RetryError):
            retry.retry(fn, attempts=5, idempotent=False, sleep=lambda s: None)
        self.assertEqual(state["n"], 1)

    def test_deadline(self):
        clk = FakeClock()
        fn, state = self.flaky(100)

        def sleep(s):
            clk.t += s
        with self.assertRaises(retry.RetryError):
            retry.retry(fn, attempts=100, base=1, cap=1, deadline=3.5,
                        sleep=sleep, clock=clk, rand=lambda: 1.0)
        self.assertEqual(state["n"], 4)                 # sleeps 1+1+1, a 4th would pass 3.5

    def test_cap(self):
        fn, _ = self.flaky(6)
        sleeps = []
        retry.retry(fn, attempts=7, base=1, cap=4, sleep=sleeps.append, rand=lambda: 1.0)
        self.assertEqual(sleeps, [1, 2, 4, 4, 4, 4])


class TestIdempotency(unittest.TestCase):
    def test_same_key_charges_once(self):
        calls = []
        h = idempotency.PaymentHandler(lambda b: calls.append(b) or {"charge": len(calls)})
        r1 = h.handle("k1", {"amount": 10})
        r2 = h.handle("k1", {"amount": 10})
        self.assertEqual(r1, r2)
        self.assertEqual(len(calls), 1)

    def test_key_reuse_with_different_body(self):
        h = idempotency.PaymentHandler(lambda b: "ok")
        h.handle("k1", {"amount": 10})
        with self.assertRaises(idempotency.KeyReuseError):
            h.handle("k1", {"amount": 99})

    def test_concurrent_duplicates(self):
        calls = []

        def slow_charge(body):
            calls.append(body)
            time.sleep(0.05)
            return "charged"
        h = idempotency.PaymentHandler(slow_charge)
        results = []
        threads = [threading.Thread(target=lambda: results.append(h.handle("k", {"a": 1})))
                   for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(calls), 1)
        self.assertEqual(results, ["charged"] * 10)

    def test_failure_allows_retry(self):
        state = {"n": 0}

        def charge(body):
            state["n"] += 1
            if state["n"] == 1:
                raise ConnectionError("card network down")
            return "ok"
        h = idempotency.PaymentHandler(charge)
        with self.assertRaises(ConnectionError):
            h.handle("k", {"a": 1})
        self.assertEqual(h.handle("k", {"a": 1}), "ok")

    def test_expiry(self):
        clk = FakeClock()
        calls = []
        h = idempotency.PaymentHandler(lambda b: calls.append(1) or len(calls), ttl=60, clock=clk)
        h.handle("k", {"a": 1})
        clk.t = 61
        self.assertEqual(h.handle("k", {"a": 1}), 2)


class TestBufferedWriter(unittest.TestCase):
    def test_flush_on_size_and_close(self):
        out = []
        with buffered_writer.BufferedWriter(out.append, max_bytes=4) as w:
            w.write(b"ab")
            self.assertEqual(out, [])
            w.write(b"cdefghij")
            self.assertEqual(out, [b"abcd", b"efgh"])
        self.assertEqual(out, [b"abcd", b"efgh", b"ij"])

    def test_flush_on_demand_and_closed(self):
        out = []
        w = buffered_writer.BufferedWriter(out.append, max_bytes=100)
        w.write(b"x")
        w.flush()
        w.flush()                                      # empty flush writes nothing
        self.assertEqual(out, [b"x"])
        w.close()
        with self.assertRaises(ValueError):
            w.write(b"y")

    def test_ring_buffer(self):
        r = buffered_writer.RingBuffer(3)
        for i in range(5):
            r.append(i)
        self.assertEqual(r.items(), [2, 3, 4])
        self.assertEqual(len(r), 3)
        with self.assertRaises(ValueError):
            buffered_writer.RingBuffer(0)


class TestLogQuery(unittest.TestCase):
    def test_example(self):
        out = list(log_query.run([
            "Q: database timeout\n",
            "Q: timeout\n",
            "payments: database timeout after 30s\n",
            "Q: disk full\n",
            "cache timeout\n",
            "nothing here\n",
            "disk is full\n",
        ]))
        self.assertEqual(out, [
            "ACK: database timeout; ID=1",
            "ACK: timeout; ID=2",
            "M: payments: database timeout after 30s; Q=1,2",
            "ACK: disk full; ID=3",
            "M: cache timeout; Q=2",
            "M: disk is full; Q=3",
        ])

    def test_repeated_words_in_line(self):
        m = log_query.Matcher()
        m.add_query("a b")
        self.assertEqual(m.match("a a a"), [])
        self.assertEqual(m.match("b a a"), [1])


class TestRouter(unittest.TestCase):
    def setUp(self):
        self.r = router.Router()
        self.r.add("/users/me", lambda req: "me")
        self.r.add("/users/:id", lambda req, id: f"user {id}")
        self.r.add("/users/:id/posts", lambda req, id: f"posts of {id}")
        self.r.add("/static/*", lambda req, **kw: f"file {kw['*']}")
        self.r.add("/*", lambda req, **kw: "catch-all")

    def test_precedence(self):
        self.assertEqual(self.r.dispatch("/users/me"), "me")
        self.assertEqual(self.r.dispatch("/users/42"), "user 42")
        self.assertEqual(self.r.dispatch("/users/42/posts?page=2"), "posts of 42")
        self.assertEqual(self.r.dispatch("/static/css/site.css"), "file css/site.css")
        self.assertEqual(self.r.dispatch("/users/42/other"), "catch-all")

    def test_404_and_middleware(self):
        r = router.Router()
        r.add("/a", lambda req: "A")
        seen = []

        def log(req, nxt):
            seen.append(req["path"])
            return nxt(req)

        def upper(req, nxt):
            res = nxt(req)
            return res.upper() if isinstance(res, str) else res
        r.use(log)
        r.use(upper)
        r.add("/b", lambda req: "b")
        self.assertEqual(r.dispatch("/b"), "B")
        self.assertEqual(r.dispatch("/nope"), (404, "not found"))
        self.assertEqual(seen, ["/b", "/nope"])

    def test_bad_patterns(self):
        with self.assertRaises(ValueError):
            self.r.add("/a/*/b", lambda req: None)
        with self.assertRaises(ValueError):
            self.r.add("/users/:name", lambda req, name: None)


class TestBuggyParser(unittest.TestCase):
    TEXT = ("2026-12-06T10:00:01Z ERROR payments timeout\n"
            "\n"
            "2026-12-06T10:00:02Z  ERROR  payments  timeout\n"
            "2026-12-06T10:00:03Z INFO payments ok\n"
            "2026-12-06T10:00:04Z ERROR search 500\n")

    def setUp(self):
        fd, self.path = tempfile.mkstemp()
        with os.fdopen(fd, "w") as f:
            f.write(self.TEXT)

    def tearDown(self):
        os.unlink(self.path)

    def test_buggy_version_crashes(self):
        warnings.simplefilter("ignore", ResourceWarning)   # bug 2 leaks the file on purpose
        with self.assertRaises((IndexError, KeyError)):
            buggy_parser.errors_per_service_buggy(self.path)

    def test_fixed(self):
        self.assertEqual(buggy_parser.errors_per_service(self.path),
                         {"payments": 2, "search": 1})
        self.assertEqual(buggy_parser.errors_per_service(self.path),
                         {"payments": 2, "search": 1})     # no state leaks between calls


if __name__ == "__main__":
    unittest.main()
