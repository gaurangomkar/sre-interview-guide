# Kubernetes track: zero to staff

From running your first container to explaining what the API server, etcd and the kubelet do when things go wrong, at staff interview depth. Each step lists what you need first, what you'll be able to do after it, a rough part-time time estimate and a checkpoint to pass before moving on.

**Total time:** roughly 3-4 months part-time from zero Linux-literate; 4-6 weeks for steps 6-11 if you already deploy to Kubernetes.
**You need:** Docker and [kind](https://kind.sigs.k8s.io/), so the whole track runs on a laptop. A managed cluster on a free tier helps for step 5 but isn't required.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 0 | Linux track steps 1-7 ([Linux track](linux.md)) | 1-2 | see that track |
| 1 | [Containers](../path/2-intermediate/containers.md) | 2 | 8-10 h |
| 2 | [Kubernetes concepts](../path/2-intermediate/kubernetes.md) | 2 | 6-8 h |
| 3 | [Kubernetes operations: kubectl, RBAC, quotas, Helm, Kustomize, operators](../path/2-intermediate/kubernetes-ops.md) | 2 | 15-20 h |
| 4 | [Lab 04: CrashLoopBackOff](../labs/04-crashloopbackoff/README.md), [lab 03: OOMKill](../labs/03-memory-leak-oomkill/README.md), [lab 06: bad deploy](../labs/06-bad-deploy-rollback/README.md) | 2 | 3-4 h |
| 5 | [Lab 01: cluster DNS failure](../labs/01-dns-failure/README.md) and [networking](../path/1-beginner/networking.md) revision | 2 | 2-3 h |
| 6 | [Kubernetes scenario bank](../interview/kubernetes-scenarios.md) and [first checks](../interview/cheatsheets/kubernetes-first-checks.md) | 2-3 | 10-12 h |
| 7 | [Observability](../path/2-intermediate/observability.md) and [SLOs](../path/2-intermediate/slos.md) for workloads on Kubernetes | 2 | see those pages |
| 8 | [Kubernetes internals](../path/4-staff/kubernetes-internals.md) | 4 | 25-35 h |
| 9 | [Lab 10: etcd out of space](../labs/10-etcd-nospace/README.md) and [lab 08: CPU throttling](../labs/08-cpu-throttling/README.md) | 4 | 2-3 h |
| 10 | [Container runtime internals](../path/4-staff/container-runtime-internals.md) | 4 | 15-20 h |
| 11 | [Networking internals](../path/4-staff/networking-internals.md): conntrack, DNS and `ndots`, load balancing | 4 | 10-15 h |

## Step by step

### 0. Linux first

- **Why:** a pod is Linux processes with namespaces and cgroups, a Service is packet-rewriting rules and DNS, and every node problem is a Linux problem. Skipping this is the most common reason people get stuck on Kubernetes.
- **Checkpoint:** the Linux track's step 7 checkpoint.

### 1. Containers

- **Prerequisites:** step 0.
- **You'll learn:** running, building and debugging containers; Dockerfiles that run as non-root and cache well; PID 1 and signals; volumes, networks and Compose; namespaces, cgroups and limits.
- **Checkpoint:** the page's five exercises, and you can explain exit codes 137 and 143.

### 2. Kubernetes concepts

- **Prerequisites:** step 1.
- **You'll learn:** pods, Deployments, StatefulSets, DaemonSets, Services, Ingress and Gateway API, ConfigMaps and Secrets, probes, requests and limits, HPA, PDBs; the control plane at a high level; the order of debugging.
- **Checkpoint:** the page's six self-check questions out loud.

### 3. Kubernetes operations

- **Prerequisites:** step 2 and a kind cluster.
- **You'll learn:** kubectl by object, declarative YAML with `apply` and `diff`, `kubectl debug`, RBAC and `auth can-i`, quotas and LimitRanges, NetworkPolicy and Pod Security Admission, Helm and Kustomize, operators and CRDs, drains and upgrades.
- **Checkpoint:** the page's eight exercises on your own cluster, without the solutions.

### 4. Workload labs

- **Prerequisites:** step 3.
- **You'll practise:** two bugs hiding behind one CrashLoopBackOff, a memory leak killed at its limit, and a release that passes its probe and fails every request.
- **Checkpoint:** each lab's `check.sh` passes, and you can say what would have caught each one before production.

### 5. Cluster DNS

- **Prerequisites:** step 4 and the DNS part of [networking](../path/1-beginner/networking.md).
- **You'll practise:** cluster DNS that can't resolve external names.
- **Checkpoint:** you can explain the path of a DNS query from a pod to CoreDNS and out, including the search list.

### 6. Scenario bank

- **Prerequisites:** steps 3-5. This step bridges operations and internals: it's what interviewers ask between "what's a pod" and "how does the scheduler work".
- **You'll practise:** 20 scenarios from Pending pods to stuck namespaces and broken webhooks.
- **Checkpoint:** a partner picks five scenarios and a root cause each; you reach the cause in under 10 minutes per scenario, naming a command and a reason at every step.

### 7. Observability and SLOs on Kubernetes

- **Prerequisites:** step 3.
- **You'll learn:** golden signals, Prometheus and PromQL, and SLOs, applied to services running in the cluster.
- **Checkpoint:** you can write a PromQL query for a Deployment's error rate and say what alert you'd page on.

### 8. Kubernetes internals

- **Prerequisites:** step 6.
- **You'll learn:** the API server, APF and watch cache; etcd, Raft and compaction; controllers and the scheduler; kubelet, CRI, CNI and CSI; kube-proxy modes; QoS classes and eviction; graceful termination and the endpoint race; upgrades and version skew; scaling limits.
- **Checkpoint:** the page's interview questions out loud, with two follow-ups each.

### 9. Control-plane and resource labs

- **Prerequisites:** step 8.
- **You'll practise:** etcd refusing writes after hitting its space quota, and CPU throttling at 30% average use.
- **Checkpoint:** both labs' `check.sh` pass, and you can explain each failure from metrics alone.

### 10. Container runtime internals

- **Prerequisites:** step 8.
- **You'll learn:** kubelet to containerd to runc, overlayfs, capabilities, seccomp, user namespaces, container escapes, image pulls at scale.
- **Checkpoint:** you can trace a pod start from the kubelet to `execve`.

### 11. Networking internals for Kubernetes

- **Prerequisites:** step 8.
- **You'll learn:** conntrack, DNS and `ndots` at depth, L4 and L7 load balancing, the kernel packet path.
- **Checkpoint:** you can explain why some pods see 5-second DNS delays and three ways to fix it.

## You've finished the track when

- You can deploy, secure, package and operate workloads with kubectl, Helm and Kustomize without looking things up.
- You can work through any scenario in the bank in under 10 minutes.
- You can answer "and how does that work underneath?" about the scheduler, the kubelet, kube-proxy and etcd.
