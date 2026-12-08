"""Quote API. GET /quote?sku=X asks the price service and returns a quote.

GET /healthz -> ok (doesn't call anything)
"""
import json
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, body):
        data = (json.dumps(body) + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/healthz":
            return self.send(200, {"status": "ok"})
        if url.path == "/quote":
            sku = parse_qs(url.query).get("sku", ["x"])[0]
            start = time.monotonic()
            with urllib.request.urlopen(f"http://prices:8000/{sku}", timeout=2) as r:
                price = json.load(r)["price"]
            ms = round((time.monotonic() - start) * 1000)
            return self.send(200, {"sku": sku, "price": price, "upstream_ms": ms})
        self.send(404, {"error": "not found"})


class Server(ThreadingHTTPServer):
    daemon_threads = True


if __name__ == "__main__":
    print("quote API listening on :8080", flush=True)
    Server(("0.0.0.0", 8080), Handler).serve_forever()
