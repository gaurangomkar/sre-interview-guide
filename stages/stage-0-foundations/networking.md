# Networking

Almost every systems-heavy SRE loop tests the request path. Apple has had a dedicated networking round on TCP, TLS, HTTP and DNS ([Blind, 2024](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp)). LinkedIn has asked TCP/IP, ARP and DNS resolution ([Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm)). Cloudflare still asks "what happens when you type google.com" ([Jointaro, Dec 2025](https://www.jointaro.com/interviews/companies/cloudflare/experiences/sre-engineer-san-francisco-california-december-10-2025-accepted-offer-positive-9bc458d3/)). And people moving into infra keep saying networking is the gap Kubernetes tutorials don't fill ([r/sre](https://www.reddit.com/r/sre/comments/1cp0fne/how_to_learn_about_networking_and_infrastructure/)).

## What to understand

### Layers, practically

You don't need the full OSI model. You need to know which layer a symptom points to:

| Symptom | Likely layer |
|---|---|
| `ping` to IP fails | routing, firewall, link (L3 and below) |
| IP works, hostname doesn't | DNS |
| TCP connect times out | firewall drop, wrong route, host down |
| TCP connect refused | host reachable, nothing listening on that port |
| connect works, TLS fails | certificates, SNI, protocol/cipher mismatch, clock skew |
| TLS works, HTTP 4xx/5xx | the application or the proxy in front of it |

### IP and routing

- Subnets and CIDR (`10.0.0.0/24` has 256 addresses). Private ranges. NAT.
- `ip addr`, `ip route`, `ip neigh` (ARP table). Default gateway.
- ARP maps IP to MAC on the local network.
- `traceroute` works by sending packets with increasing TTL and reading the ICMP "time exceeded" replies from each hop. `* * *` means a hop didn't reply, not necessarily that it's broken.

### TCP

- Three-way handshake: SYN, SYN-ACK, ACK.
- Retransmissions and timeouts. Packet loss shows up as latency before it shows up as errors.
- Closing: FIN/ACK in each direction. The side that closes first ends up in **TIME_WAIT** for 2×MSL (about 60 seconds on Linux). Lots of TIME_WAIT on a client making many short connections can exhaust ephemeral ports. The fix is usually connection reuse (keep-alive, pooling), not kernel tweaks.
- **CLOSE_WAIT** means the remote side closed and your application hasn't closed its socket. Piles of CLOSE_WAIT are an application bug (leaked connections).
- `ss -tan`, `ss -s`, `ss -tlnp` (what's listening, and which process).

### UDP

No connection, no retransmission. DNS mostly uses UDP (falls back to TCP for large answers). Know when you'd choose it.

### DNS

- Resolution: stub resolver (`/etc/resolv.conf`) → recursive resolver → root → TLD → authoritative.
- Record types: A, AAAA, CNAME, MX, TXT, NS, SRV, PTR.
- TTLs and caching. Negative caching (NXDOMAIN gets cached too).
- `/etc/hosts` and `/etc/nsswitch.conf` decide what's checked first.
- `dig +trace`, `dig @8.8.8.8 example.com`, `getent hosts example.com` (uses the same path as most applications, unlike `dig`).
- In Kubernetes, `ndots:5` in pod resolv.conf means short names get several search-domain lookups first. It surprises people.

### TLS

- Handshake: client hello (with SNI), server certificate, key exchange, finished. TLS 1.3 does it in one round trip.
- Certificate chain: leaf → intermediate → trusted root. A missing intermediate works in some clients and fails in others.
- Common failures: expired cert, wrong hostname (SAN), missing intermediate, client doesn't trust the CA, clock skew, SNI not sent, protocol/cipher mismatch.
- `openssl s_client -connect host:443 -servername host`, `curl -v`.

### HTTP

- Methods, status codes (know what 301/302/304/400/401/403/404/429/500/502/503/504 usually mean and **who** usually generated them: 502/503/504 tend to come from a proxy or load balancer, not your app).
- Headers that matter for debugging: `Host`, `Connection`, `Content-Length`, `Cache-Control`, `X-Forwarded-For`.
- HTTP/1.1 keep-alive, HTTP/2 multiplexing.
- `curl -v`, `curl -w` with timing variables to split DNS / connect / TLS / first byte.

### Load balancers

- L4 (TCP) vs L7 (HTTP). Health checks. Connection draining. Sticky sessions and why they cause uneven load.

## Labs

1. Run `tcpdump -i any port 53` while you `dig` a name. Then break `/etc/resolv.conf` and watch what changes.
2. `tcpdump` a `curl` to your own Nginx and find the handshake, the TLS hello and the FIN packets.
3. Let your TLS cert expire (or set the clock forward in a VM) and read the exact error from `curl` and `openssl s_client`.
4. Serve a cert without its intermediate. Test with `curl` and a browser. Explain the difference.
5. Write a tiny client that opens and closes 10,000 connections fast. Watch TIME_WAIT pile up with `ss -s`. Then add connection reuse.
6. Write a tiny server that never closes accepted sockets. Watch CLOSE_WAIT.
7. Use `curl -w '%{time_namelookup} %{time_connect} %{time_appconnect} %{time_starttransfer}\n'` to time each phase of a request.

## Self-check questions

1. Walk a request from typing a URL in the browser to the process that answers it. Name every lookup and handshake.
2. Explain TIME_WAIT. Who gets it, why does it exist, and when is it a problem?
3. Lots of CLOSE_WAIT sockets on a server. What does it tell you?
4. Connection refused vs connection timed out. What does each tell you?
5. How does traceroute work?
6. A hostname resolves with `dig` but the app can't resolve it. Why might that be?
7. List four reasons a TLS handshake can fail.
8. Who usually returns a 502? A 504?

## Links

- [alex/what-happens-when](https://github.com/alex/what-happens-when): the classic answer to the classic question.
- [High Performance Browser Networking](https://hpbn.co/) (free online): TCP, TLS, HTTP/2 in depth.
- [Cloudflare Learning Center: DNS](https://www.cloudflare.com/learning/dns/what-is-dns/) and [TLS handshake](https://www.cloudflare.com/learning/ssl/what-happens-in-a-tls-handshake/).
- [MDN: HTTP overview](https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview).
- [Beej's Guide to Network Programming](https://beej.us/guide/bgnet/): sockets from the programmer's side.
- [School of SRE](https://linkedin.github.io/school-of-sre/): Linux networking module.
