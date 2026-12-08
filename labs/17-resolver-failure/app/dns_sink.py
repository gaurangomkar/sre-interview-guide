"""The old DNS server. Its process still reads queries but never answers,
so clients get no reply and no error: they just wait."""
import socket

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("0.0.0.0", 53))
print("old resolver: reading queries, answering none", flush=True)
while True:
    s.recvfrom(512)
