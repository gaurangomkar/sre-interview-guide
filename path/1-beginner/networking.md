# Networking

Part of the [networking track](../../tracks/networking.md). **Prerequisites:** [networking from zero](networking-from-zero.md), unless you already know IP addresses, subnets, ports and the TCP handshake. **Time:** 10-15 hours with the labs.

Almost every systems-heavy SRE loop tests the request path. Apple has had a dedicated networking round on TCP, TLS, HTTP and DNS ([Blind, 2024](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp)). LinkedIn has asked TCP/IP, ARP and DNS resolution ([Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm)). Cloudflare still asks "what happens when you type google.com" ([Jointaro, Dec 2025](https://www.jointaro.com/interviews/companies/cloudflare/experiences/sre-engineer-san-francisco-california-december-10-2025-accepted-offer-positive-9bc458d3/)). And people moving into infra keep saying networking is the gap Kubernetes tutorials don't fill ([r/sre](https://www.reddit.com/r/sre/comments/1cp0fne/how_to_learn_about_networking_and_infrastructure/)).

> **Staff depth:** for what happens underneath and staff-level interview questions, see [networking internals](../4-staff/networking-internals.md).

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
- Certificate lifetimes are getting short. The maximum lifetime of a public cert was 398 days until March 2026; it now steps down in stages to 47 days by March 2029 ([CA/B Forum ballot SC-081](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/)); Let's Encrypt is going to 45 days ([announcement](https://letsencrypt.org/2025/12/02/from-90-to-45/)). Expect "how do you make sure certs never expire?" with automation (ACME, cert-manager) and expiry monitoring as the answer.
- HTTP/3 runs over QUIC on UDP 443, with TLS 1.3 built in. If a firewall blocks UDP 443, browsers fall back to HTTP/2 over TCP, so "works but slower from one office" can be a QUIC problem.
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

1. Walk a request from typing a URL in the browser to the process that answers it. Name every lookup and handshake. `easy`

   <details>
   <summary>Answer</summary>

   The browser checks its cache, then the OS resolver (`/etc/hosts`, then DNS through the stub resolver to a recursive resolver, which walks root, TLD and authoritative servers if it has nothing cached). With the IP: ARP for the gateway's MAC if needed, a TCP three-way handshake (SYN, SYN-ACK, ACK) to port 443, then the TLS handshake: ClientHello with SNI, the server's certificate, chain validation, key exchange. Then the HTTP request goes out, often over HTTP/2. On the server side: a CDN or load balancer terminates TLS, picks a backend, maybe a reverse proxy (nginx) in front of an app server, which might call a cache or database before answering. Interviewers will pick any step and go deeper, so know DNS and TLS well.

   </details>

2. Explain TIME_WAIT. Who gets it, why does it exist, and when is it a problem? `easy`

   <details>
   <summary>Answer</summary>

   The side that closes the connection first ends up in TIME_WAIT for 2 x MSL (60 seconds on Linux). It exists so delayed packets from the old connection can't be mistaken for a new one on the same four-tuple, and so the final ACK can be resent if it was lost. It becomes a problem when a client opens many short connections to the same destination and runs out of ephemeral ports. Fix with connection reuse (keep-alive, pooling) first. `net.ipv4.tcp_tw_reuse` helps outbound connections. Don't use the removed `tcp_tw_recycle`.

   </details>

3. Lots of CLOSE_WAIT sockets on a server. What does it tell you? `easy`

   <details>
   <summary>Answer</summary>

   CLOSE_WAIT means the remote side closed the connection and the local application hasn't called `close()` yet. The kernel can't fix that for you. Lots of CLOSE_WAIT is an application bug: a leaked socket or connection pool, often after an error path that skips cleanup. Find the process with `ss -tanp state close-wait`, and expect file descriptor exhaustion if it keeps growing.

   </details>

4. Connection refused vs connection timed out. What does each tell you? `easy`

   <details>
   <summary>Answer</summary>

   Refused: the host was reached and sent back a RST, because nothing is listening on that port (or a firewall actively rejects). The path is fine; the service isn't. Timed out: no answer at all. Packets are being dropped by a firewall or security group, the host is down, or routing is broken. Timeouts send you to network policy and routing; refusals send you to the process.

   </details>

5. How does traceroute work? `easy`

   <details>
   <summary>Answer</summary>

   It sends packets with TTL 1, 2, 3 and so on. Each router decrements TTL and, when it hits zero, drops the packet and sends back an ICMP Time Exceeded, which reveals its address. The default on Linux is UDP to high ports; `-I` uses ICMP echo and `-T` uses TCP SYN, which gets through more firewalls. `* * *` just means that hop didn't reply, not necessarily that traffic stops there. `mtr` runs it continuously and shows loss per hop.

   </details>

6. A hostname resolves with `dig` but the app can't resolve it. Why might that be? `easy`

   <details>
   <summary>Answer</summary>

   `dig` talks to a DNS server directly and ignores parts of the system resolver. The app goes through libc (or its own resolver). Check `/etc/nsswitch.conf` and `/etc/hosts`. Check the `search` and `ndots` settings in `/etc/resolv.conf`, which change which names get queried (common in Kubernetes). It could also be a stale cache in the app or JVM (Java caches DNS by its own rules), the container having a different `resolv.conf` than the host, or IPv6 AAAA lookups failing while A works.

   </details>

7. List four reasons a TLS handshake can fail. `easy`

   <details>
   <summary>Answer</summary>

   Any four of: an expired or not-yet-valid certificate (or clock skew on the client); a hostname that isn't in the SAN; a missing intermediate in the chain, or a CA the client doesn't trust; no shared protocol version or cipher (an old client against a TLS 1.2+ server); SNI not sent, so the server presents the default cert; mutual TLS where the client cert is missing or rejected; a middlebox intercepting TLS.

   </details>

8. Who usually returns a 502? A 504? `easy`

   <details>
   <summary>Answer</summary>

   A proxy or load balancer returns both. 502 Bad Gateway: it reached out to the upstream and got an invalid response, or the connection was refused or reset (the app crashed, wrong port, upstream closed a keep-alive connection the proxy reused). 504 Gateway Timeout: the upstream didn't answer within the proxy's timeout, so the app or something behind it is slow.

   </details>

## Checkpoint: you can now

- Tell from a symptom which layer to investigate.
- Explain TIME_WAIT and CLOSE_WAIT and what piles of each mean.
- Walk through DNS resolution, a TLS handshake and an HTTP request, and name the tool to inspect each.
- Explain what an L4 and an L7 load balancer do differently.

**Next:** [networking services and tools](../2-intermediate/networking-services-and-tools.md) for DHCP, NAT, VPNs, email authentication and the diagnostic toolkit.

## Links

- [alex/what-happens-when](https://github.com/alex/what-happens-when): the classic answer to the classic question.
- [High Performance Browser Networking](https://hpbn.co/) (free online): TCP, TLS, HTTP/2 in depth.
- [Cloudflare Learning Center: DNS](https://www.cloudflare.com/learning/dns/what-is-dns/) and [TLS handshake](https://www.cloudflare.com/learning/ssl/what-happens-in-a-tls-handshake/).
- [MDN: HTTP overview](https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview).
- [Beej's Guide to Network Programming](https://beej.us/guide/bgnet/): sockets from the programmer's side.
- [School of SRE](https://linkedin.github.io/school-of-sre/): Linux networking module.
