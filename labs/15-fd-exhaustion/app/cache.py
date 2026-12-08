"""A tiny line-based cache server. GET <key> -> "OK <value>" or "ERR busy".

About 30% of lookups answer "ERR busy", like a cache shedding load. The
server closes every connection after one reply.
"""
import random
import socketserver


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        line = self.rfile.readline().decode(errors="replace").strip()
        if not line.startswith("GET "):
            self.wfile.write(b"ERR bad request\n")
        elif random.random() < 0.3:
            self.wfile.write(b"ERR busy\n")
        else:
            self.wfile.write(f"OK value-for-{line[4:]}\n".encode())


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    Server(("0.0.0.0", 7000), Handler).serve_forever()
