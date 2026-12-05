"""A tiny checkout service that exposes Prometheus metrics by hand.

Error rate and extra latency are read from files in /control on every
request, so you can change them while it runs:

    echo 0.3 > control/error_rate     # 30% of requests return 500
    echo 200 > control/latency_ms     # add 200 ms to every request
"""
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BUCKETS = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0]
lock = threading.Lock()
requests = {"200": 0, "500": 0}
bucket_counts = [0] * len(BUCKETS)
duration_sum = 0.0
duration_count = 0


def read_control(name, default):
    try:
        with open(f"/control/{name}") as f:
            return float(f.read().strip())
    except (OSError, ValueError):
        return default


def record(code, seconds):
    global duration_sum, duration_count
    with lock:
        requests[code] += 1
        duration_sum += seconds
        duration_count += 1
        for i, le in enumerate(BUCKETS):
            if seconds <= le:
                bucket_counts[i] += 1


def render_metrics():
    lines = [
        "# HELP http_requests_total Checkout requests handled, by status code.",
        "# TYPE http_requests_total counter",
    ]
    with lock:
        for code, n in requests.items():
            lines.append(f'http_requests_total{{handler="checkout",code="{code}"}} {n}')
        lines += [
            "# HELP http_request_duration_seconds Checkout request latency.",
            "# TYPE http_request_duration_seconds histogram",
        ]
        for le, n in zip(BUCKETS, bucket_counts):
            lines.append(f'http_request_duration_seconds_bucket{{handler="checkout",le="{le}"}} {n}')
        lines.append(f'http_request_duration_seconds_bucket{{handler="checkout",le="+Inf"}} {duration_count}')
        lines.append(f'http_request_duration_seconds_sum{{handler="checkout"}} {duration_sum}')
        lines.append(f'http_request_duration_seconds_count{{handler="checkout"}} {duration_count}')
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            body = render_metrics().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path != "/checkout":
            self.send_response(404)
            self.end_headers()
            return
        start = time.monotonic()
        time.sleep(random.uniform(0.005, 0.03) + read_control("latency_ms", 0) / 1000)
        code = "500" if random.random() < read_control("error_rate", 0.005) else "200"
        record(code, time.monotonic() - start)
        self.send_response(int(code))
        self.end_headers()
        self.wfile.write(b"ok\n" if code == "200" else b"error\n")

    def log_message(self, *args):
        pass


print("checkout listening on :8080", flush=True)
ThreadingHTTPServer(("", 8080), Handler).serve_forever()
