# Networking track: zero to staff

From "what is an IP address?" to the kernel's packet path, conntrack and load balancing at staff interview depth. Networking is the subject people moving into SRE most often say they're missing, and it's tested in almost every systems loop.

**Total time:** roughly 2-3 months part-time from zero; 3-4 weeks for steps 9-12 if you already debug networks at work.
**You need:** a Linux machine with Docker; kind for the Kubernetes lab.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [The shell and the filesystem](../path/1-beginner/linux-command-line.md) | 1 | 6-10 h |
| 2 | [Networking from zero](../path/1-beginner/networking-from-zero.md) | 1 | 8-10 h |
| 3 | [Networking: DNS, TCP, TLS, HTTP, load balancers](../path/1-beginner/networking.md) | 1 | 10-15 h |
| 4 | [Lab 01: DNS failure](../labs/01-dns-failure/README.md) and [lab 05: TLS certificate expiry](../labs/05-tls-cert-expiry/README.md) | 1-2 | 2 h |
| 5 | [Networking services and tools: DHCP, NAT, VPNs, email auth, nmap, mtr, iperf3](../path/2-intermediate/networking-services-and-tools.md) | 2 | 6-8 h |
| 6 | [SSH keys, config and tunnels](../path/2-intermediate/linux-admin.md#ssh) and [nftables in security basics](../path/2-intermediate/security-basics.md) | 2 | 4-6 h |
| 7 | [Cloud services: networking compared](../path/2-intermediate/cloud-services.md) and [Kubernetes operations: Services and NetworkPolicy](../path/2-intermediate/kubernetes-ops.md) | 2 | 6-8 h |
| 8 | [The networking interview round](../interview/rounds/networking.md) | 2-3 | 4-6 h |
| 9 | [Service mesh and platform engineering](../path/3-advanced/service-mesh-and-platform-engineering.md) | 3 | 6-8 h |
| 10 | [Networking internals](../path/4-staff/networking-internals.md) | 4 | 20-30 h |
| 11 | [Lab 11: retry storm](../labs/11-retry-storm/README.md) | 4 | 1 h |
| 12 | [Cloud and multi-region: DNS and anycast failover](../path/4-staff/cloud-and-multi-region.md) | 4 | 6-8 h |
| Revision | [Troubleshooting scenarios](../interview/troubleshooting-scenarios.md) | all | ongoing |

## Step by step

### 1. The shell

- **Prerequisites:** none.
- **You'll learn:** enough command line to run network tools and read their output.
- **Checkpoint:** the checkpoint on that page.

### 2. Networking from zero

- **Prerequisites:** step 1.
- **You'll learn:** packets, layers, MAC and IP addresses, CIDR and subnetting, routing tables, ARP, ports, TCP and UDP, a TCP handshake in tcpdump, refused versus timed out, what DNS does.
- **Checkpoint:** you can split a /16 into subnets for three zones in your head, and narrate a tcpdump of an HTTP request line by line.

### 3. Networking

- **Prerequisites:** step 2.
- **You'll learn:** symptoms by layer, TCP states (TIME_WAIT, CLOSE_WAIT), DNS resolution in depth, TLS and certificate chains, HTTP status codes and who generates them, L4 and L7 load balancers.
- **Checkpoint:** you can answer "what happens when you type a URL?" for ten minutes, covering DNS, TCP, TLS, HTTP and the load balancer.

### 4. Labs 01 and 05

- **Prerequisites:** step 3 and Docker; kind for lab 01.
- **You'll practise:** DNS failing inside Kubernetes, and an expired certificate.
- **Checkpoint:** both `check.sh` scripts pass and you can explain each cause.

### 5. Networking services and tools

- **Prerequisites:** step 3.
- **You'll learn:** DHCP and its failures, NAT and port exhaustion, site-to-site and remote-access VPNs, WireGuard, SPF, DKIM and DMARC; nc, nmap, mtr, iperf3 and how not to misread them.
- **Checkpoint:** the page's six exercises, including reading real SPF and DMARC records.

### 6. SSH and firewalls

- **Prerequisites:** step 5.
- **You'll learn:** SSH keys, `ProxyJump`, local and remote tunnels; nftables rulesets.
- **Checkpoint:** reach a private database through a bastion with a local tunnel, on a host whose firewall allows only what it serves.

### 7. Cloud and Kubernetes networking

- **Prerequisites:** step 6, the [cloud track](cloud.md) to step 2 and the [Kubernetes track](kubernetes.md) to step 3.
- **You'll learn:** VPCs, subnets, route tables and security groups across providers; Services, EndpointSlices, Ingress and Gateway, NetworkPolicy.
- **Checkpoint:** you can explain every hop from a user to a pod behind a cloud load balancer, and where each can drop the packet.

### 8. The networking round

- **Prerequisites:** steps 1-7.
- **You'll practise:** the questions that keep coming up in real loops, with model answers.
- **Checkpoint:** a mock networking round with a friend, answering without notes.

### 9. Service mesh

- **Prerequisites:** step 7.
- **You'll learn:** mTLS, sidecar versus ambient versus eBPF data planes, Envoy response flags, how meshes fail; platform engineering.
- **Checkpoint:** diagnose a 503 from its Envoy response flag, and argue for or against a mesh from a stated requirement.

### 10. Networking internals

- **Prerequisites:** steps 1-9.
- **You'll learn:** the TCP state machine, listen queues, retransmits, CUBIC and BBR, conntrack, MTU and PMTUD, the DNS path in detail, TLS handshake cost, L4 and L7 load balancing, NAT and idle timeouts, anycast and BGP, the kernel packet path.
- **Checkpoint:** the page's failure scenarios and interview questions out loud, at staff depth.

### 11. Lab 11: retry storm

- **Prerequisites:** step 10.
- **You'll practise:** finding retry amplification and fixing it with budgets and deadlines.
- **Checkpoint:** `check.sh` passes, and you can explain metastable failure.

### 12. Global traffic

- **Prerequisites:** step 10.
- **You'll learn:** DNS-based and anycast failover, health checking at the edge, what happens to traffic during a regional failure.
- **Checkpoint:** design global traffic routing for a service in three regions and say how long failover takes and why.

## You've finished the track when

- You can do subnet arithmetic and read routing tables, packet captures and socket tables fluently.
- You can debug "it's slow" or "it times out" from DNS to TCP to TLS to HTTP with the right tool at each step.
- You can explain NAT, VPN, DHCP and email authentication failures you'd meet in production.
- You can explain what the kernel and load balancers do with a packet, at staff depth.
