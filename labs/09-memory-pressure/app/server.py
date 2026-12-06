"""A lookup service that keeps an in-memory index and reads records from a data file.

- builds a 200 MB in-memory index at start (anonymous memory)
- serves each request by reading a random 64 KB record from a 150 MB file
  (page cache, charged to the same cgroup)
/stats reports latency for the last 200 requests.
"""
import os
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DATA = "/data/records.bin"
DATA_MB = 150
INDEX_MB = 200
RECORD = 64 * 1024

if not os.path.exists(DATA) or os.path.getsize(DATA) != DATA_MB << 20:
    with open(DATA, "wb") as f:
        for _ in range(DATA_MB):
            f.write(os.urandom(1 << 20))

index = bytearray(INDEX_MB << 20)
for i in range(0, len(index), 4096):
    index[i] = 1  # touch every page so it's really resident

fd = os.open(DATA, os.O_RDONLY)
latencies = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/stats":
            recent = sorted(latencies[-200:]) or [0]
            body = (f"requests={len(latencies)} p50_ms={recent[len(recent) // 2]:.1f} "
                    f"p99_ms={recent[int(len(recent) * 0.99) - 1]:.1f}\n")
        else:
            t0 = time.monotonic()
            for _ in range(8):
                off = random.randrange(0, (DATA_MB << 20) - RECORD, 4096)
                os.pread(fd, RECORD, off)
            latencies.append((time.monotonic() - t0) * 1000)
            del latencies[:-1000]
            body = "ok\n"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body.encode())


ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
