# Tier 2: Intermediate

Containers, Kubernetes, infrastructure as code, CI/CD, observability, SLOs and incident response. Most of the tools here are Linux and networking with a new interface: a container is a process with namespaces and cgroups, a Kubernetes Service is iptables/IPVS (or eBPF) rules plus DNS, and "the pod can't reach the database" is usually a routing or DNS problem.

The second half (observability, SLOs, incidents) is what makes it SRE rather than "ops with Kubernetes". Tool roadmaps tend to stop at "install Prometheus". Interviews ask how you'd decide what to alert on, what 99.9% means in minutes, and what you do in the first five minutes of a Sev1.

**Time:** about 16-18 weeks part-time.

Each topic here has a staff-level deep dive in the [staff depth tier](../4-staff/README.md), for later.

## Learning goals

- Explain images, layers, namespaces, cgroups and resource limits.
- Deploy to Kubernetes and debug CrashLoopBackOff, OOMKilled, Pending pods, a Service with no endpoints and a broken Ingress or Gateway.
- Manage infrastructure with Terraform (or OpenTofu) and understand state, locking and drift.
- Build a pipeline that tests, deploys and can roll back.
- Instrument a service with metrics, logs and traces, and know which signal answers which question.
- Define user-facing SLIs and an SLO, work out the error budget, and write a multi-window burn-rate alert.
- Run an incident: roles, mitigation first, comms, a blameless postmortem.

## Reading list

| Page | What's in it |
|---|---|
| [Linux administration](linux-admin.md) | systemd services and hardening, journald, cron and timers, the boot chain, disks, LVM, RAID, SSH keys and tunnels |
| [Data structures and algorithms](algorithms.md) | Big-O, hash maps, sliding windows, heaps, binary search, graphs, intervals, LRU cache, with tested code |
| [Data stores](data-stores.md) | SQL from zero, indexes and query plans, ACID and isolation, MySQL vs PostgreSQL, replication, backups, caches |
| [Containers](containers.md) | what a container really is; Dockerfiles; debugging |
| [Kubernetes](kubernetes.md) | the objects you'll actually use, and how to debug them |
| [Kubernetes operations](kubernetes-ops.md) | first cluster, kubectl by object, RBAC, quotas, NetworkPolicy, Pod Security, Helm, Kustomize, operators, drains and upgrades |
| [Cloud services](cloud-services.md) | AWS, Google Cloud and Azure equivalence table; identity, networking, managed databases, quotas and cost compared |
| [Networking services and tools](networking-services-and-tools.md) | DHCP, NAT, VPNs and WireGuard, SPF/DKIM/DMARC, nc, nmap, mtr, iperf3 |
| [Security basics](security-basics.md) | OWASP Top 10, hashing and encryption, TLS and certificates, hardening, nftables, SELinux and AppArmor, secrets, CVEs |
| [IaC](iac.md) | Terraform from zero with real plan output; state, locking, drift, modules, plan in CI |
| [Configuration management](config-management.md) | Ansible from inventory to roles, handlers, Vault and rolling runs; Puppet, Chef and Salt compared |
| [CI/CD](cicd.md) | pipelines, rolling/blue-green/canary, rollback; the same pipeline in GitHub Actions, GitLab CI and Jenkins |
| [Prometheus hands-on](prometheus-hands-on.md) | run Prometheus against an instrumented app; real PromQL, recording rules and an alert from pending to firing |
| [Observability](observability.md) | golden signals, RED/USE, Prometheus and PromQL, cardinality, logs, traces, OpenTelemetry |
| [SLOs](slos.md) | SLIs, SLOs, error budgets, burn-rate alerting |
| [Incidents and on-call](incidents-and-oncall.md) | roles, severity, mitigation, comms, postmortems, sustainable on-call |

Outside reading: the [SRE book](https://sre.google/sre-book/table-of-contents/) chapters 3-6 and 10-11 (risk, SLOs, toil, monitoring, alerting, on-call) and the [SRE Workbook](https://sre.google/workbook/table-of-contents/) chapters 2, 4 and 5 (implementing SLOs, monitoring, alerting on SLOs). Both are free. For Kubernetes depth, [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way). For question practice, [devops-exercises](https://github.com/bregman-arie/devops-exercises).

## Labs

Your own project:

1. Containerise the beginner-tier app.
2. Deploy it to [kind](https://kind.sigs.k8s.io/) or [k3s](https://k3s.io/) with resource requests and limits, a Service, an Ingress or Gateway, and readiness and liveness probes.
3. Break it three ways: a bad probe path, a typo in the Service selector, a memory limit low enough to OOM. Write a short runbook entry for each.
4. Recreate the cloud side (a VM or managed cluster, a network, a database) with Terraform. Destroy it and bring it back.
5. Add a GitHub Actions (or GitLab CI) pipeline: lint, test, build, push, deploy. Make a bad release and roll it back.
6. Add Prometheus, Grafana and an OpenTelemetry Collector.
7. Pick a critical user journey (for example "create a note" or "make a payment"). Define an availability SLI and a latency SLI for it, and a 30-day SLO.
8. Write a multi-window burn-rate alert. Don't page on CPU.
9. Build one dashboard that shows user impact first and resource usage second.
10. Run a game day: someone else breaks the app; you get paged, mitigate, and write a postmortem with owned action items.
11. Optional: move deploys to GitOps with Argo CD or Flux. Add a synthetic check from outside the cluster.

From the [break-and-fix labs](../../labs/README.md):

| Lab | Practises |
|---|---|
| [01 DNS failure](../../labs/01-dns-failure/) | CoreDNS, `ndots`, debugging from inside a pod |
| [03 Memory leak and OOMKill](../../labs/03-memory-leak-oomkill/) | exit 137, limits, leak vs undersized limit |
| [04 CrashLoopBackOff](../../labs/04-crashloopbackoff/) | `logs --previous`, two bugs where one hides the other |
| [06 Bad deploy and rollback](../../labs/06-bad-deploy-rollback/) | a release that passes its probe and fails every request |
| [07 Noisy alert and SLO burn](../../labs/07-slo-burn-alerting/) | replacing a noisy alert with a burn-rate alert |
| [14 Ansible idempotency](../../labs/14-ansible-idempotency/) | a playbook that restarts nginx every run; modules and handlers |

## Self-checks

- Debug a crashlooping app someone else wrote (swap broken manifests with a friend, or use a broken-cluster exercise).

  <details>
  <summary>What good looks like</summary>

  You start from `kubectl describe` (Last State, exit code, Events) and `logs --previous`, separate "the app exits by itself" from "something kills it" (OOM, liveness probe), and fix the manifest rather than patching live. [Lab 04](../../labs/04-crashloopbackoff/) and [lab 03](../../labs/03-memory-leak-oomkill/) are ready-made versions of this.

  </details>

- A pod has been `Pending` for ten minutes. Walk through it.

  <details>
  <summary>What good looks like</summary>

  `kubectl describe pod` and read the Events: `FailedScheduling` with insufficient CPU or memory (requests bigger than any node has free), untolerated taints, node affinity or topology spread that nothing matches, or a PVC that isn't bound (check the StorageClass and `kubectl get pvc`). If there are no events at all, check the scheduler is running and that the pod isn't waiting on a quota or admission webhook. The fix depends on which: smaller requests, more nodes (or the cluster autoscaler), a toleration, or fixing the storage.

  </details>

- Apply and destroy a Terraform stack safely, and explain what happens if someone changes a resource by hand.

  <details>
  <summary>What good looks like</summary>

  Remote state with locking, `plan` reviewed before every `apply`, and `destroy` on a throwaway workspace. If someone changes a resource by hand, the next `plan` shows drift and would revert it. You either import or codify the change, or let Terraform put it back, but you decide on purpose instead of finding out during the next apply.

  </details>

- Show a pipeline that deploys and rolls back.

  <details>
  <summary>What good looks like</summary>

  A pipeline that builds an immutable, versioned artifact, deploys it, checks health automatically after deploying, and can redeploy the previous version with one action. Show the rollback actually happening, not only the button. [Lab 06](../../labs/06-bad-deploy-rollback/) covers the Kubernetes side.

  </details>

- Show someone an SLO, a burn-rate alert, a dashboard tied to a user journey, and one written postmortem for a failure you caused on purpose. Explain why each alert would wake someone up and what they'd do.

  <details>
  <summary>What good looks like</summary>

  The SLI is measured where users feel it (load balancer or client, not a host metric), the SLO has a window and a target you can justify, and the alert uses two windows so it pages fast on big burns and stops soon after recovery (see [lab 07](../../labs/07-slo-burn-alerting/)). The dashboard starts with the SLI and budget, then the golden signals, then resources. The postmortem is blameless, has a timeline, impact in user terms, and action items with owners and dates.

  </details>

## You're ready for the advanced tier when

- You can take a broken Kubernetes app (crashloop, OOM, no endpoints, Pending) and fix it from `kubectl` output alone, explaining each step.
- You can work out the error budget for any SLO in your head and explain what a burn rate of 14.4 means.
- You've written a Terraform module and a pipeline that someone else could reuse.
- You've run, or played every role in, a simulated incident and written the postmortem.
- You've finished labs 01, 03, 04, 06 and 07.

A note on scope: Kubernetes comes up a lot outside Google, in Microsoft, Visa, GitLab, Elastic, Salesforce Dublin and Mastercard reports (see the [comparison table](../../companies/README.md)). But Google SRE-SE and some Apple teams didn't ask it at all; one Apple candidate wrote "No IaC or K8s questions... the whole process can be completely different from team to team" ([Blind](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp)). Interviews test production troubleshooting, not CKA trivia.
