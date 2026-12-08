"""Profile API. Each request looks up the user in the cache service.

GET /profile?user=N  -> the profile, or 503 if the cache is busy
GET /healthz         -> ok
GET /stats           -> requests served, errors, lookups in flight
"""
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

IN_FLIGHT = []          # sockets with a lookup in progress, for /stats
LOCK = threading.Lock()
STATS = {"served": 0, "errors": 0}


class CacheBusy(Exception):
    pass


def lookup(user):
    s = socket.create_connection(("cache", 7000), timeout=2)
    with LOCK:
        IN_FLIGHT.append(s)
    s.sendall(f"GET user:{user}\n".encode())
    reply = s.recv(200).decode().strip()
    if reply.startswith("ERR"):
        raise CacheBusy(reply)
    with LOCK:
        IN_FLIGHT.remove(s)
    s.close()
    return reply[3:]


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
        if url.path == "/stats":
            with LOCK:
                return self.send(200, dict(STATS, in_flight=len(IN_FLIGHT)))
        if url.path == "/profile":
            user = parse_qs(url.query).get("user", ["0"])[0]
            try:
                value = lookup(user)
            except CacheBusy:
                with LOCK:
                    STATS["errors"] += 1
                return self.send(503, {"error": "cache busy, retry"})
            except OSError as e:
                print(f"lookup failed: {e}", flush=True)
                with LOCK:
                    STATS["errors"] += 1
                return self.send(502, {"error": str(e)})
            with LOCK:
                STATS["served"] += 1
            return self.send(200, {"user": user, "profile": value})
        self.send(404, {"error": "not found"})


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        import sys
        print(f"error handling request: {sys.exc_info()[1]}", flush=True)


if __name__ == "__main__":
    print("profile API listening on :8080", flush=True)
    Server(("0.0.0.0", 8080), Handler).serve_forever()
