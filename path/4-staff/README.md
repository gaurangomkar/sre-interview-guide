# Tier 4: Staff depth

The [advanced tier](../3-advanced/README.md) teaches staff-level judgement: design with numbers, reliability strategy, influence. This tier is the technical depth behind it. Staff interviews keep asking "and how does that work underneath?" until they find the edge of what you know: what the kernel does when a container hits its CPU limit, why a 5-second DNS delay appears only in Kubernetes, what happens to the cluster when etcd's disk is slow, why retries turned a blip into a day-long outage.

Each page has the same parts: how it works underneath, debug commands with what to look for, failure scenarios, staff-level interview questions with worked answers, and links to primary sources. Facts were checked against kernel docs, RFCs, project docs, papers and public postmortems; see [SOURCES.md](../../SOURCES.md#technical-sources-for-the-staff-tier).

**Time:** pick the pages for your target role. Each one is a week or two of part-time study if you run the commands as you go.

## Pages

In priority order: the first three come up in almost every staff SRE loop.

| Page | What's in it |
|---|---|
| [Linux internals](linux-internals.md) | process lifecycle, CFS/EEVDF, cgroups v2 throttling and memory, PSI, namespaces, virtual memory, reclaim (kswapd and direct), NUMA, THP, page cache and writeback, OOM killer, I/O stack, io_uring, softirqs, D state, perf, eBPF, the USE method |
| [Networking internals](networking-internals.md) | TCP states, listen queues, retransmits, CUBIC and BBR, TIME_WAIT, ephemeral ports and NAT limits, idle timeouts, conntrack, MTU and PMTUD black holes, DNS and `ndots`, TLS cost, L4/L7 load balancing, SO_REUSEPORT, anycast and BGP, the kernel packet path, XDP |
| [Kubernetes internals](kubernetes-internals.md) | API server, APF and watch cache, etcd (Raft, compaction, limits), controllers, scheduler, kubelet and CRI/CNI/CSI, kube-proxy modes, QoS and cgroups, eviction, control-plane failures, graceful termination and the endpoint race, topology spread and autoscaling, upgrades and version skew, scaling limits |
| [Distributed systems at scale](distributed-systems-at-scale.md) | consensus and quorum math, tail latency and hedging, retry budgets, load shedding, metastable failures, time, leases and fencing, exactly-once and the outbox, partitioning and hot keys, backpressure, cells and shuffle sharding, staff-level NALSD |
| [Observability at scale](observability-at-scale.md) | cardinality, Prometheus TSDB internals, remote write and its queues, sizing, native histograms and exemplars, trace sampling, the OTel Collector, logs at scale, alerting at scale |
| [Capacity planning math](capacity-planning-math.md) | Little's law, utilisation and queueing, Erlang C, the Universal Scalability Law, N+2 and zone headroom, connection pools, HPA maths, bin packing, forecasting |
| [Container runtime internals](container-runtime-internals.md) | kubelet → containerd → shim → runc, overlayfs and copy-up, PID 1 and signals, capabilities, seccomp, user namespaces, runc escapes, logs and working set, image pulls and lazy pulling |
| [CI/CD and progressive delivery](progressive-delivery.md) | staged rollouts and bake time, canary statistics, automated rollback, feature flags, config as a deploy, rollout mechanics, DORA metrics, postmortems from global pushes |
| [IaC at scale](iac-at-scale.md) | state and locking, splitting and blast radius, module versioning, `moved`/`import`/`removed`, testing, policy as code, GitOps, drift, pipeline credentials |
| [Chaos engineering at scale](chaos-engineering.md) | steady-state hypotheses, how fault injection works, choosing experiments, zone and region evacuation, gray failure, blast radius and stop conditions, running a programme |
| [Databases and storage](databases-and-storage.md) | WAL and durability, replication and lag, failover and split brain, backups and PITR, vacuum and wraparound, pooling, online schema changes |
| [Queues and streaming](queues-and-streaming.md) | queues vs logs, delivery guarantees, Kafka partitions, ISR, acks and consumer groups, rebalancing, Redis Streams, RabbitMQ, SQS, lag alerting, poison messages, the outbox |
| [Security and supply chain](security-and-supply-chain.md) | identity and least privilege, secrets, workload identity and mTLS, network segmentation, audit logs, SBOM, SLSA provenance and signing, CI/CD attacks, vulnerability triage |
| [Cloud internals and multi-region](cloud-and-multi-region.md) | regions and zones, control vs data plane, static stability, global services, DNS and anycast failover, multi-region patterns, cells, AWS and Google Cloud outage write-ups |
| [Incident leadership at org scale](incident-leadership.md) | incident command and roles, severity, cadence and communication, postmortem programmes, reliability reviews, incident metrics |

Interview practice for this tier: [the staff SRE loop](../../interview/staff-loop.md), with what's been reported from staff loops and worked example answers.

## Labs

The repo's [break-and-fix labs](../../labs/README.md) 08-13 are built for this tier: CPU throttling, memory pressure, etcd out of space, a retry storm, a TSDB cardinality explosion and Kafka consumer lag. They run in docker compose and each has a test script. The exercises below need a Linux VM instead.

You need a Linux VM (not a container) where you have root. A small cloud VM or a local VM works.

1. Run a CPU-bound process in a cgroup with `cpu.max` set to half a CPU. Watch `cpu.stat` throttling counters and `cpu.pressure`, then raise the limit and compare.
2. Set `memory.high` below a process's working set and watch it slow down; then set `memory.max` and watch `memory.events` count the OOM kill.
3. Use `tc netem` to add 100 ms latency and 2% loss on an interface, then watch `ss -ti` and `nstat` for retransmits while you download a file.
4. In a kind or minikube cluster, run `dig` from a pod against an external name and count the queries in `tcpdump`. Then add a trailing dot and compare.
5. Take a flame graph of a busy process with `perf` and find the hottest function.
6. Run Prometheus against a small app, add a label with unbounded values, and watch `prometheus_tsdb_head_series` and `/api/v1/status/tsdb` change.
7. Load test a service with an open-loop tool at increasing rates and plot p99 against utilisation. Find the knee.

## Self-checks

- Explain, without notes, what happens from `kubectl apply` of a Deployment to the process running, down to the syscalls runc makes.

  <details>
  <summary>What good looks like</summary>

  API server admission and etcd write, controllers creating the ReplicaSet and Pods, the scheduler binding, the kubelet calling CRI, the sandbox and CNI, image pull into snapshots, the OCI bundle, the shim and runc creating namespaces (`clone`/`unshare`), cgroup setup, seccomp, `pivot_root` and `execve`. Then readiness, EndpointSlices and kube-proxy or eBPF rules. See [Kubernetes internals](kubernetes-internals.md) and [container runtime internals](container-runtime-internals.md).

  </details>

- Debug a service with high p99 but normal CPU usage, out loud, for 20 minutes, with someone asking "what next?".

  <details>
  <summary>What good looks like</summary>

  You check CPU throttling and PSI before believing "normal CPU", look at run queue and steal, then network (retransmits, conntrack drops, DNS), then dependencies and queues. Each step has a command and a reason, and you mitigate before you've found the root cause. See [Linux internals](linux-internals.md) and [networking internals](networking-internals.md).

  </details>

- Work out quorum, headroom and retry amplification for a design on a whiteboard, without a calculator.

  <details>
  <summary>What good looks like</summary>

  Quorum of 5 is 3 and survives 2 failures; three zones at peak can use at most two-thirds of their safe capacity; three layers with 3 attempts each is 27× at the bottom. You explain what each number means for the design. See [distributed systems at scale](distributed-systems-at-scale.md) and [capacity planning math](capacity-planning-math.md).

  </details>

## You're ready for staff loops when

- You can answer the interview questions on the first three pages out loud, and handle two follow-ups on each.
- You've run every lab above and can describe what you saw.
- You can tell the story of at least three public postmortems from this tier (what triggered it, what kept it going, what fixed it, what changed) and relate them to systems you've worked on.
- You've practised the [staff loop](../../interview/staff-loop.md) examples with your own stories, including a presentation.
