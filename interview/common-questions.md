# Commonly reported questions

Questions that candidates have said they were actually asked, grouped by topic, each with where it came from and where this guide covers the answer. Everything here is self-reported by candidates, so wording is approximate, and a question showing up once doesn't mean a company always asks it. The full list of sources, and how well each one could be checked, is in [SOURCES.md](../SOURCES.md).

Where the guide didn't already cover a question, there's a short answer under it.

## Linux and operating systems

| Question | Reported by | Covered in |
|---|---|---|
| Parent and child processes; what a system call is | Google SRE-SE L4, India ([r/sre, Sep 2024](https://www.reddit.com/r/sre/comments/1fhki82/)) | [Linux](../path/1-beginner/linux.md) |
| About 30 rapid-fire questions on commands, signals, memory and processes in 45 minutes | Meta PE E4 ([r/leetcode, Sep 2025](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/)) | [Linux](../path/1-beginner/linux.md), [rapid-fire list](rounds/linux-troubleshooting.md) |
| What happens when you type a URL | Google SWE III (SRE), EMEA ([toptechtransition, Dec 2025](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)); Cloudflare ([Jointaro, Dec 2025](https://www.jointaro.com/interviews/companies/cloudflare/experiences/sre-engineer-san-francisco-california-december-10-2025-accepted-offer-positive-9bc458d3/)) | [Networking](../path/1-beginner/networking.md) |
| Linux command questions straight after a hands-on Kubernetes round | Cisco ThousandEyes senior PE ([Reliability Whisperer, 2025](https://reliabilitywhisperer.substack.com/p/05-2025cisco-thousandeyes-production)) | [Linux](../path/1-beginner/linux.md) |

## Live troubleshooting

| Question | Reported by | Covered in |
|---|---|---|
| Troubleshoot a 502 | Google SRE-SE L4 ([r/sre, Sep 2024](https://www.reddit.com/r/sre/comments/1fhki82/)) | [scenario 2](troubleshooting-scenarios.md#2-checkout-error-rate-jumped-right-after-a-deploy), [scenario 8](troubleshooting-scenarios.md#8-intermittent-timeouts-and-tls-handshake-failures) |
| Errors after a deploy, run as a simulated incident in a shared doc | Google, EMEA ([toptechtransition, Dec 2025](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)) | [scenario 2](troubleshooting-scenarios.md#2-checkout-error-rate-jumped-right-after-a-deploy), [lab 06](../labs/06-bad-deploy-rollback/) |
| Fix a pod in CrashLoopBackOff with shell access to a live cluster | Cisco ThousandEyes ([Reliability Whisperer, 2025](https://reliabilitywhisperer.substack.com/p/05-2025cisco-thousandeyes-production)) | [scenario 11](troubleshooting-scenarios.md#11-crashloopbackoff-exit-137-failed-liveness-service-with-no-endpoints), [lab 04](../labs/04-crashloopbackoff/) |
| One of three replicas is in CrashLoopBackOff | Zeta SRE 2 ([r/devops, Sep 2025](https://www.reddit.com/r/devops/comments/1nhlgn0/)) | see below |
| Live debugging of a broken Docker or Kubernetes setup, plus an architecture discussion and a basic script | DevOps loops generally ([r/devops, May 2025](https://www.reddit.com/r/devops/comments/1km7db7/)) | [labs](../labs/README.md) |
| Pods stuck in `ContainerCreating` for 5-20 minutes on a cluster of 5,000+ nodes (Calico, CSI); nodes healthy, image already pulled, kubelet logs clean. Asked for the debugging order, exact commands, five real root causes, and fixes other than "add more nodes" | senior SRE interview, self-reported on X ([@PrudhviNag32, Feb 2026](https://x.com/PrudhviNag32/status/2021789741675688099)) | see below |
| Apache returning both 400s and 500s | LinkedIn ([Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm)) | [scenario 13](troubleshooting-scenarios.md#13-apachenginx-returning-400s-and-500s-at-the-same-time) |

**One of three replicas crashlooping.** The interesting part is "only one". Same image and config, so look for what's different about that pod: its node (`kubectl get pods -o wide`; disk, memory pressure, a bad node), its volume (a PVC or a local path only it mounts), its identity (a StatefulSet ordinal that runs a migration or leader role), or timing (it started after a config change the others haven't picked up). `describe` and `logs --previous` on that pod, then compare with a healthy one.

**Pods stuck in `ContainerCreating` at scale.** Start with `kubectl describe pod` and the events' timestamps to see which step is slow. With the image already pulled, the usual suspects are networking and storage. The CNI may be slow to hand out an IP: IPAM blocks exhausted or fragmented, or Calico waiting on a datastore (etcd or the Kubernetes API) that's overloaded at 5,000 nodes. The CSI driver may be slow to attach or mount: per-node attach limits, a cloud API being rate-limited, or a controller with too little concurrency. Big volumes with many files can also be slow if the kubelet changes ownership on every mount (`fsGroup`; `fsGroupChangePolicy: OnRootMismatch` helps). At this scale, look for something shared that every node is hitting at once: the API server, etcd, a cloud API quota. Fixes that aren't "add nodes": tune or scale the CNI and CSI controllers, raise API quotas, pre-allocate IP blocks, and spread rollouts so thousands of pods don't start in the same minute.

## Kubernetes concepts

From one Jun 2026 thread listing a candidate's Kubernetes round ([r/kubernetes](https://www.reddit.com/r/kubernetes/comments/1twmuse/)), most of which also show up in other reports:

| Question | Covered in |
|---|---|
| Control plane components and what each does | [Kubernetes](../path/2-intermediate/kubernetes.md) |
| Why is a pod stuck in `Pending`? | [Kubernetes](../path/2-intermediate/kubernetes.md), [intermediate self-checks](../path/2-intermediate/README.md) |
| StatefulSet vs Deployment | [Kubernetes](../path/2-intermediate/kubernetes.md) |
| PV and PVC | see below |
| etcd quorum: why three or five members? | [distributed systems](../path/3-advanced/distributed-systems.md), and below |
| etcd vs Redis | see below |
| The path of a request from Ingress to a pod | see below |
| How a CNI plugin works | see below |

<details>
<summary>Short answers</summary>

- **PV and PVC:** a PersistentVolume is a piece of storage in the cluster; a PersistentVolumeClaim is a pod's request for storage of a size and access mode. With a StorageClass, a claim makes the provisioner create a volume for it (dynamic provisioning). A PVC stuck in `Pending` keeps its pod `Pending` too.
- **etcd quorum:** etcd uses Raft and needs a majority to commit writes. Three members survive one failure, five survive two. Four is no better than three (it still needs three to agree) and adds more members to coordinate.
- **etcd vs Redis:** etcd is a strongly consistent, replicated key-value store built for small amounts of critical data (cluster state, config, leader election) with watches. Redis is an in-memory data store built for speed: caches, counters, queues. Its replication is asynchronous by default, so you can lose acknowledged writes on failover. You'd never put cluster state in Redis or a hot cache in etcd.
- **Ingress to pod:** client → DNS → cloud load balancer → ingress controller or Gateway pods (via a NodePort or directly to pod IPs) → the controller picks a backend from the Service's EndpointSlices → pod IP, routed over the CNI's pod network. kube-proxy (or eBPF) handles Service virtual IPs where they're used.
- **How a CNI works:** when a pod starts, the runtime calls the CNI plugin, which creates a network interface in the pod's network namespace (usually a veth pair), assigns an IP from the node's range (IPAM), and sets up routes. Pod-to-pod traffic across nodes is then routed by the plugin: an overlay (VXLAN), BGP routes (Calico) or cloud VPC routing (AWS VPC CNI). Network policy is enforced by the same plugin, with iptables or eBPF.

</details>

## Containers and cloud

From a Feb 2026 junior DevOps interview ([r/devops](https://www.reddit.com/r/devops/comments/1r98h8f/)):

| Question | Covered in |
|---|---|
| Set up SSL on an EC2 instance | [networking](../path/1-beginner/networking.md), [lab 05](../labs/05-tls-cert-expiry/) |
| `ENTRYPOINT` vs `CMD` | see below |
| What a CDN does | [networking](../path/1-beginner/networking.md) |
| Lambda cold starts | see below |

<details>
<summary>Short answers</summary>

- **`ENTRYPOINT` vs `CMD`:** `ENTRYPOINT` is the executable that always runs; `CMD` gives default arguments (or the default command if there's no `ENTRYPOINT`). Arguments to `docker run` replace `CMD`, not `ENTRYPOINT`. Use the exec form (`["app", "--flag"]`) so your process is PID 1 and gets signals; the shell form wraps it in `sh -c`.
- **Lambda cold starts:** the first request to a new execution environment has to download code, start the runtime and run init code before it handles the request. That adds latency, more for big packages, heavy runtimes or VPC-attached functions in the past. Fixes: smaller packages, less work at init, provisioned concurrency, or SnapStart where it's supported.

</details>

## Coding and scripting

| Task | Reported by | Covered in |
|---|---|---|
| Parse a file, then make the script production-ready (45 minutes) | Google, EMEA ([toptechtransition, Dec 2025](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)) | [coding round](rounds/coding.md) |
| Implement `grep` in 45 minutes with only the standard library | Cisco ThousandEyes ([Reliability Whisperer, 2025](https://reliabilitywhisperer.substack.com/p/05-2025cisco-thousandeyes-production)) | [coding round](rounds/coding.md) |
| A script that flags disk use over 80% and exits non-zero; a script that health-checks HTTP endpoints and flags any that are down or slower than 2 seconds | self-reported on X ([@fromcodetocloud, Mar 2026](https://x.com/fromcodetocloud/status/2037513336179556523)) | [monitoring basics](../path/1-beginner/monitoring-basics.md), [programming](../path/1-beginner/programming.md) |
| Archive files older than ten days to S3 | Zeta SRE 2 ([r/devops, Sep 2025](https://www.reddit.com/r/devops/comments/1nhlgn0/)) | [shell](../path/1-beginner/shell.md), [programming](../path/1-beginner/programming.md) |
| Two-sum with complexity; the stages of a Jenkinsfile | Zeta SRE 2 (same thread) | [coding round](rounds/coding.md), [CI/CD](../path/2-intermediate/cicd.md) |
| LRU cache variant | Meta PE phone screen ([r/cscareerquestionsEU](https://www.reddit.com/r/cscareerquestionsEU/comments/1i18h58/)) | [coding round](rounds/coding.md) |
| Log parsing as the typical practical exercise | [r/sre](https://www.reddit.com/r/sre/comments/1rrc16o/) | [coding round](rounds/coding.md), [shell](../path/1-beginner/shell.md) |
| "Coding" that's really infrastructure work: a CI pipeline, a Terraform module, GitHub Actions, Terraform for ECS Fargate, a small FastAPI service | DevOps loops ([r/devops, Apr 2025](https://www.reddit.com/r/devops/comments/1jrbvm2/)) | [IaC](../path/2-intermediate/iac.md), [CI/CD](../path/2-intermediate/cicd.md) |

## Observability and SLOs

| Question | Reported by | Covered in |
|---|---|---|
| How would you track 500s on a dashboard in your observability stack? | self-reported on X ([@harsh_dev8086, May 2024](https://x.com/harsh_dev8086/status/1792245127412646098)) | [observability](../path/2-intermediate/observability.md), [lab 07](../labs/07-slo-burn-alerting/) |
| Service readiness checks, incident and change management, SLIs and SLOs, all scenario-based | Cisco ThousandEyes ([Reliability Whisperer, 2025](https://reliabilitywhisperer.substack.com/p/05-2025cisco-thousandeyes-production)) | [SLOs](../path/2-intermediate/slos.md), [incidents](../path/2-intermediate/incidents-and-oncall.md), [team practices](../path/3-advanced/team-practices.md) |

## Design

| Prompt | Reported by | Covered in |
|---|---|---|
| Design a system that pushes updates to physical devices | Google SRE-SE L4 ([r/sre, Sep 2024](https://www.reddit.com/r/sre/comments/1fhki82/)) | [NALSD 2](nalsd-walkthroughs.md#2-distribute-a-file-to-10000-nodes-cheaply), [NALSD 8](nalsd-walkthroughs.md#8-deploy-a-web-app-to-50-servers) |
| Design a highly available logging system | Google SE SRE, Bengaluru ([Jointaro, Jul 2025](https://www.jointaro.com/interviews/companies/google/experiences/se-sre-bengaluru-karnataka-july-1-2025-no-offer-positive-6aed3bc1/)) | [NALSD 6](nalsd-walkthroughs.md#6-metrics-and-observability-pipeline), [NALSD 1](nalsd-walkthroughs.md#1-join-logs-written-in-several-datacenters) |
| Distribute a file to a very large number of nodes at minimal cost | Meta PE E4 ([r/leetcode, Sep 2025](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/)) | [NALSD 2](nalsd-walkthroughs.md#2-distribute-a-file-to-10000-nodes-cheaply) |
| Design a distributed key-value store (Raft, quorum) | [r/devops, Jun 2025](https://www.reddit.com/r/devops/comments/1li7dte/) | [distributed systems](../path/3-advanced/distributed-systems.md) |

A tip that keeps coming up for NALSD: do the bandwidth maths before drawing anything. One example from X: copying 5 PB over a single 10 Gbps link takes about 46 days (5×10^15 bytes × 8 ÷ 10^10 bits per second ≈ 4×10^6 seconds), which is why the design has to change ([@immanuel_vibe](https://x.com/immanuel_vibe/status/2049188053764526571); interview advice, not a first-hand report).

## Behavioural

| Question style | Reported by | Covered in |
|---|---|---|
| 4-5 scenarios, about 15 follow-ups in total | Meta PE E4 ([r/leetcode, Sep 2025](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/)) | [STAR bank](star-bank.md), [leadership and behavioural](../path/3-advanced/leadership-and-behavioural.md) |
| A rejection in the final behavioural round, after passing the earlier elimination rounds | NVIDIA IC4 SRE ([Reliability Whisperer, Jun 2025](https://reliabilitywhisperer.substack.com/p/06-2025nvidia-sre-interview-experience)) | [behavioural round](rounds/behavioural.md) |
