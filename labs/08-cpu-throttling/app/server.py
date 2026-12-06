"""A small API whose handler burns about 40 ms of CPU per request.

Four worker processes serve requests in parallel, like a gunicorn app with
four workers. /stats reports latency percentiles for the last 200 requests.
"""
import multiprocessing as mp
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WORKERS = 4
WORK_MS = 40


def burn(_):
    t0 = time.process_time()
    x = 0
    while (time.process_time() - t0) * 1000 < WORK_MS:
        x += 1
    return x


pool = None
latencies = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/stats":
            recent = sorted(latencies[-200:])
            if recent:
                p50 = recent[len(recent) // 2]
                p99 = recent[min(len(recent) - 1, int(len(recent) * 0.99))]
            else:
                p50 = p99 = 0
            body = f"requests={len(latencies)} p50_ms={p50:.0f} p99_ms={p99:.0f}\n"
        else:
            t0 = time.monotonic()
            pool.apply(burn, (0,))
            latencies.append((time.monotonic() - t0) * 1000)
            del latencies[:-1000]
            body = "ok\n"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body.encode())


if __name__ == "__main__":
    pool = mp.Pool(WORKERS)
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
