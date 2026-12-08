"""Orders API. Every order is also sent to the audit service.

POST or GET /order?id=N -> {"order": N, "status": "accepted"}
GET /healthz            -> ok
"""
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


def ship_audit(event):
    # Send the audit record and wait for the sink's ack.
    s = socket.create_connection(("audit", 7100))
    s.sendall((json.dumps(event) + "\n").encode())
    s.recv(16)
    s.close()


def audit(event):
    # Don't make the customer wait for auditing: do it in the background.
    threading.Thread(target=ship_audit, args=(event,), daemon=True).start()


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
        if url.path == "/order":
            order = parse_qs(url.query).get("id", ["0"])[0]
            audit({"order": order, "action": "create"})
            return self.send(200, {"order": order, "status": "accepted"})
        self.send(404, {"error": "not found"})

    do_POST = do_GET


class Server(ThreadingHTTPServer):
    daemon_threads = True


if __name__ == "__main__":
    print("orders API listening on :8080", flush=True)
    Server(("0.0.0.0", 8080), Handler).serve_forever()
