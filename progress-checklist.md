# Progress checklist

Copy this file into your own fork or notes and tick things off as you go. A box only gets ticked when you can do the thing without notes, out loud, to someone else. "I read about it" doesn't count.

Each tier ends with self-checks and a "you're ready when" bar. The answers are folded under each question in the tier pages, so test yourself before you open them.

## Tier 1: Beginner

**Linux and shell**

- [ ] Navigate the filesystem and build pipelines without looking things up ([the shell and the filesystem](path/1-beginner/linux-command-line.md))
- [ ] Set up a shared group directory with setgid, and grant one narrow sudo rule with `visudo` ([users, permissions and packages](path/1-beginner/linux-users-permissions-packages.md))
- [ ] Answer three questions about an access log with grep, sed and awk one-liners ([text processing](path/1-beginner/text-processing.md))
- [ ] Explain load average, and why it can be high with idle CPUs
- [ ] Explain inodes, hard links and symlinks, and what happens when a file is deleted while open
- [ ] Find what's using a port, a file or a directory (`ss`, `lsof`, `fuser`)
- [ ] Run the [60-second checklist](interview/cheatsheets/linux-60-seconds.md) on a loaded box and say what each command told you
- [ ] Read `lscpu`, `free`, `lsblk` and `vmstat`, say whether you're in a VM, and explain steal time ([hardware and virtualisation](path/1-beginner/hardware-and-virtualisation.md))
- [ ] Write a Bash script with `set -euo pipefail`, a `trap` and quoted variables, and explain each
- [ ] [Lab 02: disk full and inodes](labs/02-disk-full-inodes/)

**Networking**

- [ ] Split a /16 into subnets for three zones and read `ip route` output ([networking from zero](path/1-beginner/networking-from-zero.md))
- [ ] Walk through "what happens when you type a URL" with a failure mode at each step
- [ ] Use `dig`, `curl -v`, `ss`, `tcpdump` and `openssl s_client` to answer a specific question each
- [ ] Explain the TCP handshake, `TIME_WAIT` and what a reset means
- [ ] [Lab 01: DNS failure](labs/01-dns-failure/)
- [ ] [Lab 05: TLS certificate expiry](labs/05-tls-cert-expiry/)
- [ ] Explain DHCP, NAT port exhaustion, a VPN MTU black hole and SPF/DKIM/DMARC ([networking services and tools](path/2-intermediate/networking-services-and-tools.md))
- [ ] Use `nc`, `nmap`, `mtr` and `iperf3`, and say how each can mislead you

**Git and programming**

- [ ] Rebase a branch, resolve a conflict, and explain rebase vs merge
- [ ] Write a Python log parser with tests that streams a large file
- [ ] Call an HTTP API with timeouts and retries in Python
- [ ] Recover lost commits with `reflog` and find a bad commit with `git bisect run` ([Git](path/1-beginner/git.md))
- [ ] Build the tested log CLI on [Python from zero](path/1-beginner/python-from-zero.md)
- [ ] Code each pattern on [data structures and algorithms](path/2-intermediate/algorithms.md) from memory and state its Big-O

**Cloud and monitoring basics**

- [ ] Build a VPC with public and private subnets, a VM and an IAM role in one cloud, then tear it down
- [ ] Explain symptoms vs causes, and why you wouldn't page on CPU
- [ ] Write a black-box uptime check that exits non-zero on failure

**Tier project**

- [ ] A small app behind Nginx with TLS, on a VM you control, with an uptime check and node_exporter

- [ ] **Beginner self-checks passed and "ready when" bar met** ([questions](path/1-beginner/README.md))

## Tier 2: Intermediate

**Linux administration**

- [ ] Write and harden a systemd service, and read why it failed in the journal ([Linux administration](path/2-intermediate/linux-admin.md))
- [ ] Add a disk with LVM, mount it safely from fstab and grow it online
- [ ] Reach a host through a jump host with SSH keys only, and open a local tunnel to a private service

**Data stores**

- [ ] Write joins and aggregates, read an `EXPLAIN ANALYZE` plan and fix it with the right index ([data stores](path/2-intermediate/data-stores.md))
- [ ] Reproduce a lost update in two sessions and fix it three ways
- [ ] Explain replication lag, cache-aside and a cache stampede

**Containers, Kubernetes, IaC, CI/CD**

- [ ] Explain what a container is in terms of namespaces and cgroups
- [ ] Write a small, multi-stage Dockerfile that runs as non-root
- [ ] Deploy to Kubernetes with requests, limits, probes, a Service and an Ingress or Gateway
- [ ] Write least-privilege RBAC for a CI deployer and prove it with `kubectl auth can-i` ([Kubernetes operations](path/2-intermediate/kubernetes-ops.md))
- [ ] Package one app with Helm and with Kustomize, and roll back each
- [ ] Talk through ten of the [Kubernetes scenarios](interview/kubernetes-scenarios.md) in under 10 minutes each
- [ ] Translate a small architecture between AWS, Google Cloud and Azure, including how workloads get credentials ([cloud services](path/2-intermediate/cloud-services.md))
- [ ] Explain why a pod is `Pending`, and read EndpointSlices for a Service
- [ ] Debug a broken Service selector, a bad probe and an OOMKill from `kubectl` output alone
- [ ] Create, destroy and recreate infrastructure with Terraform; explain state and drift
- [ ] Write an idempotent Ansible role with a template and a handler, and prove the second run changes nothing ([config management](path/2-intermediate/config-management.md))
- [ ] [Lab 14: Ansible idempotency](labs/14-ansible-idempotency/)
- [ ] Build a pipeline that tests, builds, deploys and rolls back
- [ ] Write the same pipeline in GitHub Actions and in GitLab CI or Jenkins ([CI/CD](path/2-intermediate/cicd.md))
- [ ] Harden a server: SSH, nftables default deny, automatic updates; read a certificate with `openssl` ([security basics](path/2-intermediate/security-basics.md))
- [ ] Explain hashing versus encryption, how to store passwords, and what to do in the first hour after a leaked key
- [ ] [Lab 03: memory leak and OOMKill](labs/03-memory-leak-oomkill/)
- [ ] [Lab 04: CrashLoopBackOff](labs/04-crashloopbackoff/)
- [ ] [Lab 06: bad deploy and rollback](labs/06-bad-deploy-rollback/)

**Observability, SLOs, incidents**

- [ ] Name the four golden signals, RED and USE, and when you'd use each
- [ ] Run the [Prometheus hands-on](path/2-intermediate/prometheus-hands-on.md) stack and write PromQL for error rate and p99 latency from a histogram
- [ ] Explain why a stopped target makes a `rate()`-based alert resolve, and add the alert that catches it
- [ ] Explain cardinality and how one label can take down a metrics system
- [ ] Define an availability SLI and a latency SLI for a user journey, and a 30-day SLO
- [ ] Compute an error budget in minutes and requests, and a burn rate ([cheat sheet](interview/cheatsheets/error-budget-math.md)), and do the [SLO exercises](path/2-intermediate/slos.md#exercises)
- [ ] Write a multi-window, multi-burn-rate alert and explain the numbers 14.4 and 6
- [ ] Run a game day as incident commander, and write a blameless postmortem with owned actions
- [ ] Do the [incident exercises](path/2-intermediate/incidents-and-oncall.md#exercises), including a status update from the template
- [ ] [Lab 07: noisy alert and SLO burn](labs/07-slo-burn-alerting/)

- [ ] **Intermediate self-checks passed and "ready when" bar met** ([questions](path/2-intermediate/README.md))

## Tier 3: Advanced and staff

**Distributed systems and NALSD**

- [ ] Explain why retries need backoff and jitter, and show a retry storm
- [ ] Work the [numbers to reason with](path/3-advanced/distributed-systems.md#numbers-to-reason-with): retry amplification, Little's law, queue growth and timeout budgets
- [ ] Add an idempotency key to a "create" endpoint
- [ ] Explain quorum reads and writes, and what consistency you get from them
- [ ] Explain how a cascading failure starts and three ways to stop one
- [ ] Do the [NALSD walkthroughs](interview/nalsd-walkthroughs.md) 1-3 on paper before reading them
- [ ] Do walkthroughs 6-8 cold, then compare with the model answers
- [ ] Review two [public postmortems](path/3-advanced/postmortems-to-study.md) in writing
- [ ] Retell one outage from each section of the [outage index](interview/outage-index.md) in two minutes

**Strategy and leadership**

- [ ] Write an error-budget policy someone outside SRE would sign
- [ ] Compute composite availability for a service with three serial dependencies
- [ ] Write a one-page capacity plan with a forecast, headroom and a peak
- [ ] Design a chaos experiment with a hypothesis, blast radius and abort condition
- [ ] Measure toil for two weeks and automate the biggest piece
- [ ] Write a "safe autonomy" note for an automated remediation tool
- [ ] Act as incident commander in a game day while someone else debugs
- [ ] Tell an influence-without-authority story and survive three follow-ups ([leadership and behavioural](path/3-advanced/leadership-and-behavioural.md))

- [ ] **Advanced self-checks passed and "ready when" bar met** ([questions](path/3-advanced/README.md))

## Tier 4: Staff depth

**Linux, networking and Kubernetes internals**

- [ ] Explain CPU throttling under `cpu.max` with numbers, and show it in `cpu.stat` ([Linux internals](path/4-staff/linux-internals.md))
- [ ] Explain the difference between `memory.high` and `memory.max`, and read PSI
- [ ] Take a flame graph with `perf` and use two bcc or bpftrace tools on a live problem
- [ ] Walk through the TCP states, the two listen queues and where `TIME_WAIT` comes from ([networking internals](path/4-staff/networking-internals.md))
- [ ] Explain the Kubernetes `ndots:5` DNS behaviour and the conntrack 5-second delay
- [ ] Explain what happens when etcd's disk is slow, and when etcd hits its quota ([Kubernetes internals](path/4-staff/kubernetes-internals.md))
- [ ] Explain how requests and limits become cgroup settings, and who gets evicted first

**Systems at scale**

- [ ] Work out quorum sizes, retry amplification and zone headroom on a whiteboard ([distributed systems at scale](path/4-staff/distributed-systems-at-scale.md), [capacity math](path/4-staff/capacity-planning-math.md))
- [ ] Explain a metastable failure with a real postmortem, and how you'd get out of one
- [ ] Find the highest-cardinality metric in a Prometheus server and size its storage ([observability at scale](path/4-staff/observability-at-scale.md))
- [ ] Trace a container start from the kubelet to `execve` ([container runtime internals](path/4-staff/container-runtime-internals.md))
- [ ] Design a staged rollout that covers config and flags, not just code ([progressive delivery](path/4-staff/progressive-delivery.md))
- [ ] Explain how you'd split Terraform state for 50 teams ([IaC at scale](path/4-staff/iac-at-scale.md))
- [ ] Plan a chaos programme's first 90 days ([chaos engineering](path/4-staff/chaos-engineering.md))

**Data, security, cloud and incidents**

- [ ] Explain RPO and RTO for a PostgreSQL setup, and how to prevent split brain on failover ([databases and storage](path/4-staff/databases-and-storage.md))
- [ ] Explain transaction ID wraparound and how you'd alert on it before writes stop
- [ ] Explain Kafka partitions, ISR, `acks=all` with `min.insync.replicas`, and what to alert on for consumer lag ([queues and streaming](path/4-staff/queues-and-streaming.md))
- [ ] Explain SLSA provenance and keyless signing, and how you'd pin CI actions ([security and supply chain](path/4-staff/security-and-supply-chain.md))
- [ ] Explain control plane vs data plane and audit a failover runbook for control-plane calls ([cloud and multi-region](path/4-staff/cloud-and-multi-region.md))
- [ ] Tell the story of the AWS October 2025 DynamoDB outage and what it teaches about automation races
- [ ] Run the first five minutes of a messy major incident as IC, out loud ([incident leadership](path/4-staff/incident-leadership.md))
- [ ] Design severity levels and a postmortem programme for a 1,000-engineer org
- [ ] Run labs 08-13 and explain each root cause ([labs](labs/README.md))

- [ ] **Staff depth self-checks passed and "ready when" bar met** ([questions](path/4-staff/README.md))

## Interview track

**Preparation**

- [ ] Confirmed which track you're interviewing for, and the rounds, in writing from the recruiter
- [ ] Read your target [company pages](companies/README.md) and noted how good their evidence is
- [ ] Imported the [flashcards](interview/flashcards/README.md) into Anki and cleared every `easy` and `medium` card twice
- [ ] Six STAR stories written from the [bank](interview/star-bank.md), each with a number in the result
- [ ] All 17 [troubleshooting scenarios](interview/troubleshooting-scenarios.md) talked through out loud
- [ ] For staff roles: the [staff loop](interview/staff-loop.md) examples practised with your own stories, including a presentation
- [ ] Solved all nine [coding problems](interview/coding-solutions.md) yourself, with tests, before reading the walk-throughs
- [ ] Picked three [questions to ask](interview/questions-to-ask.md) for each interviewer type

**Mocks** (record the score for each, from the [rubrics](interview/mocks.md))

| Date | Round | Interviewer | Lowest-scoring row | What to practise next |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |
| | | | | |

- [ ] Four mocks done, with at least two different interviewers
- [ ] No row scored 1 in the last two mocks

## Google SRE track

Follow the [42-day plan](interview/google/study-plan.md). Tick each gate only when you passed it with someone else as the interviewer, or on a recording you scored honestly.

**Gates**

- [ ] Gate 1: 8 of 10 on the [deep-dive quiz](interview/google/linux-deep-dives.md#quiz), and two random deep dives answered two layers deep
- [ ] Gate 2: [troubleshooting round](interview/google/mock-loop.md#round-3-troubleshooting) with mitigation inside 20 minutes and 3+ on every rubric row
- [ ] Gate 3: [NALSD round](interview/google/mock-loop.md#round-4-nalsd) on an unseen problem, costed and surviving a datacenter loss
- [ ] Gate 4: [coding round](interview/google/mock-loop.md#round-2-coding) with working code in 35 minutes and one follow-up done
- [ ] Gate 5: [Googleyness round](interview/google/mock-loop.md#round-5-googleyness-and-leadership) with six different stories, all 3+

**Practice**

- [ ] All six [NALSD problems](interview/google/nalsd.md) worked stage by stage before opening each answer
- [ ] All five [branching troubleshooting scenarios](interview/google/troubleshooting.md) scored with the rubric
- [ ] All nine [deep dives](interview/google/linux-deep-dives.md) given out loud as two-minute answers, with the "Prove it" commands run
- [ ] All seven [Google coding problems](interview/google/coding.md) solved in a plain editor, with tests
- [ ] Eight stories in the [story bank template](interview/google/googleyness.md#story-bank-template), two per attribute
- [ ] [Lab 15](labs/15-fd-exhaustion/), [lab 16](labs/16-pid-exhaustion/) and [lab 17](labs/17-resolver-failure/) solved without opening the hints
- [ ] The `google` [flashcards](interview/flashcards/README.md) cleared twice

**Mock loops** (from the [Google mock loop](interview/google/mock-loop.md))

- [ ] Two full loops with two different interviewers, each written up as committee feedback
- [ ] "Hire" or better on every round of the second loop
