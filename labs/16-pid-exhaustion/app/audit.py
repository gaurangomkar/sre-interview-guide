"""The audit sink, having a bad day: it listens but never accepts.

The kernel still completes TCP handshakes into the listen backlog, so
clients connect fine and then wait for a reply that never comes.
"""
import socket
import time

s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", 7100))
s.listen(4096)
print("audit sink listening on :7100 (and ignoring everyone)", flush=True)
while True:
    time.sleep(3600)
