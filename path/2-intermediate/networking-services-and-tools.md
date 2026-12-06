# Networking services and tools

Part of the [networking track](../../tracks/networking.md). **Prerequisites:** [networking from zero](../1-beginner/networking-from-zero.md) and [networking](../1-beginner/networking.md). **Time:** 6-8 hours with the exercises.

The services every network depends on but nobody thinks about until they break (DHCP, NAT, VPNs, email authentication), and the tools for finding out what's wrong (nmap, nc, mtr, iperf3, tcpdump). Interviewers ask about these in networking rounds and in troubleshooting scenarios like "nobody in the office can get an address" or "our emails go to spam".

The tool output on this page comes from two Debian 12 containers on a Docker network, set up as in [networking from zero](../1-beginner/networking-from-zero.md#try-it-yourself), unless it says otherwise.

## DHCP

A machine joining a network needs an IP address, a subnet mask, a default gateway and DNS servers. **DHCP** hands them out automatically ([RFC 2131](https://www.rfc-editor.org/rfc/rfc2131.html)). It runs over UDP, server on port 67 and client on port 68, and the exchange has four messages, remembered as **DORA**:

1. **Discover:** the client has no address yet, so it broadcasts "is there a DHCP server?".
2. **Offer:** a server replies with an address it's willing to lease.
3. **Request:** the client broadcasts which offer it's taking (there may be several servers).
4. **Acknowledge:** the server confirms, with the lease time and options (gateway, DNS, domain, NTP).

The address is a **lease**, not a gift. By default the client tries to renew with the same server at half the lease time (T1), and with any server at 87.5% (T2). If the lease runs out with no renewal, the client must stop using the address.

Things that go wrong:

- **Pool exhausted.** A /24 with a 7-day lease on guest Wi-Fi runs out when hundreds of phones pass through. Clients get no address and fall back to a `169.254.x.x` link-local address, which is the giveaway. Shorten the lease or widen the pool.
- **Rogue DHCP server.** Someone plugs in a home router and it starts answering Discovers with the wrong gateway. Half the office breaks. Switches have **DHCP snooping** to block offers from untrusted ports.
- **Different subnet from the server.** Broadcasts don't cross routers, so routers run a **DHCP relay** (`ip helper-address` on Cisco) that forwards requests to a central server.

In the cloud you rarely run DHCP yourself: the provider's DHCP gives each instance its address, and you control the options (DNS servers, domain name) through settings like AWS's DHCP option sets.

## NAT

**NAT** (network address translation) rewrites addresses in packets as they pass through a router. The common kind, sometimes called PAT or masquerading, lets many private addresses share one public address:

1. A laptop at `192.168.1.20:51000` connects to `93.184.215.14:443`.
2. The home router rewrites the source to its public address, say `203.0.113.7:40001`, and records the mapping in a table.
3. The reply comes back to `203.0.113.7:40001`. The router looks up the mapping and rewrites the destination back to `192.168.1.20:51000`.

Consequences that matter for SREs:

- **Inbound connections don't work** unless you add a port forward, because there's no mapping until the inside starts the conversation. That's also a crude kind of firewall.
- **The NAT table is finite.** Each mapping uses a source port on the public address, and there are about 64,000 per destination. A cloud NAT gateway serving many instances that all talk to one API endpoint can run out of ports and drop new connections. AWS documents up to 55,000 simultaneous connections to each unique destination for each IPv4 address on a NAT gateway, and you can add addresses to raise it ([NAT gateway troubleshooting](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-troubleshooting.html)).
- **Idle mappings expire.** A long-lived connection with no traffic gets its mapping removed, and the next packet from either side vanishes. Use TCP keepalives shorter than the NAT idle timeout (AWS NAT gateway: 350 seconds, same docs).
- **Logs show the NAT address.** Servers on the internet see the public address, not the client's real one; behind a load balancer, read `X-Forwarded-For` or use PROXY protocol.

Linux does NAT with nftables or iptables (`masquerade`), and Kubernetes Services rely on it: kube-proxy rewrites a Service's virtual IP to a pod IP with destination NAT. [Networking internals](../4-staff/networking-internals.md#ephemeral-ports-nat-and-idle-timeouts) goes deeper.

## VPNs

A **VPN** carries private network traffic inside encrypted packets across a network you don't trust, usually the internet. Two shapes:

- **Site-to-site:** connects two networks, like an office to a cloud VPC, or two clouds. Routers or cloud VPN gateways at each end; the machines behind them don't know it's there.
- **Remote access:** connects one person's laptop to a private network.

The protocols you'll hear about:

| Protocol | Runs over | Where you'll see it |
|---|---|---|
| IPsec (IKEv2) | UDP 500 for key exchange, UDP 4500 when there's NAT on the path; the data itself is ESP | cloud site-to-site VPNs (AWS, Google Cloud and Azure all offer them), firewalls, enterprise remote access |
| WireGuard | one UDP port | modern remote access and mesh networks (Tailscale is built on it); in the Linux kernel since 5.6 |
| OpenVPN | UDP or TCP, often 1194 or 443 | older remote access setups; runs over TLS |

[WireGuard](https://www.wireguard.com/) is the easiest to understand because the configuration is tiny. Each peer has a key pair; you list the other side's public key and which addresses it's allowed to use:

```ini
[Interface]
PrivateKey = <this machine's private key>
Address = 10.99.0.1/24
ListenPort = 51820

[Peer]
PublicKey = <the other machine's public key>
AllowedIPs = 10.99.0.2/32, 10.20.0.0/16
Endpoint = vpn.example.com:51820
PersistentKeepalive = 25
```

`AllowedIPs` does two jobs: it's the routing table (send traffic for these ranges to this peer) and the access list (accept packets from this peer only with these source addresses). `PersistentKeepalive` sends a packet every 25 seconds so NAT mappings on the path don't expire. Under the hood it uses Curve25519 for key exchange and ChaCha20-Poly1305 for encryption ([protocol page](https://www.wireguard.com/protocol/)).

Things that go wrong with VPNs:

- **Overlapping address ranges.** The office uses `10.0.0.0/16` and so does the VPC; routes can't tell them apart. Plan address space across everything you might ever connect.
- **MTU.** Encryption adds headers, so a full-size 1500-byte packet no longer fits. If ICMP "fragmentation needed" messages are blocked, large packets vanish while small ones work: SSH logs in, then hangs on `ls` of a big directory. Lower the tunnel MTU or clamp TCP MSS.
- **Tunnel up, traffic not flowing.** Usually routes (the other side doesn't know to send replies back through the tunnel) or security groups and firewalls that don't allow the remote range.

Many companies are replacing remote-access VPNs with **zero-trust access**: instead of putting the laptop on the network, a proxy checks the user's identity and device for each application request (Google's BeyondCorp papers describe the model). Site-to-site VPNs remain common.

## Email: SMTP, MX, SPF, DKIM and DMARC

Email gets an SRE's attention when password resets or alerts stop arriving, or land in spam. Sending mail is SMTP from your server to the recipient domain's mail servers, which you find through its **MX** records. Real records for `gmail.com`, looked up through Google's DNS-over-HTTPS API on 6 Dec 2026 (sorted by preference):

```text
gmail.com MX
5 gmail-smtp-in.l.google.com.
10 alt1.gmail-smtp-in.l.google.com.
20 alt2.gmail-smtp-in.l.google.com.
30 alt3.gmail-smtp-in.l.google.com.
40 alt4.gmail-smtp-in.l.google.com.
```

Lower numbers are tried first. SMTP itself doesn't check who you are: anyone can write `From: billing@yourbank.com`. Three DNS-published mechanisms fix that.

### SPF: which servers may send for a domain

**SPF** ([RFC 7208](https://www.rfc-editor.org/rfc/rfc7208.html)) is a TXT record listing the IP addresses allowed to send mail for a domain:

```text
gmail.com TXT
v=spf1 redirect=_spf.google.com

_spf.google.com TXT
v=spf1 ip4:74.125.0.0/16 ip4:192.178.47.0/24 ip4:192.179.92.0/22 ip4:209.85.128.0/17 ip6:2001:4860:4864::/56 ... ~all
```

The receiver checks the connecting server's IP against the list for the domain in the envelope sender (`MAIL FROM`). `~all` at the end means "anything else is a soft fail"; `-all` means hard fail. SPF allows at most 10 mechanisms that need DNS lookups (`include`, `a`, `mx`, `redirect` and a few others); go over and the result is a permanent error, which counts as a failure. That limit bites companies that `include:` every SaaS tool they send through.

### DKIM: a signature on each message

**DKIM** ([RFC 6376](https://www.rfc-editor.org/rfc/rfc6376.html)) has the sending server sign headers and body with a private key. The signature header names a **selector**, and the receiver fetches the public key from `<selector>._domainkey.<domain>`:

```text
20230601._domainkey.gmail.com TXT
v=DKIM1; k=rsa; p=
```

That one has an empty `p=`, which the RFC defines as "this key has been revoked". It's what a careful operator leaves behind after rotating to a new selector: messages still signed with the old key fail cleanly instead of verifying. Rotation works by publishing a new selector, switching signing to it, then emptying the old one.

DKIM survives forwarding (SPF doesn't, because the forwarder's IP isn't in your list), but it breaks if anything modifies the signed parts, such as a mailing list adding a footer.

### DMARC: tying it to the visible From

SPF and DKIM check domains the user never sees. **DMARC** requires that at least one of them passes for a domain that matches (aligns with) the `From:` header, and tells receivers what to do otherwise:

```text
_dmarc.gmail.com TXT
v=DMARC1; p=none; sp=quarantine; rua=mailto:mailauth-reports@google.com
```

- `p=` is the policy for the domain: `none` (monitor only), `quarantine` (spam folder) or `reject`.
- `sp=` is the policy for subdomains. Here it's stricter than the main domain.
- `rua=` is where receivers send daily aggregate reports: which IPs sent mail claiming to be you, and whether they passed.

DMARC was first published as informational RFC 7489; it's now a standards-track protocol, [RFC 9989](https://www.rfc-editor.org/rfc/rfc9989.html), published May 2026. Since February 2024, Gmail has required SPF, DKIM and DMARC from anyone sending 5,000 or more messages a day to Gmail accounts, and it started rejecting non-compliant traffic more strictly from November 2025 ([Google's sender guidelines FAQ](https://support.google.com/a/answer/14229414)).

The safe rollout: publish SPF and DKIM for every service that sends as your domain, publish DMARC at `p=none` with `rua=`, read the reports for a few weeks until every legitimate sender passes, then move to `quarantine` and `reject`. Going straight to `reject` silently drops mail from the marketing tool nobody told you about.

## Tools

### nc: can I open a connection?

`nc` (netcat) opens a TCP or UDP connection and nothing else, which makes it the quickest test of "is the port reachable":

```text
$ nc -zv server 80
Connection to server (172.24.0.2) 80 port [tcp/*] succeeded!
$ nc -zv server 81
nc: connect to server (172.24.0.2) port 81 (tcp) failed: Connection refused
```

`-z` connects without sending data, `-v` prints the result, `-w 3` gives up after 3 seconds instead of waiting for the system timeout. It can also listen (`nc -l 9000`) so you can test a firewall rule before the real service exists. Many minimal images don't have it; `timeout 3 bash -c '</dev/tcp/server/80'` does the same job in pure bash.

### nmap: what's open on a host?

nmap scans many ports and tells you their state. Only scan machines you own or have permission to test; scanning other people's networks can break their acceptable use policy or the law.

```text
$ nmap -sT -p 1-1000 server
Nmap scan report for server (172.24.0.2)
Host is up (0.000087s latency).
Not shown: 998 closed tcp ports (conn-refused)
PORT   STATE SERVICE
22/tcp open  ssh
80/tcp open  http

$ nmap -sV -p 22,80 server
PORT   STATE SERVICE VERSION
22/tcp open  ssh     OpenSSH 9.2p1 Debian 2+deb12u10 (protocol 2.0)
80/tcp open  http    nginx 1.22.1
```

`-sT` does full TCP connects (no root needed); the default with root is a SYN scan (`-sS`), which never completes the handshake. `-sV` talks to each open port to identify the software and version. Port states ([nmap docs](https://nmap.org/book/man-port-scanning-basics.html)): **open** (something accepted), **closed** (reachable, nothing listening: the host sent a reset), and **filtered** (no answer, or an ICMP unreachable: a firewall is in the way). The SRE uses: checking what a server exposes after a change, confirming a security group really blocks a port, and finding which hosts in a subnet run an old OpenSSH.

### mtr: where on the path is the problem?

`mtr` combines `ping` and `traceroute`: it sends probes with increasing TTL to find every hop, and keeps sending to measure loss and latency at each one. From a sandboxed machine whose network blocks outbound ICMP beyond its gateway:

```text
$ mtr -n -r -c 10 1.1.1.1
HOST: client                      Loss%   Snt   Last   Avg  Best  Wrst StDev
  1.|-- 172.24.0.1                 0.0%    10    0.1   0.1   0.1   0.2   0.0
  2.|-- ???                       100.0    10    0.0   0.0   0.0   0.0   0.0
```

`???` means no hop replied, not that the network is down. Reading mtr correctly:

- **Loss at one middle hop that doesn't continue to later hops is not real loss.** Routers rate-limit the ICMP replies mtr depends on, while still forwarding traffic fine. Only loss that starts at a hop and persists all the way to the destination matters.
- **Latency that jumps at one hop and stays high** shows where the slow link is (often an ocean crossing, which is physics, not a fault).
- **Use TCP probes when ICMP is filtered:** `mtr -T -P 443 host` sends TCP SYNs to port 443, which firewalls usually let through. Be aware that a proxy or middlebox on the path can answer for the destination: from the same sandbox, `mtr -T -P 443 1.1.1.1` reported reaching 1.1.1.1 in two hops at 0.6 ms, which is the sandbox's own network answering, not Cloudflare.
- **Run it in both directions.** Internet routing is often asymmetric, and the return path can be the broken one.

### iperf3: how much bandwidth is there?

`iperf3` measures throughput between two machines you control. Run `iperf3 -s` on one and the client on the other:

```text
$ iperf3 -c server -t 3
[  5]   0.00-3.00   sec  16.5 GBytes  47.2 Gbits/sec  363             sender
[  5]   0.00-3.00   sec  16.5 GBytes  47.2 Gbits/sec                  receiver

$ iperf3 -c server -u -b 100M -t 3
[  5]   0.00-3.00   sec  35.8 MBytes   100 Mbits/sec  0.000 ms  0/25890 (0%)  sender
[  5]   0.00-3.00   sec  35.6 MBytes  99.6 Mbits/sec  0.012 ms  99/25890 (0.38%)  receiver
```

The TCP test ran between two containers on one host, so 47 Gbit/s is memory bandwidth, not a network; the `363` is TCP retransmits. The UDP test sends at a fixed rate (`-b 100M`) and reports jitter and loss at the receiver: 99 of 25,890 datagrams lost. Use iperf3 to settle "is the network slow or is the app slow": if iperf3 between the same two hosts gets the expected bandwidth, look at the application. Add `-P 4` for parallel streams (a single TCP stream on a long-distance link is often limited by window size and latency, not bandwidth) and `-R` to test the reverse direction.

### tcpdump and curl timing

[Networking from zero](../1-beginner/networking-from-zero.md#watching-a-tcp-connection) walks through a tcpdump capture; [networking](../1-beginner/networking.md) covers `curl -w` timings. Together with the tools above, that's the toolkit for most network questions:

| Question | Tool |
|---|---|
| Does the name resolve, and to what? | `dig`, `getent hosts` |
| Is the port reachable? | `nc -zv`, `curl -v` |
| What's listening on this host? | `ss -tlnp` (on the host), `nmap` (from outside) |
| Where on the path is loss or latency? | `mtr` |
| How much bandwidth is there? | `iperf3` |
| Where does the time go in one request? | `curl -w` |
| What's really on the wire? | `tcpdump`, then Wireshark |

## Exercises

1. A new office floor's laptops all show addresses like `169.254.83.10`. What happened, and where do you look?

   <details>
   <summary>Solution</summary>

   `169.254.0.0/16` is the link-local range clients assign themselves when DHCP gets no answer. Either the DHCP server isn't reachable from that floor's VLAN (missing or wrong DHCP relay on the router, VLAN not trunked), the server is down, or its pool for that subnet is exhausted. Check the server's logs and lease table for that scope, then the relay configuration, then capture on the floor's network for Discover messages with no Offer.

   </details>

2. Hundreds of pods in private subnets call one partner API through a NAT gateway. During peak hours, some new connections fail. What's the likely cause and the fixes?

   <details>
   <summary>Solution</summary>

   NAT port exhaustion to that single destination: each connection needs a source port on the NAT's public address, and the number of simultaneous connections to one destination IP and port is limited (55,000 per address on an AWS NAT gateway). Look at the NAT gateway's port allocation error metric. Fixes: reuse connections with keep-alive and pooling instead of a new connection per request, add more public addresses to the NAT gateway or spread across several, or reach the partner over a private connection that avoids NAT.

   </details>

3. You set up a site-to-site VPN. The tunnel shows "up" on both sides, but nothing gets through. List what you check.

   <details>
   <summary>Solution</summary>

   Routes on both sides (does each network send traffic for the other's range into the tunnel, and do replies come back the same way?), the ranges the tunnel is configured to carry on both ends, firewalls and security groups allowing the remote range, overlapping address space, and MTU (try `ping -M do -s 1400` and smaller sizes; if small packets work and big ones don't, lower the MTU or clamp MSS).

   </details>

4. Write an SPF record for `example.com` whose mail comes from your own servers in `198.51.100.0/24` and from Google Workspace, and rejects everything else.

   <details>
   <summary>Solution</summary>

   ```text
   example.com. TXT "v=spf1 ip4:198.51.100.0/24 include:_spf.google.com -all"
   ```

   `-all` is a hard fail; use `~all` while you're still finding all your senders. Count the DNS lookups: `include:` counts, and the included record's own includes count too, up to 10 in total.

   </details>

5. Password reset emails from your app started landing in spam yesterday. What do you check?

   <details>
   <summary>Solution</summary>

   Look at the headers of a received message: the `Authentication-Results` header shows the SPF, DKIM and DMARC results. Common causes: the app started sending through a new provider that isn't in SPF and doesn't sign with a DKIM key for your domain, so DMARC fails; a DKIM key was rotated and the DNS record not updated; SPF went over 10 lookups after someone added an include. Then check the sending IP's reputation and the provider's bounce reports, and read your DMARC aggregate reports for the new failing source.

   </details>

6. `iperf3` between two VMs in different regions gets 300 Mbit/s with one stream and 1.2 Gbit/s with `-P 8`. What does that tell you?

   <details>
   <summary>Solution</summary>

   The path has the bandwidth, but one TCP stream can't use it: throughput per stream is limited to roughly window size divided by round-trip time, and on a long-distance link the round-trip time is large. Options: larger TCP buffers (`net.ipv4.tcp_rmem` and `tcp_wmem` maximums), a congestion control algorithm that copes better with latency (BBR), or parallel connections in the application. [Networking internals](../4-staff/networking-internals.md#congestion-control-cubic-and-bbr) covers why.

   </details>

## Interview questions

1. Walk through how a laptop gets an IP address when it joins a network. `easy`

   <details>
   <summary>Answer</summary>

   DHCP's four steps: the client broadcasts a Discover from 0.0.0.0, servers reply with Offers, the client broadcasts a Request naming the offer it accepts, and the server sends an Acknowledge with the lease time and options like gateway and DNS servers. The client renews at half the lease time. If the server is on another subnet, a relay on the router forwards the broadcasts. If nothing answers, the client gives itself a 169.254.x.x address.

   </details>

2. What problems does NAT cause, and how do they show up in production? `medium`

   <details>
   <summary>Answer</summary>

   Port exhaustion when many clients talk to one destination through one public address (new connections fail at peak); idle connections silently dropped when the NAT mapping times out (the next request on a pooled connection hangs or resets, so set keepalives below the timeout); servers seeing the NAT address instead of the client (need `X-Forwarded-For` or PROXY protocol); inbound connections impossible without forwarding; and protocols that embed addresses in the payload breaking. In Kubernetes, conntrack table exhaustion on nodes is the same family of problem.

   </details>

3. Explain SPF, DKIM and DMARC, and why you need all three. `medium`

   <details>
   <summary>Answer</summary>

   SPF lists the IPs allowed to send for the envelope sender's domain; it breaks when mail is forwarded. DKIM signs the message with a key published in DNS; it survives forwarding but breaks if the content is modified. Neither checks the `From:` address the user sees. DMARC requires SPF or DKIM to pass for a domain aligned with `From:`, says what to do on failure (none, quarantine, reject), and sends reports so you can see who's sending as you. Large mailbox providers like Gmail now require all three from bulk senders.

   </details>

4. `mtr` shows 40% loss at hop 6 and 0% at the destination. Is there a problem? `easy`

   <details>
   <summary>Answer</summary>

   Not at hop 6. That router is rate-limiting or deprioritising the ICMP replies mtr asks it for, while forwarding traffic normally; the proof is that later hops and the destination show no loss. Loss only matters if it starts at a hop and continues to every hop after it, including the destination.

   </details>

5. An SSH session over the VPN connects, but hangs as soon as you run a command with a lot of output. What's going on? `hard`

   <details>
   <summary>Answer</summary>

   An MTU black hole. The tunnel adds headers, so the path MTU is less than 1500. Small packets (the login exchange) fit; large ones (the output) are too big. Normally the router sends ICMP "fragmentation needed" and the sender lowers its packet size (path MTU discovery), but if a firewall drops that ICMP, the big packets just disappear. Confirm with `ping -M do -s <size>` to find the largest size that works. Fix by allowing the ICMP, lowering the tunnel interface MTU, or clamping TCP MSS on the tunnel.

   </details>

6. How would you check that a security group change really closed port 6379 to the internet? `easy`

   <details>
   <summary>Answer</summary>

   Test from outside, not by reading the rule: from a machine outside the VPC, `nc -zv -w 3 <public-ip> 6379` or `nmap -Pn -p 6379 <public-ip>` should time out or show `filtered`. Then check there isn't another path, like a second security group on the same instance, a load balancer listener, or a public IPv6 address with its own rules. Ideally, add a recurring external scan of your public ranges so a regression gets caught.

   </details>

## Checkpoint: you can now

- Explain DHCP, NAT and their failure modes.
- Describe site-to-site and remote-access VPNs, read a WireGuard config, and debug a tunnel that's up but passes nothing.
- Read SPF, DKIM and DMARC records and roll out DMARC safely.
- Choose the right tool among nc, nmap, mtr, iperf3, tcpdump and curl, and read their output without being misled.

**Next:** [networking internals](../4-staff/networking-internals.md) for the kernel's side of TCP, conntrack and load balancing, or the [networking interview round](../../interview/rounds/networking.md).
