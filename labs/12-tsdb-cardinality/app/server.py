"""Cart API that records request latency per path in a Prometheus histogram.

The bug: the path label is the raw URL, and URLs contain user IDs, so every
new user creates a new set of series. Traffic is simulated in-process at
about 50 requests a second from a growing population of users.

If /control/normalize contains 1, paths are reported as route templates
(/users/{id}/cart), which is the fix.
"""
import random
import threading
import time
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BUCKETS = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0]
lock = threading.Lock()
hist = defaultdict(lambda: [0] * (len(BUCKETS) + 1))  # (method, path) -> bucket counts, then +Inf
sums = defaultdict(float)


def normalize():
    try:
        return open("/control/normalize").read().strip() == "1"
    except OSError:
        return False


def traffic():
    users = 100
    while True:
        users = min(users + 1, 3000)  # new sign-ups (capped so the lab can't eat your laptop)
        uid = random.randint(1, users)
        route = random.choice(["cart", "orders", "profile"])
        path = f"/users/{{id}}/{route}" if normalize() else f"/users/{uid}/{route}"
        latency = random.expovariate(1 / 0.05)
        with lock:
            counts = hist[("GET", path)]
            for i, b in enumerate(BUCKETS):
                if latency <= b:
                    counts[i] += 1
            counts[-1] += 1
            sums[("GET", path)] += latency
        time.sleep(0.02)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        lines = ["# TYPE http_request_duration_seconds histogram"]
        with lock:
            for (method, path), counts in hist.items():
                lbl = f'method="{method}",path="{path}"'
                for b, c in zip(BUCKETS + ["+Inf"], counts):
                    lines.append(f'http_request_duration_seconds_bucket{{{lbl},le="{b}"}} {c}')
                lines.append(f"http_request_duration_seconds_sum{{{lbl}}} {sums[(method, path)]}")
                lines.append(f"http_request_duration_seconds_count{{{lbl}}} {counts[-1]}")
        body = ("\n".join(lines) + "\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.end_headers()
        self.wfile.write(body)


threading.Thread(target=traffic, daemon=True).start()
ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
