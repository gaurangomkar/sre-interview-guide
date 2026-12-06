"""Checkout frontend traffic: 60 user requests a second to the inventory backend.

Each user request has a 250 ms timeout per attempt. The retry policy comes
from /control/policy.json:
  attempts      how many tries per user request (default 4)
  backoff       sleep with jitter between tries (default false)
  retry_budget  only retry while retries in the last 10 s are under this share of requests (default none)
/stats on port 9000 shows the success rate and attempts per request over the last 10 s.
"""
import json
import random
import threading
import time
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RATE = 60
window = deque()  # (time, ok, attempts) for the last 10 s
lock = threading.Lock()


def policy():
    try:
        return json.loads(open("/control/policy.json").read() or "{}")
    except (OSError, ValueError):
        return {}


def user_request():
    p = policy()
    attempts = int(p.get("attempts", 4))
    ok, used = False, 0
    for i in range(attempts):
        if i > 0:
            budget = p.get("retry_budget")
            if budget is not None:
                with lock:
                    sent = sum(a for _, _, a in window) or 1
                    retries = sent - len(window)
                if retries > budget * sent:
                    break
            if p.get("backoff"):
                time.sleep(random.uniform(0, 0.1 * 2 ** i))
        used += 1
        try:
            req = urllib.request.Request("http://backend:8080/item",
                                         headers={"X-Deadline": str(time.time() + 0.25)})
            with urllib.request.urlopen(req, timeout=0.25) as r:
                ok = r.status == 200
                break
        except Exception:  # noqa: BLE001
            continue
    now = time.monotonic()
    with lock:
        window.append((now, ok, used))
        while window and window[0][0] < now - 10:
            window.popleft()


class Stats(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        with lock:
            n = len(window)
            good = sum(1 for _, ok, _ in window if ok)
            att = sum(a for _, _, a in window)
        body = json.dumps({"requests_10s": n,
                           "success_rate": round(good / n, 3) if n else 0,
                           "attempts_per_request": round(att / n, 2) if n else 0}) + "\n"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body.encode())


threading.Thread(target=ThreadingHTTPServer(("0.0.0.0", 9000), Stats).serve_forever, daemon=True).start()
while True:
    threading.Thread(target=user_request, daemon=True).start()
    time.sleep(1 / RATE)
