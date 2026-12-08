"""Tests for the Google-style coding problems (interview/google/coding.md).

Run from coding/: python3 -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from solutions import concurrency, human_size, processes, sessions, unix_tools


def write(path, data, mode="w"):
    with open(path, mode) as f:
        f.write(data)


class HumanSizeTest(unittest.TestCase):
    def test_parse(self):
        cases = {
            "0": 0, "512": 512, "512B": 512, "1K": 1024, "1.5K": 1536, "1k": 1024,
            "2 MiB": 2 * 1024 ** 2, "1.5kB": 1500, "10GB": 10 * 1000 ** 3,
            "1G": 1024 ** 3, " 3T ": 3 * 1024 ** 4, "0.1K": 102,
        }
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(human_size.parse_size(text), want)

    def test_parse_rejects(self):
        for bad in ["", "K", "1.5", "-1K", "1X", "1Ki", "1 0K", "abc", "1.K"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                human_size.parse_size(bad)

    def test_format(self):
        self.assertEqual(human_size.format_size(0), "0")
        self.assertEqual(human_size.format_size(1023), "1023")
        self.assertEqual(human_size.format_size(1024), "1K")
        self.assertEqual(human_size.format_size(1536), "1.5K")
        self.assertEqual(human_size.format_size(10 * 1024 ** 2), "10M")
        self.assertEqual(human_size.format_size(1500, base=1000), "1.5K")

    def test_round_trip(self):
        for n in [1024, 1536, 5 * 1024 ** 3, 7 * 1024 ** 5]:
            self.assertEqual(human_size.parse_size(human_size.format_size(n)), n)

    def test_total_reports_line_number(self):
        self.assertEqual(human_size.total(["1K", "", "1K"]), 2048)
        with self.assertRaisesRegex(ValueError, "line 2"):
            human_size.total(["1K", "lots"])


LOG = """\
2026-11-03T10:00:00Z,alice,login
2026-11-03T10:10:00Z,alice,view
2026-11-03T10:05:00Z,bob,login
not,a valid line
2026-11-03T11:00:01Z,alice,view
2026-11-03T11:20:00Z,alice,logout
1762167600,carol,login

2026-11-03T12:00:00Z,bob,view
"""


class SessionsTest(unittest.TestCase):
    def test_any_order(self):
        counts, bad = sessions.sessions_per_user(LOG.splitlines(), gap=1800)
        # alice: 10:00, 10:10 | 11:00:01 (gap 50 min), 11:20 -> 2 sessions
        self.assertEqual(counts, {"alice": 2, "bob": 2, "carol": 1})
        self.assertEqual(bad, 1)

    def test_gap_boundary_is_inclusive(self):
        lines = ["0,u,a", "1800,u,b", "3601,u,c"]
        counts, _ = sessions.sessions_per_user(lines, gap=1800)
        self.assertEqual(counts["u"], 2)  # exactly 1800 s continues; 1801 s starts a new one

    def test_stream_matches_batch(self):
        lines = sorted(
            (ln for ln in LOG.splitlines() if sessions.parse(ln)),
            key=lambda ln: sessions.parse(ln)[0],
        )
        got = {}
        for user, start, end, n in sessions.stream_sessions(lines, gap=1800):
            self.assertLessEqual(start, end)
            got[user] = got.get(user, 0) + 1
        self.assertEqual(got, sessions.sessions_per_user(lines)[0])

    def test_stream_rejects_out_of_order(self):
        with self.assertRaises(ValueError):
            list(sessions.stream_sessions(["10,u,a", "5,u,b"]))

    def test_stream_expires_idle_users(self):
        # bob's session must be emitted as soon as alice's event shows it's over
        out = sessions.stream_sessions(["0,bob,a", "5000,alice,b", "5001,alice,c"], gap=1800)
        first = next(out)
        self.assertEqual(first[0], "bob")


class UnixToolsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(os.path.join(self.root, "a", "b"))
        with open(os.path.join(self.root, "a", "big.log"), "wb") as f:
            f.write(b"x" * 100_000)
        with open(os.path.join(self.root, "a", "b", "small.txt"), "w") as f:
            f.write("hi")
        os.link(os.path.join(self.root, "a", "big.log"), os.path.join(self.root, "a", "b", "big-link.log"))
        os.symlink("../big.log", os.path.join(self.root, "a", "b", "sym.log"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_du_counts_hard_links_once(self):
        totals = unix_tools.du(self.root)
        a, b = os.path.join(self.root, "a"), os.path.join(self.root, "a", "b")
        big_blocks = os.lstat(os.path.join(self.root, "a", "big.log")).st_blocks * 512
        self.assertGreaterEqual(totals[a], big_blocks)
        self.assertLess(totals[a], 2 * big_blocks)  # counted once, not twice
        self.assertGreaterEqual(totals[self.root], totals[a])
        self.assertGreaterEqual(totals[a], totals[b])
        self.assertEqual(totals["errors"], [])

    def test_find(self):
        logs = list(unix_tools.find(self.root, name="*.log"))
        self.assertEqual([os.path.basename(p) for p in logs], ["big.log", "big-link.log", "sym.log"])
        files = list(unix_tools.find(self.root, name="*.log", ftype="f"))
        self.assertEqual(len(files), 2)
        big = list(unix_tools.find(self.root, ftype="f", min_size=50_000))
        self.assertEqual(len(big), 2)  # the file and its hard link
        dirs = list(unix_tools.find(self.root, ftype="d"))
        self.assertEqual(dirs[0], self.root)
        old = os.path.join(self.root, "a", "b", "small.txt")
        os.utime(old, (time.time() - 3 * 86400,) * 2)
        recent = list(unix_tools.find(self.root, ftype="f", max_age_s=86400))
        self.assertNotIn(old, recent)

    def test_ps_on_fake_proc(self):
        proc = os.path.join(self.root, "proc")
        for pid, stat, status, cmd in [
            ("1", "1 (systemd) S 0 1 1", "Threads:\t1\nVmRSS:\t   9000 kB\n", b"/sbin/init\0splash\0"),
            ("42", "42 (my (odd) app) R 1 42 42", "Threads:\t31502\nVmRSS:\t 512000 kB\n", b"java\0-jar\0app.jar\0"),
            ("7", "7 (kworker/0:1) I 2 0 0", "Threads:\t1\n", b""),
        ]:
            os.makedirs(os.path.join(proc, pid))
            write(os.path.join(proc, pid, "stat"), stat)
            write(os.path.join(proc, pid, "status"), status)
            write(os.path.join(proc, pid, "cmdline"), cmd, "wb")
        os.makedirs(os.path.join(proc, "99"))  # a process that exited mid-read: no files
        os.makedirs(os.path.join(proc, "self"))
        got = unix_tools.ps(proc)
        self.assertEqual([p["pid"] for p in got], [1, 7, 42])
        odd = got[2]
        self.assertEqual(odd["comm"], "my (odd) app")
        self.assertEqual((odd["state"], odd["ppid"], odd["threads"], odd["rss_kb"]), ("R", 1, 31502, 512000))
        self.assertEqual(odd["cmdline"], "java -jar app.jar")
        self.assertEqual(got[1]["cmdline"], "[kworker/0:1]")

    def test_ps_on_real_proc(self):
        if not os.path.isdir("/proc/self"):
            self.skipTest("no /proc")
        me = [p for p in unix_tools.ps() if p["pid"] == os.getpid()]
        self.assertEqual(len(me), 1)
        self.assertIn("python", me[0]["comm"])

    def test_tail_follow_handles_rotation_and_truncation(self):
        path = os.path.join(self.root, "app.log")
        write(path, "old line before we started\n")
        steps = iter([
            lambda: write(path, "one\ntw", "a"),
            lambda: write(path, "o\n", "a"),
            lambda: (os.rename(path, path + ".1"), write(path, "three\n")),
            lambda: write(path, "4\n"),  # truncate and rewrite
        ])

        def stop():
            try:
                next(steps)()
                return False
            except StopIteration:
                return True

        got = list(unix_tools.tail_follow(path, stop=stop, sleep=lambda s: None))
        self.assertEqual(got, ["one", "two", "three", "4"])


class FetchAllTest(unittest.TestCase):
    def test_results_in_order_with_retry_and_failure(self):
        calls = {}
        lock = threading.Lock()

        def fetch(target, timeout):
            with lock:
                calls[target] = calls.get(target, 0) + 1
                n = calls[target]
            if target == "flaky" and n == 1:
                raise ConnectionError("reset")
            if target == "down":
                raise TimeoutError("timed out")
            return f"{target}:200"

        out = concurrency.fetch_all(["a", "flaky", "down", "b"], fetch, workers=2, retries=1)
        self.assertEqual(out[0], ("a", True, "a:200"))
        self.assertEqual(out[1], ("flaky", True, "flaky:200"))
        self.assertEqual(out[2][:2], ("down", False))
        self.assertIn("TimeoutError", out[2][2])
        self.assertEqual(calls["down"], 2)

    def test_deadline_returns_on_time(self):
        def fetch(target, timeout):
            if target == "hang":
                time.sleep(2)
            return "ok"

        start = time.monotonic()
        out = concurrency.fetch_all(["x", "hang"], fetch, workers=2, deadline=0.3)
        self.assertLess(time.monotonic() - start, 1.5)
        self.assertEqual(out[0], ("x", True, "ok"))
        self.assertEqual(out[1], ("hang", False, "deadline exceeded"))

    def test_bounded_workers(self):
        active, peak = [0], [0]
        lock = threading.Lock()

        def fetch(target, timeout):
            with lock:
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            time.sleep(0.02)
            with lock:
                active[0] -= 1
            return target

        concurrency.fetch_all(list(range(20)), fetch, workers=3)
        self.assertLessEqual(peak[0], 3)


class PipelineTest(unittest.TestCase):
    def test_all_lines_processed_and_errors_counted(self):
        def parse(line):
            if line.startswith("bad"):
                raise ValueError(line)
            return int(line)

        lines = [str(i) for i in range(1000)] + ["bad1", "bad2"]
        results, errors = concurrency.Pipeline(parse, workers=4, maxsize=10).run(lines)
        self.assertEqual(sorted(results), list(range(1000)))
        self.assertEqual(errors, 2)

    def test_backpressure_bounds_the_queue(self):
        seen = []

        def slow(line):
            time.sleep(0.001)
            return line

        p = concurrency.Pipeline(slow, workers=1, maxsize=5)

        def watch():
            while not done.is_set():
                seen.append(p.q.qsize())
                time.sleep(0.001)

        done = threading.Event()
        w = threading.Thread(target=watch)
        w.start()
        p.run(range(200))
        done.set()
        w.join()
        self.assertLessEqual(max(seen), 6)  # maxsize, plus the stop sentinel race


class ParallelCountTest(unittest.TestCase):
    def test_counts_merge(self):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i in range(5):
                p = os.path.join(d, f"{i}.log")
                with open(p, "w") as f:
                    f.write("GET 200\nGET 500\nPOST 200\njunk\n")
                paths.append(p)

            def key(line):
                parts = line.split()
                return parts[1] if len(parts) == 2 and parts[1].isdigit() else None

            c = concurrency.parallel_count(paths, key, workers=3)
        self.assertEqual(c, {"200": 10, "500": 5})


@unittest.skipUnless(os.name == "posix", "needs POSIX process groups")
class ProcessesTest(unittest.TestCase):
    def test_normal_exit(self):
        rc, out, err, timed_out = processes.run_with_timeout(["sh", "-c", "echo hi; echo oops >&2; exit 3"], timeout=5)
        self.assertEqual((rc, out, err, timed_out), (3, "hi\n", "oops\n", False))

    def test_timeout_kills_grandchildren(self):
        with tempfile.TemporaryDirectory() as d:
            marker = os.path.join(d, "survived")
            # The shell starts a background grandchild that would write the marker after 1 s.
            script = f"(sleep 1; touch {marker}) & sleep 30"
            start = time.monotonic()
            rc, _, _, timed_out = processes.run_with_timeout(["sh", "-c", script], timeout=0.3, grace=0.5)
            self.assertTrue(timed_out)
            self.assertLess(time.monotonic() - start, 5)
            self.assertLess(rc, 0)
            time.sleep(1.5)
            self.assertFalse(os.path.exists(marker), "grandchild outlived the timeout")

    def test_sigkill_after_grace(self):
        rc, _, _, timed_out = processes.run_with_timeout(
            ["sh", "-c", "trap '' TERM; sleep 30"], timeout=0.2, grace=0.3)
        self.assertTrue(timed_out)
        self.assertEqual(rc, -9)

    def test_large_output_does_not_deadlock(self):
        rc, out, _, timed_out = processes.run_with_timeout(
            [sys.executable, "-c", "print('x' * 1_000_000)"], timeout=10)
        self.assertEqual((rc, timed_out, len(out)), (0, False, 1_000_001))

    def test_run_many_in_order(self):
        res = processes.run_many([["sh", "-c", f"echo {i}"] for i in range(6)], timeout=5, max_parallel=3)
        self.assertEqual([r[1].strip() for r in res], [str(i) for i in range(6)])


if __name__ == "__main__":
    unittest.main()
