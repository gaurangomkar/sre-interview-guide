# Networking internals for staff SREs

The [beginner networking page](../1-beginner/networking.md) covers the request path well enough to say which layer is failing. This page goes underneath: how TCP behaves under loss and load, where the Linux kernel queues and drops packets, why conntrack and MTU cause outages that look like "random timeouts", and how to prove it with `ss`, `nstat` and `tcpdump`.

## How it works underneath

### The TCP state machine

The states are defined in [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html): LISTEN, SYN-SENT, SYN-RECEIVED, ESTABLISHED, FIN-WAIT-1, FIN-WAIT-2, CLOSE-WAIT, CLOSING, LAST-ACK, TIME-WAIT, CLOSED.

The ones that cause trouble in production:

- **TIME-WAIT** is held by whichever side closes first. The RFC says 2×MSL; Linux hard-codes 60 seconds (`TCP_TIMEWAIT_LEN` in [include/net/tcp.h](https://github.com/torvalds/linux/blob/master/include/net/tcp.h)), and you can't tune it with a sysctl. It protects new connections on the same 4-tuple from old duplicate segments. A client opening thousands of short connections a second to one destination IP and port can run out of ephemeral ports (`net.ipv4.ip_local_port_range`, about 28,000 by default) because each one sits in TIME-WAIT for a minute. `tcp_tw_reuse` (default 2, loopback only) lets outgoing connections reuse TIME-WAIT ports when timestamps make it safe ([ip-sysctl docs](https://docs.kernel.org/networking/ip-sysctl.html)). `tcp_tw_recycle` broke clients behind NAT and was removed in Linux 4.12 ([commit](https://github.com/torvalds/linux/commit/4396e46187ca5070219b81773c4e65088dac50cc)). The real fix is connection reuse: keep-alive, pooling, HTTP/2.
- **CLOSE-WAIT** means the peer closed and *your* application hasn't called `close()`. Thousands of them is an application bug: a leaked connection, usually on an error path. The kernel won't clean them up for you.
- **FIN-WAIT-2** with an orphaned socket times out after `tcp_fin_timeout` (60 s by default).
- **SYN-RECEIVED** piling up means half-open connections: a SYN flood, or the server not keeping up with handshakes.

Vincent Bernat's [post on TIME-WAIT in Linux](https://vincent.bernat.ch/en/blog/2014-tcp-time-wait-state-linux) is the best explanation of the trade-offs.

### Listen queues: SYN backlog and accept queue

A listening socket has two queues:

1. **SYN queue:** half-open connections waiting for the client's final ACK. Bounded by `net.ipv4.tcp_max_syn_backlog`. When it's full, the kernel sends SYN cookies (`tcp_syncookies`, default 1), so legitimate clients still get through, but some TCP options are lost.
2. **Accept queue:** completed connections waiting for the application to call `accept()`. Its size is the `backlog` passed to `listen()`, capped by `net.core.somaxconn`. That cap defaults to 4096 since Linux 5.4 and was 128 before ([listen(2)](https://man7.org/linux/man-pages/man2/listen.2.html)).

When the accept queue is full, the kernel drops the client's final ACK (unless `tcp_abort_on_overflow` is set). The client thinks it's connected, sends its request, and gets nothing until retransmits succeed. Seen from outside, that's an occasional 1-3 second delay, or a timeout.

- `ss -lnt`: for listening sockets, `Recv-Q` is the current accept-queue length and `Send-Q` is its maximum.
- `nstat -az TcpExtListenOverflows TcpExtListenDrops`: counters that go up when the queue overflows.
- The cause is almost always an application that accepts too slowly (event loop blocked, too few worker threads), not a kernel limit. Raising the backlog only buys time.

Cloudflare's [SYN packet handling in the wild](https://blog.cloudflare.com/syn-packet-handling-in-the-wild/) walks through both queues with real counters.

### Retransmits and timeouts

- The retransmission timeout (RTO) is computed from smoothed RTT and its variance ([RFC 6298](https://www.rfc-editor.org/rfc/rfc6298)). Linux's minimum RTO is 200 ms (`TCP_RTO_MIN`), and the initial RTO before any RTT sample is 1 second. Every timeout doubles the RTO.
- That's why a lost SYN costs at least a second: the client waits the initial 1 s RTO before retrying. With the default `tcp_syn_retries` of 6, a connection to a black-holed address takes over a minute to fail. Set application connect timeouts; don't rely on the kernel.
- Fast retransmit on three duplicate ACKs, SACK, and RACK-TLP ([RFC 8985](https://www.rfc-editor.org/rfc/rfc8985)) recover most losses without waiting for a full RTO. Tail losses (the last packets of a response) are the hardest case, which is why small RPCs see loss as latency spikes of hundreds of milliseconds.
- `ss -ti` shows per-connection `rto`, `rtt`, `retrans`, `cwnd` and `lost`. `nstat` `TcpRetransSegs` against `TcpOutSegs` gives the host-wide retransmit rate. `tcpretrans` from bcc shows which connections retransmit, live.

### Congestion control: CUBIC and BBR

- The congestion window (`cwnd`) limits how much unacknowledged data a sender has in flight. Linux starts with an initial window of 10 segments ([RFC 6928](https://www.rfc-editor.org/rfc/rfc6928)).
- **CUBIC** ([RFC 9438](https://www.rfc-editor.org/rfc/rfc9438)) is the Linux default. It's loss-based: it grows `cwnd` along a cubic curve and cuts it on packet loss. On long, slightly lossy paths, random loss keeps cutting the window and throughput stays low. On paths with deep buffers, it fills the buffers before it sees loss, which adds queueing delay (bufferbloat).
- **BBR** ([IETF draft](https://datatracker.ietf.org/doc/html/draft-ietf-ccwg-bbr)) is model-based. It estimates the bottleneck bandwidth and minimum RTT and paces sending to match, so it holds throughput under random loss and keeps queues short. Trade-offs: it can be unfair to CUBIC flows sharing a bottleneck, and BBR versions behave differently. Test before switching a fleet.
- Throughput on one connection is limited by the window: roughly `window / RTT`. To fill a 10 Gbps link with a 100 ms RTT you need about 125 MB in flight (the bandwidth-delay product). Socket buffer limits (`net.ipv4.tcp_rmem`, `tcp_wmem`) and window scaling have to allow that.
- `sysctl net.ipv4.tcp_congestion_control` shows the default; `ss -ti` shows the algorithm per connection.

### Connection tracking (conntrack)

Netfilter's conntrack records every flow so that NAT and stateful firewall rules work. Kubernetes Services in iptables, nftables or IPVS mode depend on it.

- The table is limited by `net.netfilter.nf_conntrack_max`. By default that equals the hash-table size, which is total memory divided by 16384, bounded between 1024 and 262144 buckets ([conntrack sysctl docs](https://docs.kernel.org/networking/nf_conntrack-sysctl.html)). kube-proxy raises it to 32768 per CPU core, with a minimum of 131072 ([kube-proxy defaults](https://github.com/kubernetes/kubernetes/blob/master/pkg/proxy/apis/config/v1alpha1/defaults.go)).
- When the table is full, new flows are dropped and `dmesg` says `nf_conntrack: table full, dropping packet`. Existing connections keep working; new ones fail at random. That looks like flaky timeouts.
- Entries time out by state. The kernel keeps ESTABLISHED TCP entries for 5 days by default (kube-proxy sets 1 day), and UDP entries for 30 seconds. A service that opens a short UDP flow per request, such as DNS, can fill the table with entries that are waiting to expire.
- Check `cat /proc/sys/net/netfilter/nf_conntrack_count` against `nf_conntrack_max`, and `conntrack -S` for `drop`, `insert_failed` and `early_drop`.
- A known conntrack race made parallel A and AAAA DNS lookups over the same UDP socket lose one reply, which gave Kubernetes pods intermittent 5-second DNS delays. The resolver waited its 5-second timeout and retried ([kubernetes#56903](https://github.com/kubernetes/kubernetes/issues/56903)). Kernel fixes landed from 4.19. The workarounds were `single-request-reopen` in `resolv.conf` and [NodeLocal DNSCache](https://kubernetes.io/docs/tasks/administer-cluster/nodelocaldns/), which also skips conntrack for DNS.

### MTU and Path MTU discovery

- Classic PMTUD ([RFC 1191](https://www.rfc-editor.org/rfc/rfc1191)) sends packets with Don't Fragment set and relies on routers returning ICMP "fragmentation needed" (type 3, code 4) when a packet is too big.
- If a firewall drops that ICMP, you get a **PMTUD black hole**. The TCP handshake and small requests work, because those packets are small; large responses hang until timeout. Classic symptoms: `curl` gets headers but the body stalls, SSH logs in and then freezes on `ls` of a big directory, TLS hangs after ClientHello because the server's certificate chain is large.
- Overlays make it worse: VXLAN adds 50 bytes, so a 1500-byte underlay leaves 1450 for pods. If a pod's interface MTU is set to 1500 anyway, large packets need fragmentation or get dropped.
- Test with `ping -M do -s 1472 <host>` (1472 bytes of payload + 28 bytes of headers = 1500) and step down until it works; `tracepath` finds the path MTU hop by hop.
- Fixes: allow ICMP type 3 code 4 through firewalls, clamp TCP MSS on the gateway (`iptables ... -j TCPMSS --clamp-mss-to-pmtu`), set overlay MTU correctly, or enable packetization-layer PMTUD with `net.ipv4.tcp_mtu_probing=1`, which only kicks in when a black hole is detected ([RFC 4821](https://www.rfc-editor.org/rfc/rfc4821)). Cloudflare's [Path MTU discovery in practice](https://blog.cloudflare.com/path-mtu-discovery-in-practice/) is a good real-world account.

### The DNS resolution path

1. The application calls `getaddrinfo()` (or has its own resolver: Go's pure-Go resolver, Java's cache, Node's `dns.lookup` going through libuv's threadpool).
2. glibc reads `/etc/nsswitch.conf`: usually `files` (`/etc/hosts`) and then `dns`.
3. For `dns`, it reads `/etc/resolv.conf`: nameservers, search domains, options. The default `timeout` is 5 seconds and `attempts` is 2 ([resolv.conf(5)](https://man7.org/linux/man-pages/man5/resolv.conf.5.html)).
4. If the name has fewer dots than `ndots` (default 1), the search domains are tried first.
5. In Kubernetes, pods get `ndots:5` and three or more search domains (`<ns>.svc.cluster.local svc.cluster.local cluster.local`, plus any from the node) ([DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)). A lookup of `api.example.com` (two dots) is tried as `api.example.com.<ns>.svc.cluster.local` and so on first, each one an NXDOMAIN, for both A and AAAA. That's six to eight extra queries per external lookup before the real one.
6. The recursive resolver (CoreDNS in a cluster, forwarding upstream) walks root → TLD → authoritative if it doesn't have the answer cached. TTLs and negative-caching TTLs decide how long answers live.

Fixes for the `ndots` cost: use fully qualified names with a trailing dot (`api.example.com.`), set `dnsConfig.options` `ndots: 2` on pods that mostly call external names, and run NodeLocal DNSCache.

### TLS handshake cost

- TCP's handshake costs one round trip. TLS 1.2 adds two more; TLS 1.3 adds one ([RFC 8446](https://www.rfc-editor.org/rfc/rfc8446)). TLS 1.3 also has 0-RTT resumption, which sends data with the first flight but can be replayed, so it's only safe for idempotent requests.
- On a 150 ms RTT path, a fresh HTTPS connection over TLS 1.2 is 450 ms before the first request byte. Connection reuse (keep-alive, HTTP/2, pooling), session resumption and terminating TLS close to users (a CDN or regional edge) remove most of that.
- Server CPU goes mostly on the asymmetric crypto in full handshakes. ECDSA certificates are much cheaper to sign with than RSA. A reconnect storm after a load balancer restart is a CPU spike on every TLS terminator at once.
- QUIC (HTTP/3, [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000)) combines the transport and TLS 1.3 handshakes into one round trip over UDP and avoids head-of-line blocking between streams.

### Load balancing: L4 and L7

- **L4** balancers forward packets or connections by 5-tuple without reading the payload. They're cheap and fast and can use direct server return (the response skips the balancer). Large L4 tiers use ECMP plus consistent hashing so a balancer can fail without resetting most flows; Google's [Maglev paper](https://research.google/pubs/maglev-a-fast-and-reliable-software-network-load-balancer/) describes this design.
- **L7** balancers terminate the connection, read HTTP or gRPC, and can route by path or header, retry, add timeouts and spread individual requests. They cost more CPU, add a hop, and are where TLS usually terminates.
- Long-lived connections break L4 balancing: gRPC and HTTP/2 multiplex every request over one connection, so an L4 balancer pins all of a client's traffic to one backend. New backends get no traffic until clients reconnect. Use L7 (a proxy or service mesh), client-side balancing, or a maximum connection age on the server.
- Health checks and connection draining decide what happens during deploys: a backend should fail its readiness check, stop getting new connections, and finish in-flight requests before it exits.

### Ephemeral ports, NAT and idle timeouts

- A TCP connection is a 4-tuple: source IP, source port, destination IP, destination port. A client picks the source port from `net.ipv4.ip_local_port_range`, which defaults to 32768-60999, so 28,232 ports ([ip-sysctl](https://docs.kernel.org/networking/ip-sysctl.html)). That's the limit for concurrent connections (including TIME_WAIT) from one source IP **to one destination IP and port**, not in total.
- So exhaustion shows up when many connections go to one place: a proxy talking to one backend VIP, a service hitting one database endpoint, everything leaving through one NAT IP. The error is `EADDRNOTAVAIL` on `connect()` or "Cannot assign requested address".
- `tcp_tw_reuse` lets a new outgoing connection reuse a TIME_WAIT port when it's safe from the protocol's point of view. Current kernels default it to 2 (loopback only); the docs say not to change it without expert advice.
- **NAT multiplies this.** Everything behind a NAT shares the NAT's IPs. AWS documents 55,000 simultaneous connections per NAT gateway IPv4 address to each unique destination (IP, port and protocol), raised by adding up to 8 IPs ([NAT gateway basics](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-basics.html)). Google Cloud NAT gives each VM a fixed slice of ports, 64 by default with static allocation ([Cloud NAT ports](https://cloud.google.com/nat/docs/ports-and-addresses)), so one busy VM runs out while the NAT has plenty spare. Kubernetes nodes doing SNAT for pods have the same problem on the node IP.
- **Middleboxes forget idle connections.** An AWS NAT gateway times out a connection idle for 350 seconds and answers later packets with a RST, not a FIN ([NAT gateway troubleshooting](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-troubleshooting.html)). AWS NLBs default to a 350-second TCP idle timeout, configurable from 60 to 6000 ([NLB docs](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/network-load-balancers.html)). Linux's own keepalive starts after 2 hours (`tcp_keepalive_time` 7200 s), far too late. A connection pool that keeps idle connections for 10 minutes will hand out dead ones: the first query after a quiet period hangs or gets a reset.
- Fix it at the client: enable keepalive with an interval below the shortest middlebox timeout (for example `TCP_KEEPIDLE` 60 s), and set the pool's max idle time below it too. Then you never depend on which device in the path has the shortest timer.

### SO_REUSEPORT, anycast and BGP

- `SO_REUSEPORT` (Linux 3.9+) lets several sockets bind the same address and port; the kernel spreads incoming connections across them ([socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html)). It avoids one shared accept queue and the thundering herd of many workers waking for one connection, and it lets a new process bind alongside the old one for a zero-downtime restart. All the sockets must belong to the same effective UID. The catch: each socket has its own accept queue, so a stuck worker's queue fills while others are idle, and connections already queued on a socket that closes are reset.
- **Anycast** announces the same IP prefix from many locations over BGP; the internet routes each user to the "nearest" one by BGP's idea of distance ([RFC 4786](https://www.rfc-editor.org/rfc/rfc4786.html)). It's how public DNS resolvers and CDNs serve one IP worldwide, and how a site drops out of service: withdraw the route. It suits short UDP exchanges well; long TCP connections can break if routing changes mid-connection.
- Health-driven route withdrawal has a sharp edge. In Facebook's October 2021 outage, a backbone change disconnected the data centres; the DNS servers, seeing no healthy backbone, withdrew their own BGP announcements as designed, so the whole internet lost the route to Facebook's DNS even though the servers were running ([Facebook: more details about the outage](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/)). The lesson for design reviews: an automatic "take myself out" rule needs a floor, so it can't take *every* location out at once.

### The kernel packet path

Receive, roughly in order:

```text
NIC → ring buffer → (XDP hook in the driver) → softirq / NAPI poll → skb
    → tc ingress → netfilter PREROUTING (raw → conntrack → mangle → nat)
    → routing decision → INPUT (local) or FORWARD (routed)
    → socket receive buffer → application
```

Send: application → socket → OUTPUT → routing → POSTROUTING (SNAT/masquerade) → tc egress → qdisc → driver → NIC.

- **XDP** runs an eBPF program in the driver before the kernel allocates an `skb`, so it can drop or redirect packets very cheaply. It's used for DDoS mitigation and fast load balancers. **tc** eBPF programs run a bit later with more context; Cilium uses them to replace kube-proxy ([Cilium BPF guide](https://docs.cilium.io/en/stable/reference-guides/bpf/)).
- Netfilter hooks are where iptables and nftables rules run ([nftables wiki: hooks](https://wiki.nftables.org/wiki-nftables/index.php/Netfilter_hooks)). Thousands of iptables rules are evaluated in order for each new connection, which is why kube-proxy's iptables mode slows down with many Services.
- Packets are spread across CPUs by the NIC's RSS (multiple hardware queues) or by RPS and RFS in software ([kernel docs: scaling](https://docs.kernel.org/networking/scaling.html)). If every interrupt lands on one CPU, that CPU's softirq time hits 100% and drops packets while the others sit idle.
- Drop points to check: NIC ring overflow (`ethtool -S <if>`, look for `rx_missed`, `rx_no_buffer` or `rx_dropped`, and `ethtool -g` for ring size), backlog drops (second column of `/proc/net/softnet_stat`), socket buffer drops (`nstat` `UdpRcvbufErrors`, `TcpExtTCPRcvQDrop`), netfilter drops (conntrack, firewall rules). `dropwatch` or the `skb:kfree_skb` tracepoint shows exactly where in the kernel packets die.

## Debug workflows

```bash
# socket overview and states
ss -s
ss -tan state time-wait | wc -l
ss -tan state close-wait '( sport = :8080 )'
# per-connection TCP internals: rtt, rto, cwnd, retrans, pacing rate, bytes in flight
ss -tinp dst 10.0.3.15
# listen queues: Recv-Q = current accept queue, Send-Q = max
ss -lnt
# kernel counters (deltas since last run with nstat, absolute with -az)
nstat -az TcpExtListenOverflows TcpExtListenDrops TcpRetransSegs TcpExtTCPSynRetrans
netstat -s | grep -iE 'overflow|prun|collapse|retrans'
# conntrack
cat /proc/sys/net/netfilter/nf_conntrack_{count,max}
conntrack -S
# MTU
ping -M do -s 1472 10.0.3.15
tracepath 10.0.3.15
# which route and source address will be used
ip route get 10.0.3.15
# NIC and softirq drops
ethtool -S eth0 | grep -iE 'drop|miss|err'
cat /proc/net/softnet_stat
```

tcpdump filters worth knowing by heart ([pcap-filter(7)](https://www.tcpdump.org/manpages/pcap-filter.7.html)):

```bash
tcpdump -i any -nn 'tcp[tcpflags] & (tcp-syn|tcp-rst) != 0'       # handshakes and resets only
tcpdump -i any -nn 'icmp[icmptype] == icmp-unreach'              # unreachable, incl. frag-needed
tcpdump -i eth0 -nn -s 128 -w /tmp/cap.pcap 'host 10.0.3.15 and port 443'   # capture headers, read in Wireshark
tcpdump -i any -nn port 53                                       # DNS: look for repeated queries and NXDOMAIN
```

In Wireshark, "TCP analysis flags" (retransmissions, duplicate ACKs, zero windows) and the round-trip graph answer most questions fast. A zero window from the receiver means the *application* isn't reading fast enough, not that the network is slow.

## Failure scenarios

**Random connection timeouts on one node, not others.** `dmesg` shows `nf_conntrack: table full`. A pod on that node opens a new UDP flow per metric sent to a statsd endpoint. Fix now: raise `nf_conntrack_max`. Fix properly: reuse the socket, lower the UDP timeout, add an alert on conntrack usage above 80%.

**One-second delays on about 1% of requests.** `nstat` shows `ListenOverflows` going up on the backend. The application's accept loop is blocked behind slow work, so the accept queue fills and clients' final ACKs are dropped. Clients retransmit after a 1 s RTO. Fix: move work off the accept thread, add workers, then consider a larger backlog.

**Large downloads hang from one office; small pages work.** A new firewall drops all ICMP. PMTUD breaks on a path with a 1400-byte MTU tunnel. `ping -M do -s 1472` fails and `-s 1372` works. Fix: allow ICMP frag-needed and clamp MSS on the tunnel.

**Ephemeral port exhaustion.** A service calls a dependency with a new connection per request. `ss -tan state time-wait dst <dep>` shows 28,000 sockets and `connect()` fails with `EADDRNOTAVAIL`. Fix: connection pooling. `tcp_tw_reuse=1` and a wider port range buy time but don't fix it.

**Database errors after every quiet weekend.** The first queries on Monday morning hang for minutes and then fail with "connection reset". The app's pool keeps idle connections forever; the path crosses a NAT gateway that drops idle flows after 350 seconds. `tcpdump` shows the client's query, then a RST from the NAT's address. Fix: TCP keepalive at 60 s and a pool max-idle time of a few minutes, plus pool validation on borrow.

**New pods get no traffic after a scale-up.** gRPC clients behind an L4 balancer keep their existing connections. Fix: L7 balancing or client-side load balancing, and `MaxConnectionAge` on the servers so clients reconnect periodically.

**Throughput between regions stuck at 200 Mbps on a 10 Gbps link.** RTT is 80 ms and `ss -ti` shows the window capped. The socket buffer maximum (`tcp_rmem` / `tcp_wmem`) is too small for the bandwidth-delay product, or there's 0.1% random loss and CUBIC keeps backing off. Fix: raise buffer maximums, run parallel streams, or test BBR for that traffic.

## Interview questions

1. A service shows 40,000 sockets in TIME_WAIT. Is that a problem? What would you do? `hard`

   <details>
   <summary>Answer</summary>

   Not necessarily. TIME_WAIT sockets are cheap in memory, and on a server they usually mean clients are closing properly. It's a problem when it causes ephemeral port exhaustion on a client talking to a small set of destinations: each (src IP, src port, dst IP, dst port) tuple is blocked for 60 seconds on Linux. Check who closes first and to which destination (`ss -tan state time-wait`). The fix is connection reuse (keep-alive, pooling, HTTP/2). Workarounds: `tcp_tw_reuse=1` for outgoing connections, a wider `ip_local_port_range`, more source IPs. Never suggest `tcp_tw_recycle`; it broke NAT and was removed in Linux 4.12.

   </details>

2. What's the difference between the SYN queue and the accept queue, and what happens when each fills? `hard`

   <details>
   <summary>Answer</summary>

   The SYN queue holds half-open connections (SYN received, SYN-ACK sent, waiting for the ACK), bounded by `tcp_max_syn_backlog`. When it's full, SYN cookies let the server answer without storing state. The accept queue holds fully established connections the application hasn't `accept()`ed yet; its size is the `listen()` backlog capped by `somaxconn`. When it's full, Linux drops the incoming ACK, so the client thinks it's connected while the server doesn't. The client's data gets retransmitted until there's room, which shows up as one-second-plus stalls. Check `ss -lnt` and `nstat` `ListenOverflows`. The usual root cause is a slow accept loop.

   </details>

3. Explain how CUBIC and BBR differ and when you'd switch a fleet to BBR. `hard`

   <details>
   <summary>Answer</summary>

   CUBIC is loss-based: it grows the congestion window along a cubic function and cuts it on loss. BBR builds a model of the path's bottleneck bandwidth and minimum RTT and paces to match, so random loss doesn't collapse throughput and it doesn't fill buffers. BBR helps most for long-RTT, lossy paths: serving users over mobile or intercontinental links, or bulk transfer between regions. Risks: fairness with CUBIC flows on shared bottlenecks, different behaviour across BBR versions, and interactions with middleboxes. I'd A/B test it on a slice of edge servers, measuring throughput, retransmits and client-side latency, before rolling it out further.

   </details>

4. Users report that a page loads its header but the large table at the bottom never arrives. Small API calls work. What do you suspect? `hard`

   <details>
   <summary>Answer</summary>

   A PMTUD black hole. Small packets fit the path MTU; full-size packets are too big for some hop (often a VPN or tunnel), the router sends ICMP "fragmentation needed", and a firewall drops it, so the sender never learns to send smaller packets. Confirm with `ping -M do -s 1472` stepping down, `tracepath`, or a capture showing retransmissions of full-size segments with no ACK. Fixes: allow ICMP type 3 code 4, clamp MSS at the tunnel, or enable `tcp_mtu_probing=1`. In overlay networks, check that pod MTU accounts for encapsulation overhead.

   </details>

5. Why do Kubernetes pods sometimes see slow DNS for external names, and what would you change? `hard`

   <details>
   <summary>Answer</summary>

   Pods get `ndots:5` and several search domains, so a name with fewer than five dots is tried with each search suffix first. `api.stripe.com` becomes several NXDOMAIN lookups for A and AAAA before the real query, which multiplies load on CoreDNS and adds latency. On older kernels, a conntrack race on parallel A/AAAA lookups over UDP also caused 5-second delays (kubernetes#56903). Changes: trailing-dot FQDNs in config, lower `ndots` via `dnsConfig` for pods that call mostly external names, NodeLocal DNSCache (local cache, no conntrack for DNS, TCP upstream), enough CoreDNS replicas, and monitoring CoreDNS latency and SERVFAILs.

   </details>

6. A node starts dropping new connections at random while existing connections are fine. Walk through it. `hard`

   <details>
   <summary>Answer</summary>

   "New connections fail, existing ones work" suggests something that only touches new flows: the conntrack table (`dmesg` `table full`, `nf_conntrack_count` at max, `conntrack -S` drops), the listen queue (`ListenOverflows`), ephemeral ports (`EADDRNOTAVAIL` on the client side), or SNAT port exhaustion on a NAT gateway. I'd check them in that order on the node, then look at what changed: a new workload with a high flow rate, especially short UDP flows. Mitigate by raising the limit; fix by reducing the flow rate (connection reuse) and adding alerts on each of these counters.

   </details>

7. What does a TCP zero window tell you? `hard`

   <details>
   <summary>Answer</summary>

   The receiver's socket buffer is full because the receiving application isn't reading fast enough. The sender has to stop and probe until the window opens. It's an application or host problem on the receiving side (GC pause, blocked thread, CPU saturation), not a network problem. In a capture you'll see `TCP ZeroWindow` from the receiver and window probes from the sender. Fix the slow consumer; bigger buffers only delay it.

   </details>

8. How would you calculate whether one TCP connection can transfer 1 TB between regions in under an hour? `hard`

   <details>
   <summary>Answer</summary>

   1 TB in 3,600 s is about 278 MB/s, or about 2.2 Gbps. With an 80 ms RTT, the bandwidth-delay product is 2.2 Gbps × 0.08 s ≈ 178 Mbit ≈ 22 MB that has to be in flight. So the socket buffers and window must allow at least 22 MB (default maximums are often smaller), and the path must not have enough random loss to keep CUBIC's window down. In practice I'd use several parallel streams, check `tcp_rmem`/`tcp_wmem` maximums, consider BBR, and measure with `iperf3` before trusting the plan.

   </details>

9. Describe what happens to a packet from the NIC to a socket, and name three places it can be dropped. `hard`

   <details>
   <summary>Answer</summary>

   The NIC DMAs it into a receive ring and raises an interrupt; NAPI polls the ring in softirq context; XDP can act on it before an `skb` is built; then tc ingress, netfilter PREROUTING (including conntrack and DNAT), the routing decision, INPUT, and finally the socket's receive queue, where the application reads it. Drops: the NIC ring overflowing (`ethtool -S`), the per-CPU backlog overflowing (`/proc/net/softnet_stat`), netfilter rules or a full conntrack table, a full socket receive buffer (`UdpRcvbufErrors`, `TCPRcvQDrop`), or a failed reverse-path check (`rp_filter`). The `skb:kfree_skb` tracepoint gives the exact drop reason on recent kernels.

   </details>

10. When would you choose an L4 load balancer over L7, and what goes wrong with gRPC behind L4? `hard`

    <details>
    <summary>Answer</summary>

    L4 for raw throughput, non-HTTP protocols, preserving client IPs, or as the first tier in front of L7 proxies (ECMP + consistent hashing, as in Maglev). L7 when you need per-request routing, retries, timeouts, header-based routing, or TLS termination with HTTP features. gRPC multiplexes all calls over one long-lived HTTP/2 connection, so an L4 balancer balances connections, not requests: each client sticks to one backend, and new backends get nothing until reconnects. Fix with L7 or mesh proxies, client-side balancing (gRPC's own load-balancing policies with DNS or xDS), or forcing periodic reconnection with a max connection age.

    </details>

11. Why does TLS add latency, and what would you do to cut it for a global user base? `hard`

    <details>
    <summary>Answer</summary>

    A fresh connection pays TCP's one round trip plus TLS: two more for TLS 1.2, one for TLS 1.3. With a 200 ms RTT, that's 400-600 ms before the first byte of the request. Cuts: TLS 1.3 everywhere, terminate TLS close to users (CDN or edge PoPs) and use warm, reused connections back to origin, connection reuse with HTTP/2 or HTTP/3, session resumption (0-RTT only for idempotent requests because of replay), OCSP stapling so clients don't make a separate revocation lookup, and ECDSA certificates to cut handshake CPU on the server.

    </details>

12. kube-proxy in iptables mode on a cluster with 10,000 Services is slow to apply changes. Why, and what are the options? `hard`

    <details>
    <summary>Answer</summary>

    iptables rules are a linear list per chain, and kube-proxy rewrites large rule sets on every change. With tens of thousands of Services and endpoints, each sync takes seconds and new connections are matched against long chains. Options: the nftables mode (set-based lookups, incremental updates; needs kernel 5.13+), an eBPF dataplane like Cilium's kube-proxy replacement, tuning `minSyncPeriod` to batch changes, or reducing the number of Services and endpoints (EndpointSlices already help). IPVS mode used to be the answer, but it's deprecated since Kubernetes 1.35 ([virtual IPs and proxies](https://kubernetes.io/docs/reference/networking/virtual-ips/)).

    </details>

13. How would you find out where packets are being dropped on a busy host? `hard`

    <details>
    <summary>Answer</summary>

    Go layer by layer with counters before capturing. `ip -s link` and `ethtool -S` for NIC and driver drops, `/proc/net/softnet_stat` for backlog drops (and `ethtool -l`/`-x` for queue and RSS layout if one CPU is doing all the softirq work), `nstat -az` for TCP/UDP drops and overflows, `conntrack -S` for netfilter. Then `dropwatch` or `perf record -e skb:kfree_skb` (or `bpftrace` on that tracepoint, which includes a drop reason on recent kernels) to see exactly which kernel function drops them. Capture with `tcpdump` last, because a capture shows only what reached the capture point.

    </details>

14. A fleet of 500 pods in private subnets calls a third-party API through a cloud NAT. At peak, some calls fail to connect while the NAT's own CPU and bandwidth are fine. What's going on? `hard`

    <details>
    <summary>Answer</summary>

    Port exhaustion on the NAT. All 500 pods share the NAT's IPs, and every connection to one destination IP and port needs a unique source port on a NAT IP, so the limit is per NAT IP per destination: on AWS, 55,000 simultaneous connections per NAT IPv4 address to each unique destination; on Google Cloud NAT, a per-VM port allocation (64 by default with static allocation) that one busy VM can exhaust alone. The API being one hostname with few IPs makes it worse. I'd confirm with the NAT's metrics (AWS `ErrorPortAllocation`, Cloud NAT dropped-sent-packets with reason OUT_OF_RESOURCES) and connection counts per destination. Fixes, in order: connection reuse (keepalive and pooling in the client, since a new connection per call is the real bug), more NAT IPs or dynamic port allocation, and splitting traffic across NAT gateways per zone. If the provider offers a private endpoint, that skips the NAT entirely.

    </details>

15. When would you use anycast for a service, and what can go wrong? `hard`

    <details>
    <summary>Answer</summary>

    Anycast fits services that need one global address and short, stateless exchanges: DNS, the front edge of a CDN, DDoS absorption, where traffic should land at the nearest site and a site can leave by withdrawing its route. Problems: BGP "nearest" isn't latency-nearest, so some users land far away; route changes can move a long TCP flow to a different site mid-connection and reset it; and there's no load awareness, so one site can be overloaded while BGP keeps sending traffic. Health-based withdrawal needs care: if every site uses the same health check against a shared dependency, a failure of that dependency withdraws every site at once, which is what happened to Facebook's DNS in October 2021. I'd want a rule that stops the last sites from withdrawing, staged rollout of route changes, and out-of-band access that doesn't depend on the same network.

    </details>

## Links

- RFCs: [9293 (TCP)](https://www.rfc-editor.org/rfc/rfc9293.html), [6298 (RTO)](https://www.rfc-editor.org/rfc/rfc6298), [6928 (initial window)](https://www.rfc-editor.org/rfc/rfc6928), [8985 (RACK-TLP)](https://www.rfc-editor.org/rfc/rfc8985), [9438 (CUBIC)](https://www.rfc-editor.org/rfc/rfc9438), [1191 (PMTUD)](https://www.rfc-editor.org/rfc/rfc1191), [4821 (PLPMTUD)](https://www.rfc-editor.org/rfc/rfc4821), [8446 (TLS 1.3)](https://www.rfc-editor.org/rfc/rfc8446), [9000 (QUIC)](https://www.rfc-editor.org/rfc/rfc9000), [BBR draft](https://datatracker.ietf.org/doc/html/draft-ietf-ccwg-bbr)
- Kernel docs: [ip-sysctl](https://docs.kernel.org/networking/ip-sysctl.html), [conntrack sysctls](https://docs.kernel.org/networking/nf_conntrack-sysctl.html), [scaling (RSS/RPS/RFS)](https://docs.kernel.org/networking/scaling.html), [AF_XDP](https://docs.kernel.org/networking/af_xdp.html)
- Man pages: [tcp(7)](https://man7.org/linux/man-pages/man7/tcp.7.html), [ss(8)](https://man7.org/linux/man-pages/man8/ss.8.html), [listen(2)](https://man7.org/linux/man-pages/man2/listen.2.html), [resolv.conf(5)](https://man7.org/linux/man-pages/man5/resolv.conf.5.html), [tc(8)](https://man7.org/linux/man-pages/man8/tc.8.html), [tracepath(8)](https://man7.org/linux/man-pages/man8/tracepath.8.html)
- Cloudflare: [SYN packet handling](https://blog.cloudflare.com/syn-packet-handling-in-the-wild/), [PMTU discovery in practice](https://blog.cloudflare.com/path-mtu-discovery-in-practice/), [when TCP sockets refuse to die](https://blog.cloudflare.com/when-tcp-sockets-refuse-to-die/)
- [Maglev: a fast and reliable software network load balancer](https://research.google/pubs/maglev-a-fast-and-reliable-software-network-load-balancer/)
