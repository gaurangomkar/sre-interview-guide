# Networking from zero

Part of the [networking track](../../tracks/networking.md). **Prerequisites:** [the shell and the filesystem](linux-command-line.md). No networking knowledge needed. **Time:** 8-10 hours with the exercises.

This page is the bridge into [networking](networking.md), which assumes you already know what an IP address, a port and a subnet are. If those words are fuzzy, start here. Everything is shown with real output from two Debian containers on a Docker network, `client` (172.24.0.3) and `server` (172.24.0.2, running nginx and sshd). You can build the same setup in a few minutes; the commands are at the end.

## What a network does

A network moves chunks of data, called **packets**, from one machine to another. Each packet carries a header (where it's from, where it's going, what kind of data it holds) and a payload (the data itself). Big messages, like a web page, are split into many packets and reassembled at the other end.

To get there, the packet needs three kinds of address:

| Address | Example | Scope | Who uses it |
|---|---|---|---|
| MAC address | `02:42:ac:18:00:02` | one local network segment | network cards and switches |
| IP address | `172.24.0.2` | the whole route, end to end | routers |
| Port | `80` | one machine | the operating system, to pick which program gets the data |

An analogy that holds up well enough: the IP address is the building's street address, the port is the flat number, and the MAC address is what the postman on this street uses to find the right letterbox.

## Layers

Networking is built in layers. Each layer does one job and relies on the one below. You only need four:

| Layer | Job | Examples |
|---|---|---|
| Link | get a frame to the next device on the same network | Ethernet, Wi-Fi, MAC addresses, ARP |
| Internet | get a packet across many networks to the right machine | IP, ICMP (`ping`), routing |
| Transport | get data to the right program, reliably if needed | TCP, UDP, ports |
| Application | the actual conversation | HTTP, DNS, SSH, TLS |

When something breaks, the layer tells you where to look. "Can't ping it" is a link or internet problem. "Ping works but the web page doesn't load" is transport or application. You'll meet the seven-layer OSI model in interviews; the four above map onto it (link is OSI 1-2, internet is 3, transport is 4, application is 5-7), and "L4" and "L7" load balancers are named after OSI numbers.

## IP addresses

An IPv4 address is 32 bits, written as four numbers from 0 to 255 separated by dots: `172.24.0.3`. Each number is 8 bits, an **octet**.

Your machine's addresses:

```text
$ ip -br addr
lo               UNKNOWN        127.0.0.1/8 ::1/128
eth0@if346       UP             172.24.0.3/16
```

- `lo` is the loopback interface. `127.0.0.1` always means "this machine".
- `eth0` is the network card. Its address is `172.24.0.3`, and the `/16` describes the network it's on (next section).

### Networks and CIDR

An IP address has two parts: the **network** part and the **host** part. The number after the slash, the **prefix length**, says how many bits from the left are the network part. Machines with the same network part are on the same network and can talk directly; anything else goes through a router.

`172.24.0.3/16` means the first 16 bits (`172.24`) are the network and the last 16 bits (`0.3`) identify the host. Writing a network this way is called **CIDR notation**.

The number of addresses in a network is 2 to the power of the host bits:

| Prefix | Host bits | Addresses | Also written as (netmask) | Typical use |
|---|---|---|---|---|
| /8 | 24 | 16,777,216 | 255.0.0.0 | a whole private range |
| /16 | 16 | 65,536 | 255.255.0.0 | a cloud VPC |
| /20 | 12 | 4,096 | 255.255.240.0 | a large subnet |
| /24 | 8 | 256 | 255.255.255.0 | a typical subnet |
| /26 | 6 | 64 | 255.255.255.192 | a small subnet |
| /32 | 0 | 1 | 255.255.255.255 | one host |

In each network, the first address is the network address and the last is the **broadcast** address, so a /24 has 254 usable host addresses. Clouds reserve a few more: AWS keeps five per subnet.

Python's `ipaddress` module checks your arithmetic:

```text
>>> import ipaddress as i
>>> n = i.ip_network("10.20.0.0/16"); print(n.num_addresses, n.netmask)
65536 255.255.0.0
>>> for s in list(n.subnets(new_prefix=20))[:4]: print(s, s.num_addresses)
10.20.0.0/20 4096
10.20.16.0/20 4096
10.20.32.0/20 4096
10.20.48.0/20 4096
>>> i.ip_address("10.20.37.5") in i.ip_network("10.20.32.0/20")
True
```

Splitting a /16 into /20s gives 16 subnets (2 to the power of 20 minus 16) of 4,096 addresses each, starting every 16 in the third octet.

### Private and public addresses

Three ranges are reserved for private networks and never routed on the internet ([RFC 1918](https://www.rfc-editor.org/rfc/rfc1918.html)):

- `10.0.0.0/8`
- `172.16.0.0/12` (172.16.0.0 to 172.31.255.255; the containers here are in it)
- `192.168.0.0/16`

Home networks, offices and cloud VPCs use these. To reach the internet, a router translates private addresses to a public one with **NAT** (network address translation). Covered properly in [networking services and tools](../2-intermediate/networking-services-and-tools.md#nat).

### IPv6

IPv4 has about 4.3 billion addresses, and they ran out years ago. IPv6 addresses are 128 bits, written in hexadecimal groups: `2001:db8::1` (`::` stands for a run of zero groups). The ideas are the same: a prefix (`/64` is the standard subnet size), routing, and `::1` as loopback. Most of this guide uses IPv4 because that's what interview questions use, but expect dual-stack networks at work.

## Routing: how a packet leaves the machine

Every machine has a **routing table** that says where to send packets for each destination:

```text
$ ip route
default via 172.24.0.1 dev eth0
172.24.0.0/16 dev eth0 proto kernel scope link src 172.24.0.3
```

Read it from the most specific match:

- Anything in `172.24.0.0/16` is on the local network: send it straight out of `eth0`.
- Anything else uses the **default route**: send it to the **gateway** `172.24.0.1`, a router that knows where to go next.

Each router on the way does the same thing with its own table, until the packet reaches the destination's network. Each step is a **hop**. `traceroute` and `mtr` show the hops.

## ARP: from IP address to MAC address

To send a packet to `172.24.0.2` on the local network, the client needs that machine's MAC address. It broadcasts an ARP request ("who has 172.24.0.2?") and the owner replies. The answers are cached:

```text
$ ip neigh
172.24.0.1 dev eth0 lladdr 02:42:91:3b:d9:2e REACHABLE
172.24.0.2 dev eth0 lladdr 02:42:ac:18:00:02 REACHABLE
```

For a destination on another network, the client looks up the gateway's MAC, not the destination's. The IP header says the final destination; the Ethernet frame says the next hop.

## Ports, TCP and UDP

An IP address gets the packet to a machine. A **port** (0 to 65535) gets it to a program. Servers listen on well-known ports: 22 for SSH, 53 for DNS, 80 for HTTP, 443 for HTTPS, 5432 for PostgreSQL. Clients use a random high **ephemeral port** for their end.

A connection is identified by four things: source IP, source port, destination IP, destination port. That's why one server can hold thousands of connections on port 80: each has a different client address or port.

What's listening on a machine:

```text
$ ss -tlnp            # run on the server
State  Recv-Q Send-Q Local Address:Port  Peer Address:Port Process
LISTEN 0      128          0.0.0.0:22         0.0.0.0:*    users:(("sshd",pid=8,fd=3))
LISTEN 0      511          0.0.0.0:80         0.0.0.0:*    users:(("nginx",pid=10,fd=5))
LISTEN 0      4096      127.0.0.11:44181      0.0.0.0:*
LISTEN 0      128             [::]:22            [::]:*    users:(("sshd",pid=8,fd=4))
LISTEN 0      511             [::]:80            [::]:*    users:(("nginx",pid=10,fd=6))
LISTEN 0      4096               *:5201             *:*    users:(("iperf3",pid=14,fd=3))
```

`0.0.0.0` means "every IPv4 address on this machine" and `[::]` the same for IPv6. The line with no process is Docker's embedded DNS server, which lives in the container's network namespace but not in its process list. A server listening on `127.0.0.1:80` instead would only accept connections from the machine itself, which is a common reason for "it works on the box but not from outside".

**TCP** gives a reliable, ordered stream of bytes. It sets up a connection first, numbers every byte, resends anything lost and slows down when the network is congested. HTTP, SSH and databases use it.

**UDP** sends independent datagrams with no connection, no ordering and no resending. It's simpler and has less delay. DNS queries, video calls, and QUIC (HTTP/3) use it; QUIC adds its own reliability on top.

### Watching a TCP connection

Here's `curl http://server/` captured with `tcpdump` on the client (trimmed to the interesting columns):

```text
172.24.0.3.41654 > 172.24.0.2.80: Flags [S],  seq 2870192638
172.24.0.2.80 > 172.24.0.3.41654: Flags [S.], seq 2620872524, ack 2870192639
172.24.0.3.41654 > 172.24.0.2.80: Flags [.],  ack 1
172.24.0.3.41654 > 172.24.0.2.80: Flags [P.], seq 1:71, ack 1, length 70
172.24.0.2.80 > 172.24.0.3.41654: Flags [.],  ack 71
172.24.0.2.80 > 172.24.0.3.41654: Flags [P.], seq 1:854, ack 71, length 853
172.24.0.3.41654 > 172.24.0.2.80: Flags [.],  ack 854
172.24.0.3.41654 > 172.24.0.2.80: Flags [F.], seq 71, ack 854
172.24.0.2.80 > 172.24.0.3.41654: Flags [F.], seq 854, ack 72
172.24.0.3.41654 > 172.24.0.2.80: Flags [.],  ack 855
```

- Lines 1-3 are the **three-way handshake**: SYN (`S`), SYN-ACK (`S.`), ACK (`.`). The client picked ephemeral port 41654. Each side picks a random starting sequence number; after the handshake tcpdump shows them relative to it, starting at 1.
- Line 4 is the HTTP request: 70 bytes (`P` is push, "deliver this now").
- Line 6 is the response: 853 bytes of headers and page.
- Lines 8-10 close the connection: a FIN (`F`) from each side, each acknowledged.

The whole exchange took less than half a millisecond on one machine. Across an ocean each round trip is around 70-150 ms, which is why the handshake (and TLS on top of it) matters for latency.

### Refused versus timed out

Two errors you'll see constantly:

```text
$ nc -zv server 80
Connection to server (172.24.0.2) 80 port [tcp/*] succeeded!
$ nc -zv server 81
nc: connect to server (172.24.0.2) port 81 (tcp) failed: Connection refused
```

**Connection refused** means the machine answered and said nothing is listening on that port (it sent a TCP reset). The network path is fine. **Connection timed out** means no answer at all: the machine is down, a firewall silently dropped the packets, or there's no route. Refused points at the service; timed out points at the network or a firewall.

## DNS: from names to addresses

People use names; packets need addresses. **DNS** maps one to the other. On this Docker network, Docker runs a small DNS server at `127.0.0.11`:

```text
$ cat /etc/resolv.conf
nameserver 127.0.0.11
options ndots:0

$ dig server +noall +answer
server.            600    IN    A    172.24.0.2
```

The answer says: the name `server` has an `A` record (an IPv4 address), `172.24.0.2`, and it may be cached for 600 seconds (the **TTL**).

On the internet, your machine asks a **recursive resolver** (your ISP's, your company's, or a public one like 1.1.1.1). If the resolver doesn't have the answer cached, it asks a root server which servers handle `.com`, asks those which servers handle `example.com`, and asks those for the record. The record types you'll use most: `A` and `AAAA` (IPv4 and IPv6 addresses), `CNAME` (an alias for another name), `MX` (mail servers), `TXT` (free text, used for verification and email security), `NS` (which servers are authoritative for a zone).

## Putting it together: what happens when you fetch a web page

`curl -v http://server/`:

```text
*   Trying 172.24.0.2:80...
* Connected to server (172.24.0.2) port 80 (#0)
> GET / HTTP/1.1
> Host: server
> User-Agent: curl/7.88.1
> Accept: */*
>
< HTTP/1.1 200 OK
< Server: nginx/1.22.1
< Content-Type: text/html
< Content-Length: 615
```

1. **DNS:** curl resolves `server` to `172.24.0.2`.
2. **Routing:** `172.24.0.2` is in the local /16, so the packet goes straight out of `eth0`.
3. **ARP:** the client finds the server's MAC address (or uses the cached one).
4. **TCP:** the three-way handshake to port 80 ("Connected to server").
5. **HTTP:** lines starting `>` are the request, lines starting `<` are the response. `200 OK` means success.
6. For `https://`, a **TLS handshake** happens between steps 4 and 5 to agree keys and check the server's certificate. [Networking](networking.md#tls) covers it.

That sequence is the answer to the classic interview question "what happens when you type a URL into a browser?". The [networking page](networking.md) and [networking internals](../4-staff/networking-internals.md) add depth at every step.

## Try it yourself

```bash
cat > Dockerfile <<'DOCKER'
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    nmap netcat-openbsd mtr-tiny iperf3 iproute2 dnsutils iputils-ping \
    traceroute nginx-light openssh-server curl tcpdump
DOCKER
docker build -t nettest .
docker network create nettest
docker run -d --rm --name server --network nettest nettest \
  sh -c "mkdir -p /run/sshd && /usr/sbin/sshd && nginx && iperf3 -s"
docker run -it --rm --name client --network nettest \
  --cap-add NET_ADMIN --cap-add NET_RAW nettest bash
```

Clean up afterwards with `docker rm -f server client` and `docker network rm nettest`. Your addresses will differ from the ones on this page.

## Exercises

1. How many addresses are in `10.0.0.0/22`, and what are the first and last usable host addresses?

   <details>
   <summary>Solution</summary>

   32 - 22 = 10 host bits, so 2^10 = 1,024 addresses: 10.0.0.0 to 10.0.3.255. The first usable is 10.0.0.1 and the last is 10.0.3.254 (10.0.0.0 is the network address and 10.0.3.255 the broadcast). Check with `python3 -c 'import ipaddress as i; n=i.ip_network("10.0.0.0/22"); h=list(n.hosts()); print(n.num_addresses, h[0], h[-1])'`.

   </details>

2. Split `10.50.0.0/16` into subnets for three availability zones, each with a public and a private subnet, giving the private ones room for about 4,000 hosts.

   <details>
   <summary>Solution</summary>

   Private subnets as /20 (4,096 addresses): `10.50.0.0/20`, `10.50.16.0/20`, `10.50.32.0/20`. Public subnets can be smaller, say /24: `10.50.48.0/24`, `10.50.49.0/24`, `10.50.50.0/24`. That leaves most of the /16 free for later. There are other right answers; what matters is no overlaps and room to grow.

   </details>

3. Is `172.32.0.5` a private address? What about `192.168.300.1`?

   <details>
   <summary>Solution</summary>

   `172.32.0.5` is public: the private range `172.16.0.0/12` ends at 172.31.255.255. `192.168.300.1` isn't a valid address at all, because an octet can't exceed 255.

   </details>

4. On your machine, find your IP address, your default gateway, and which program is listening on port 22.

   <details>
   <summary>Solution</summary>

   `ip -br addr` for the address, `ip route` and look for `default via` for the gateway, and `sudo ss -tlnp | grep ':22 '` for the listener (root is needed to see other users' processes).

   </details>

5. A colleague can `ping` a database server but their app gets "connection refused" on port 5432. Then a second colleague gets "connection timed out" to the same port from another subnet. What does each error tell you?

   <details>
   <summary>Solution</summary>

   "Refused" means packets reach the server and it actively rejects the connection: PostgreSQL isn't running, or is listening only on `127.0.0.1` (check `listen_addresses` and `ss -tlnp` on the server). "Timed out" from another subnet means packets get no answer: a firewall or security group drops them, or there's no route back. Look at the firewall rules for that subnet first.

   </details>

6. In the tcpdump output above, which line carries the HTTP response, and how big is it?

   <details>
   <summary>Solution</summary>

   Line 6, from `172.24.0.2.80` to the client, with flags `P.` and `length 853`: 853 bytes of HTTP headers and the 615-byte default nginx page.

   </details>

## Checkpoint: you can now

- Explain MAC addresses, IP addresses and ports, and which layer each belongs to.
- Do CIDR arithmetic and split a network into subnets.
- Read `ip addr`, `ip route`, `ip neigh` and `ss -tlnp`.
- Describe the TCP handshake from a packet capture, and tell "refused" from "timed out".
- Explain what DNS does and walk through fetching a web page step by step.

**Next:** [networking](networking.md) for DNS, TLS, HTTP and load balancers in depth.
