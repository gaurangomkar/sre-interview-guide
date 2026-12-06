"""Inventory backend: 4 workers, about 40 ms of work per request.

Capacity is roughly 4 / 0.04 = 100 requests a second. Requests wait in an
unbounded queue for a free worker. /control/slow_ms adds latency to every
request (the trigger). The client sends its deadline in an X-Deadline header;
/control/policy.json can turn on "drop_expired", which rejects requests whose
deadline has already passed instead of doing work nobody is waiting for.
"""
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

workers = threading.Semaphore(4)
stats = {"served": 0, "dropped": 0}


def control(name, default):
    try:
        return open(f"/control/{name}").read().strip()
    except OSError:
        return default


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, code, body):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/stats":
            return self.reply(200, json.dumps(stats) + "\n")
        deadline = float(self.headers.get("X-Deadline", "0") or 0)
        with workers:
            policy = json.loads(control("policy.json", "{}") or "{}")
            if policy.get("drop_expired") and deadline and time.time() > deadline:
                stats["dropped"] += 1
                return self.reply(503, "overloaded\n")
            time.sleep(0.04 + int(control("slow_ms", "0") or 0) / 1000)
            stats["served"] += 1
            return self.reply(200, "ok\n")


ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer.request_queue_size = 4096
ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
