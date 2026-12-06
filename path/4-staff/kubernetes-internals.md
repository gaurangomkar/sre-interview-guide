# Kubernetes internals for staff SREs

The [intermediate Kubernetes page](../2-intermediate/kubernetes.md) covers the objects and how to debug a broken pod. This page is about the machinery: how the API server and etcd store and serve state, how controllers converge, what the kubelet actually asks the runtime, network and storage plugins to do, and how a cluster fails when the control plane is under load. Staff interviews ask "what happens if etcd is slow?" and "why did a telemetry deploy take down every cluster?", not "what's a Deployment?".

## How it works underneath

### The API server

- The kube-apiserver is the only component that talks to etcd. Everything else (controllers, the scheduler, kubelets, `kubectl`) is a client of the API server.
- A request goes through authentication, authorisation (RBAC), **mutating admission** (including webhooks), schema validation, **validating admission** (including webhooks and ValidatingAdmissionPolicy), then storage in etcd.
- Every object has a `resourceVersion`, which comes from etcd's revision. Clients **list** once and then **watch** from that version to get a stream of changes. If they fall too far behind, the server answers `410 Gone` and they have to list again ([API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/)).
- The **watch cache** (on by default) keeps recent state in the API server's memory, so most lists and watches don't hit etcd. A list that asks for exact current consistency from etcd, or a list of every pod in a 150,000-pod cluster without pagination, is expensive. Thousands of clients doing it at once can push the API server out of memory.
- **API Priority and Fairness** (APF) puts requests into priority levels with their own concurrency shares and queues, so one noisy client can't starve the kubelets and controllers ([API Priority and Fairness](https://kubernetes.io/docs/concepts/cluster-administration/flow-control/)). The total concurrency comes from `--max-requests-inflight` plus `--max-mutating-requests-inflight` ([kube-apiserver flags](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/)).

### etcd

- etcd is a replicated key-value store that uses **Raft**. A leader takes writes, appends them to its log, replicates them to followers, and commits once a majority has written them to disk ([Raft](https://raft.github.io/)).
- Quorum is a majority: 2 of 3, 3 of 5. Three members survive one failure, five survive two. An even number adds no fault tolerance and more members can fail ([etcd FAQ](https://etcd.io/docs/v3.6/faq/)). Bigger clusters also make writes slower, because more members have to acknowledge.
- Every write needs an `fsync` on a majority of members, so **disk latency is etcd latency**. etcd's docs call fast disks "the most critical factor" ([hardware guide](https://etcd.io/docs/v3.6/op-guide/hardware/)). Watch `etcd_disk_wal_fsync_duration_seconds` and `etcd_disk_backend_commit_duration_seconds` ([etcd metrics](https://etcd.io/docs/v3.6/metrics/)).
- Leaders send heartbeats every 100 ms by default; followers start an election after 1000 ms without one ([tuning](https://etcd.io/docs/v3.6/tuning/)). A slow disk or a noisy neighbour that delays heartbeats causes leader elections, and writes pause during each one.
- etcd keeps every revision until it's **compacted**. The API server asks etcd to compact every 5 minutes by default (`--etcd-compaction-interval`). Compaction frees space logically; **defragmentation** gives it back to the filesystem, and it blocks the member while it runs, so do one member at a time ([maintenance](https://etcd.io/docs/v3.6/op-guide/maintenance/)).
- Limits: a single request can be at most 1.5 MiB by default; the database quota defaults to 2 GiB, and 8 GiB is the suggested maximum ([system limits](https://etcd.io/docs/v3.6/dev-guide/limit/)). When the database hits its quota, etcd raises a `NOSPACE` alarm and refuses writes until you compact, defragment and disarm the alarm. Huge ConfigMaps, lots of Events, or CRDs storing big blobs fill it up.

### Controllers and reconciliation

- A controller watches the objects it cares about through **informers** (a local cache fed by list+watch), puts changed object keys on a **work queue**, and runs a reconcile loop that compares desired state with actual state and acts to close the gap.
- It's **level-triggered**: reconcile looks at the whole current state, not at the event that triggered it. Missed events don't matter as long as the next reconcile sees the current state. That's why controllers survive restarts and dropped watches.
- Reconcile must be idempotent and must tolerate conflicts. Updates use optimistic concurrency on `resourceVersion`, so a stale write fails with a conflict and gets retried.
- Owner references link objects (Deployment → ReplicaSet → Pod) so garbage collection deletes children when the owner goes.
- Controllers that run more than one replica use **leader election** on a Lease object; only the leader acts ([Leases](https://kubernetes.io/docs/concepts/architecture/leases/)). If the leader can't renew the Lease (because the API server is slow, for example), it stops and another replica takes over.

### The scheduler

- For each unscheduled pod, the scheduler **filters** nodes (enough allocatable CPU and memory for the *requests*, taints and tolerations, node affinity, volume topology, ports) and then **scores** the rest (spreading, affinity preferences, image locality, balanced allocation) ([kube-scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/)).
- It binds the pod by writing `spec.nodeName`. The kubelet on that node sees the binding through its watch and starts the pod.
- If nothing fits, **preemption** may evict lower-priority pods (by PriorityClass) to make room.
- The scheduler only looks at requests, never actual usage. A node full of pods with low requests and high real usage looks empty to the scheduler.

### The kubelet, CRI, CNI and CSI

When a pod lands on a node, the kubelet:

1. Asks the CSI node plugin to stage and publish (mount) volumes. Attaching a cloud disk to the node is done earlier by the CSI controller and the attach/detach controller ([Kubernetes CSI docs](https://kubernetes-csi.github.io/docs/)).
2. Calls the container runtime (containerd or CRI-O) over **CRI** to create a pod sandbox: the pause container that holds the network namespace ([CRI API](https://github.com/kubernetes/cri-api)).
3. The runtime calls the **CNI** plugin with `ADD` for that network namespace. The plugin creates the interface, assigns an IP (IPAM) and sets up routes ([CNI spec](https://www.cni.dev/docs/spec/)).
4. Pulls images and starts init containers, then sidecars, then app containers, through CRI.
5. Runs probes, reports status back to the API server, and restarts containers per `restartPolicy`.

A pod stuck in `ContainerCreating` has stalled in one of these steps; the events in `kubectl describe pod` tell you which. The kubelet's **PLEG** (pod lifecycle event generator) relists containers from the runtime; when the runtime is slow to answer, the node can go `NotReady` with "PLEG is not healthy".

### kube-proxy: iptables, IPVS, nftables, eBPF

A Service's ClusterIP is virtual. Something on each node has to translate it to a pod IP ([Virtual IPs and service proxies](https://kubernetes.io/docs/reference/networking/virtual-ips/)).

| Mode | How | Notes |
|---|---|---|
| iptables | DNAT rules per Service and endpoint, with random selection | the long-time default; rule count grows with Services × endpoints, and updates rewrite big rule sets |
| IPVS | kernel IPVS virtual servers, plus some iptables | more balancing algorithms; **deprecated since 1.35**, off by default from 1.40, removed in 1.43 |
| nftables | nftables sets and maps | needs kernel 5.13+; scales better than iptables, incremental updates |
| eBPF (e.g. Cilium) | eBPF programs at tc/socket level replace kube-proxy | no per-Service iptables rules; socket-level balancing can skip NAT for local traffic ([Cilium kube-proxy replacement](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/)) |

All NAT-based modes depend on conntrack, which has its own limits (see [networking internals](networking-internals.md#connection-tracking-conntrack)).

### Requests, limits, QoS and cgroups

How the pod spec turns into kernel settings ([resource management](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/), [QoS classes](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/)):

| Pod spec | cgroup v2 effect |
|---|---|
| CPU request | `cpu.weight`: share under contention, nothing when idle |
| CPU limit | `cpu.max` quota per 100 ms period: throttling (see [Linux internals](linux-internals.md#cgroups-v2)) |
| memory request | used for scheduling and eviction ranking; may set `memory.min`/`memory.low` with Memory QoS |
| memory limit | `memory.max`: cgroup OOM kill when exceeded |
| QoS class | `oom_score_adj`: Guaranteed -997, BestEffort 1000, Burstable in between based on request ([node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/)) |

- **Guaranteed:** every container has requests equal to limits for CPU and memory. **Burstable:** at least one request or limit, but not Guaranteed. **BestEffort:** none.
- Memory QoS (beta and on by default in 1.37) uses cgroup v2 protections. Throttling via `memory.high` only happens if you set `memoryThrottlingFactor` in the kubelet config.
- **Node allocatable** is capacity minus `kube-reserved`, `system-reserved` and the eviction threshold. If you don't reserve anything, pods can starve the kubelet and the container runtime, and the node goes `NotReady` under load.

### Eviction

- The kubelet evicts pods when node resources cross thresholds. The defaults are hard thresholds: `memory.available<100Mi`, `nodefs.available<10%`, `imagefs.available<15%`, `nodefs.inodesFree<5%` (Linux).
- It ranks pods for memory eviction by whether usage exceeds requests, then by priority, then by usage above request. BestEffort and over-request Burstable pods go first.
- Eviction is the kubelet acting before the kernel OOM killer does. If memory runs out faster than the kubelet's housekeeping interval, the kernel OOM killer gets there first, guided by `oom_score_adj`.

### Graceful termination and the endpoint race

When a pod is deleted, two things start at the same time ([pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/)):

1. The kubelet runs the `preStop` hook, if any, then sends `SIGTERM` to each container's main process.
2. The control plane removes the pod from the Service's EndpointSlices, and every kube-proxy, ingress controller and mesh sidecar then has to notice and update its routing.

Step 2 takes time to reach every node, and nothing makes step 1 wait for it. A process that exits as soon as it gets `SIGTERM` can still be receiving new connections from proxies that haven't caught up, and those get refused. That's the source of "we get a few 502s on every deploy".

- The usual fix is a short `preStop` sleep (a few seconds) so the process keeps serving while routing catches up, then a server that, on `SIGTERM`, stops accepting, finishes in-flight requests and exits.
- `terminationGracePeriodSeconds` defaults to 30 seconds and covers the `preStop` hook *and* the shutdown. If the hook is still running when it expires, the kubelet gives a one-off 2-second extension, then sends `SIGKILL`. A 25-second sleep plus a 10-second drain gets killed mid-drain.
- The process has to actually receive the signal: a shell-form `CMD` makes `/bin/sh` PID 1, which doesn't forward `SIGTERM`, so the app waits the full grace period and gets killed.
- Long-lived connections (WebSockets, gRPC streams) need the server to tell clients to reconnect (HTTP/2 GOAWAY) rather than wait for them to finish.

### Spreading and autoscaling nodes

- **Topology spread constraints** spread a workload's pods across zones or nodes: `maxSkew` is the largest allowed difference in pod count between domains, and `whenUnsatisfiable` is `DoNotSchedule` or `ScheduleAnyway` ([topology spread](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)). Without them the scheduler can legally put every replica in one zone. Spread is checked at scheduling time only; it doesn't move running pods back after a zone recovers.
- **Cluster Autoscaler** adds nodes when pods are unschedulable and removes a node when the sum of pod *requests* on it is below a threshold (default 0.5 of allocatable) and its pods can move elsewhere, after it has been unneeded for 10 minutes by default ([CA FAQ](https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/FAQ.md)). It looks at requests, not usage, so pods without requests confuse it, and pods with no controller, restrictive PDBs or local storage can block scale-down.
- **Karpenter** provisions nodes directly from the pending pods' requirements rather than scaling fixed node groups, and consolidates by replacing or removing under-used nodes ([Karpenter docs](https://karpenter.sh/docs/)). Consolidation means pods get evicted more often, so PDBs and graceful termination matter more.
- Scale-up isn't instant: node boot, image pulls and readiness add minutes. Capacity for a sudden spike has to exist before it arrives (headroom, or low-priority placeholder pods that get preempted).

### Upgrades and version skew

- The project supports the three most recent minor releases, each with about a year of patches ([version skew policy](https://kubernetes.io/releases/version-skew-policy/)). At three minors a year, a cluster that isn't upgraded falls out of support within about a year.
- Skew rules: the kubelet must never be newer than the API server, and may be up to three minor versions older (two for kubelets older than 1.25). Upgrade order is API servers first, then controller-manager, scheduler and cloud controller, then kubelets. Control planes move one minor version at a time.
- Before an upgrade, the things that break are mostly in your own manifests and tooling: removed API versions (check the [deprecation guide](https://kubernetes.io/docs/reference/using-api/deprecation-guide/) and the `apiserver_requested_deprecated_apis` metric, added in 1.19 ([Kubernetes blog: warnings](https://kubernetes.io/blog/2020/09/03/warnings/))), admission webhooks and operators that don't support the new version, and CNI/CSI/ingress versions with their own compatibility matrix.
- At fleet scale, the safer pattern is a canary cluster per environment, surge node pools or blue/green node groups (new nodes, cordon and drain the old ones respecting PDBs), and an upgrade cadence that's routine, not a yearly project.

## Control-plane failure modes

| Failure | What you see | Root causes | Defences |
|---|---|---|---|
| etcd slow | API latency up, leader elections, writes time out | slow or shared disk, network latency between members, huge objects, defrag on the leader | dedicated SSD/NVMe, alert on fsync p99, keep the DB small, defrag followers first |
| etcd out of space | `NOSPACE` alarm, all writes fail | no compaction, Event floods, big objects | compaction (on by default), quota monitoring, Event TTL, object size limits |
| API server overload | 429s, high latency, controllers stuck | list storms from a new DaemonSet or operator, missing pagination, watch reconnect storms after a restart | APF flow schemas for system clients, watch cache, client-side rate limits, staged rollouts of anything that talks to the API on every node |
| admission webhook down | every create/update in matching scope fails | webhook pods unhealthy, `failurePolicy: Fail` on `*` resources | narrow rules, exclude kube-system, timeouts, HA webhooks, `failurePolicy: Ignore` where safe ([admission webhooks](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)) |
| certificates expired | components can't authenticate; the API server or kubelets fail | kubeadm client certs expire after a year ([kubeadm certs](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-certs/)) | automated rotation, expiry alerts, upgrade at least yearly |
| controller leader flapping | reconcile stops and starts, duplicated work | API latency stops Lease renewal | fix the API latency; don't shorten lease durations |
| DNS depends on the control plane | services can't find each other once caches expire | CoreDNS gets endpoints from the API server | protect the API server; size CoreDNS caches; NodeLocal DNSCache |

A real one: on 11 December 2024, a new telemetry service deployed to every OpenAI cluster made expensive Kubernetes API calls that scaled with cluster size. The API servers in the largest clusters fell over. Workloads kept running, but DNS-based service discovery depends on the control plane, so once DNS caches expired services couldn't reach each other. Recovery was slow because fixing it needed the control plane that was down ([OpenAI postmortem](https://status.openai.com/incidents/ctrsv3lwd797)). The lessons are standard staff-level material: roll out by cluster size, not just by count; know which data-plane functions depend on the control plane; have break-glass access that doesn't need the thing that's broken.

### Scaling limits

Kubernetes is tested up to 5,000 nodes, 110 pods per node, 150,000 pods and 300,000 containers in one cluster ([large clusters](https://kubernetes.io/docs/setup/best-practices/cluster-large/)). In practice, the limit you hit first is usually something else: etcd size and write rate, the number of Services and endpoints (kube-proxy sync time, conntrack), watch fan-out, cloud API quotas, or IP address space for pods. Many organisations run many medium clusters rather than a few huge ones, which also limits blast radius.

## Debug commands

```bash
# control plane health
kubectl get --raw='/readyz?verbose'
kubectl get --raw='/livez?verbose'
kubectl get --raw /metrics | grep -E 'apiserver_request_duration_seconds_bucket|apiserver_flowcontrol_rejected_requests_total' | head
kubectl get flowschemas,prioritylevelconfigurations

# etcd (on a control-plane node, with the right certs)
etcdctl endpoint status --cluster -w table      # leader, DB size, raft index per member
etcdctl endpoint health --cluster
etcdctl alarm list
etcdctl check perf                               # quick disk and network check

# objects that bloat etcd
kubectl get events -A --no-headers | wc -l
kubectl get --raw /metrics | grep apiserver_storage_objects | sort -k2 -n | tail

# scheduling and node
kubectl get events -A --field-selector reason=FailedScheduling
kubectl describe node <node> | sed -n '/Allocated resources/,/Events/p'
kubectl get pods -A -o wide --field-selector spec.nodeName=<node>

# on the node
crictl ps -a; crictl pods; crictl inspect <id>
journalctl -u kubelet --since "15 min ago" | grep -iE 'PLEG|evict|failed'
cat /sys/fs/cgroup/kubepods.slice/kubepods-burstable.slice/*/cpu.stat   # cgroup driver 'systemd' layout
iptables-save | wc -l          # rule count in iptables mode
nft list ruleset | wc -l       # nftables mode
```

## Interview questions

1. Walk me through everything that happens between `kubectl apply -f deployment.yaml` and a container running. `hard`

   <details>
   <summary>Answer</summary>

   `kubectl` sends the object to the API server: authentication, RBAC, mutating admission, validation, validating admission, then it's written to etcd (Raft commit on a majority). The Deployment controller, watching Deployments through an informer, creates a ReplicaSet; the ReplicaSet controller creates Pods. The scheduler sees unscheduled pods, filters and scores nodes on requests and constraints, and writes `nodeName`. The kubelet on that node sees the pod via its watch, has CSI mount the volumes, calls the runtime over CRI to create the sandbox, the runtime calls CNI `ADD` to set up the network namespace and IP, then images are pulled and containers started, init containers first. The kubelet runs probes and writes status; once readiness passes, the EndpointSlice controller adds the pod to Services and kube-proxy (or the eBPF dataplane) on every node updates its rules.

   </details>

2. etcd's fsync p99 has gone from 2 ms to 80 ms. What happens to the cluster, and what do you do? `hard`

   <details>
   <summary>Answer</summary>

   Every write waits for fsync on a majority, so API write latency rises, controller reconciles slow down, and if heartbeats are delayed past the election timeout (1 s by default) you get leader elections, which pause writes. Lease renewals can fail, causing controller leader churn. Find the cause: another process on the same disk (logs, a backup, a defrag), noisy-neighbour cloud volumes, burst credits exhausted on a cloud disk, or a member doing a snapshot. `etcdctl endpoint status` to see which member is slow and who's leader. Mitigate by moving the noisy workload or the member to a dedicated disk, moving leadership away from a slow member, and alert on fsync and commit latency, not just on "etcd up".

   </details>

3. Why should an etcd cluster have an odd number of members? Would you run seven? `hard`

   <details>
   <summary>Answer</summary>

   Quorum is a majority. Three members need two (tolerate one failure), four need three (still tolerate one), five need three (tolerate two). An even number adds a member that can fail without adding tolerance. Seven tolerates three failures, but every write has to be fsynced on four members, so write latency and leader load go up, and Kubernetes clusters rarely need more than five. If I needed more read capacity I'd rely on the API server's watch cache, not more etcd members. Cross-region etcd membership is usually a mistake because Raft latency follows the slowest majority link.

   </details>

4. What is level-triggered reconciliation and why does Kubernetes use it? `hard`

   <details>
   <summary>Answer</summary>

   The controller acts on the current state of the world, not on the event that woke it. On each reconcile it reads desired and actual state and computes what to do, so a missed or duplicated event doesn't matter, restarts are safe, and partial failures get fixed on the next pass. The cost is that reconcile must be idempotent and cheap enough to run repeatedly, and controllers need resync periods and back-off so they don't hammer the API server. Edge-triggered systems, which act once per event, lose correctness when events are dropped.

   </details>

5. A new DaemonSet is rolled out to 4,000 nodes and the API server starts returning 429s. What happened, and how do you prevent it? `hard`

   <details>
   <summary>Answer</summary>

   Each DaemonSet pod probably does a full list (maybe of all pods or all nodes, maybe without pagination or bypassing the watch cache) at startup and maybe periodically. 4,000 of them at once is a list storm: API server memory and CPU spike, APF queues fill and requests are rejected with 429. Kubelets and controllers then suffer too if they share priority levels. Prevent it with code review for API usage (informers with shared caches, field and label selectors, pagination), a dedicated APF FlowSchema and PriorityLevel for that client with a small share, a slow rollout (`maxUnavailable` / staged by cluster), and load tests on the largest cluster size before fleet rollout. The OpenAI December 2024 outage is a public example.

   </details>

6. A pod with requests of 500m CPU and 1 Gi memory, and limits of 2 CPU and 1 Gi, is running on a node. What cgroup settings does it get, and what happens under pressure? `hard`

   <details>
   <summary>Answer</summary>

   It's Burstable (requests don't equal limits for CPU). CPU: `cpu.weight` proportional to 500m, and `cpu.max` of 200000/100000, so it can use up to 2 CPUs but is throttled beyond that within each 100 ms period. Memory: `memory.max` of 1 Gi, so going over triggers a cgroup OOM kill; with Memory QoS it may get `memory.min` or `memory.low` from the request. `oom_score_adj` is between 2 and 999 based on its request relative to node memory. Under node memory pressure it's evicted after BestEffort pods and after Burstable pods that are further over their requests; since its memory usage can't exceed its request by much (request equals limit for memory), it's relatively safe.

   </details>

7. When would you remove CPU limits from a workload, and what's the risk? `hard`

   <details>
   <summary>Answer</summary>

   When throttling hurts latency while the node has spare CPU, which is common for bursty, multi-threaded services. Without a limit, the container can use idle CPU, and `cpu.weight` from the request still guarantees its share under contention. Risks: a runaway process can use all spare CPU, hurting neighbours' latency (still bounded by their weights, but their bursts get less room), and capacity planning based on limits stops meaning anything. You need good requests (based on real usage), node-level CPU monitoring, and sometimes limits kept for multi-tenant clusters where tenants pay for what they use. Memory limits should stay.

   </details>

8. Compare kube-proxy's iptables, IPVS, nftables and eBPF dataplanes. What would you pick for a new large cluster? `hard`

   <details>
   <summary>Answer</summary>

   iptables: mature, but rules grow with Services × endpoints and full resyncs get slow at scale. IPVS: hash-based lookups and more algorithms, but deprecated since 1.35 and being removed by 1.43, so not for new clusters. nftables: set-based and incremental, the upstream direction, needs kernel 5.13+. eBPF (Cilium): no per-Service iptables, efficient at large scale, and it brings network policy and observability, but it's a bigger dependency with its own operational expertise needed. For a new large cluster I'd pick nftables if I want to stay upstream and simple, or Cilium if I also want its policy and observability features and the team can operate it. All NAT-based options still need conntrack capacity planning.

   </details>

9. Your validating webhook's pods crashed and now nobody can create pods in any namespace. How did this happen and how do you recover? `hard`

   <details>
   <summary>Answer</summary>

   The webhook is registered for all resources or all pods with `failurePolicy: Fail`, so when the API server can't reach it, every matching request is rejected. If it also matches its own namespace or kube-system, the webhook's replacement pods can't be created either. Recover as cluster-admin by deleting the `ValidatingWebhookConfiguration`, or by changing it to `failurePolicy: Ignore` or excluding the webhook's own namespace, then restore the webhook and put the configuration back. Prevent: exclude kube-system and the webhook's own namespace with a `namespaceSelector`, keep the rules narrow, set short timeouts, run it HA with a PodDisruptionBudget, alert on webhook failures, and use `failurePolicy: Ignore` for webhooks that aren't security-critical. The upstream [webhook good practices](https://kubernetes.io/docs/concepts/cluster-administration/admission-webhooks-good-practices/) page covers this deadlock.

   </details>

10. Nodes keep going NotReady with "PLEG is not healthy". What does that mean and what would you check? `hard`

    <details>
    <summary>Answer</summary>

    The kubelet's pod lifecycle event generator relists all containers from the runtime periodically; if a relist takes too long (minutes), the kubelet reports itself unhealthy. Causes: the container runtime is hung or slow (containerd stuck on a bad mount or a dead container), too many containers on the node, disk I/O saturation making runtime calls slow, or the node being starved of CPU or memory because nothing was reserved for system daemons. Check `journalctl -u kubelet` and `-u containerd`, `crictl ps` response time, I/O wait and PSI on the node, and `kube-reserved`/`system-reserved` settings.

    </details>

11. How do you size and protect the control plane for a cluster that will grow from 500 to 4,000 nodes? `hard`

    <details>
    <summary>Answer</summary>

    Model the load, not the node count: watch fan-out (every kubelet watches its pods; every kube-proxy watches all EndpointSlices), write rate (pod churn, Events, Leases from every node), etcd size, and the biggest list calls from operators. Give etcd dedicated fast disks and monitor fsync, DB size and leader changes; consider moving Events to a separate etcd. Scale API servers horizontally behind a load balancer, set APF so kubelets and system controllers can't be starved, require pagination and informers from in-house controllers, and load-test at the target size with tools like kube-burner or ClusterLoader2 before you get there. And ask whether one 4,000-node cluster is really better than several smaller ones for blast radius.

    </details>

12. What breaks first when a single cluster gets very large, and how do you know you're near it? `hard`

    <details>
    <summary>Answer</summary>

    Usually not the 5,000-node limit itself. Common first limits: etcd DB size and write latency (watch `etcd_mvcc_db_total_size_in_bytes`, fsync latency), kube-proxy sync time with many Services (`kubeproxy_sync_proxy_rules_duration_seconds`), API latency on large lists (`apiserver_request_duration_seconds` by verb and resource), pod IP exhaustion in the CNI's IPAM, conntrack table size on busy nodes, and cloud API quotas for load balancers and disks. Set SLOs on API latency per the upstream scalability SLIs and alert on trends, so you see it coming months before the outage.

    </details>

13. Every deploy causes a short burst of 502s from the ingress, even with readiness probes. Explain why and fix it. `hard`

    <details>
    <summary>Answer</summary>

    Pod deletion starts two things in parallel: the kubelet sends `SIGTERM` (after any `preStop`), and the pod is removed from EndpointSlices, which ingress controllers and kube-proxy pick up a moment later. Readiness probes don't help here, because the pod is already being removed. If the app exits immediately on `SIGTERM`, the ingress still routes a few requests to it and they fail. Fix: a `preStop` sleep of a few seconds so the app keeps serving until routing updates, an app that drains on `SIGTERM` (stop accepting, finish in-flight work, close keep-alive connections), a `terminationGracePeriodSeconds` that covers sleep plus drain, and an exec-form entrypoint so `SIGTERM` reaches the app. I'd verify by watching the ingress's upstream errors during a rolling restart before and after. Same fix applies to node drains and autoscaler scale-downs, which use the same eviction path.

    </details>

14. You run 40 clusters, two minor versions behind. Plan the upgrade programme. `hard`

    <details>
    <summary>Answer</summary>

    First, the constraint: control planes move one minor at a time, kubelets can't be newer than the API server and can lag up to three minors, so two versions means two control-plane hops, and nodes can be replaced once at the end if they stay within skew. Before anything: scan for removed APIs (manifests in Git, plus `apiserver_requested_deprecated_apis` on live clusters to catch clients nobody remembers), check webhooks, operators, CNI, CSI and ingress against the target versions, and read both release notes' "urgent upgrade notes". Then order clusters by risk: dev, then a canary production cluster with real traffic, then waves, with a soak time and stop criteria (error rates, pod restart rates, API latency). Nodes go via surge or blue/green node pools with PDB-respecting drains. The staff part is making it repeatable: automate the checks, put upgrades on a quarterly calendar so the gap never reaches two versions again, and track version currency as a fleet metric.

    </details>

15. An app's replicas all landed in one zone and an AZ outage took it down. How do you stop that across the platform? `hard`

    <details>
    <summary>Answer</summary>

    For the app: a topology spread constraint on `topology.kubernetes.io/zone` with `maxSkew: 1`, and `DoNotSchedule` for things that must survive a zone loss (accepting that pods may stay Pending if a zone has no capacity), plus enough replicas that losing a third still covers peak. Spread is only checked at scheduling time, so after a zone recovers the deployment stays lopsided until pods are rescheduled; the descheduler can rebalance. Node autoscaling has to be zone-aware too, with node groups per zone or Karpenter allowed all zones, or the pods have nowhere to go. For the platform: make spread a default (cluster-level default constraints or a policy in Kyverno/Gatekeeper that warns, then blocks, multi-replica deployments without it), add a report of workloads whose replicas share a zone, and test it with a zone-drain game day.

    </details>

## Links

- Kubernetes docs: [API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/), [API Priority and Fairness](https://kubernetes.io/docs/concepts/cluster-administration/flow-control/), [scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/), [virtual IPs and service proxies](https://kubernetes.io/docs/reference/networking/virtual-ips/), [pod QoS](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/), [node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/), [large clusters](https://kubernetes.io/docs/setup/best-practices/cluster-large/), [Leases](https://kubernetes.io/docs/concepts/architecture/leases/)
- etcd: [system limits](https://etcd.io/docs/v3.6/dev-guide/limit/), [maintenance](https://etcd.io/docs/v3.6/op-guide/maintenance/), [hardware](https://etcd.io/docs/v3.6/op-guide/hardware/), [tuning](https://etcd.io/docs/v3.6/tuning/), [metrics](https://etcd.io/docs/v3.6/metrics/)
- Interfaces: [CRI API](https://github.com/kubernetes/cri-api), [CNI spec](https://www.cni.dev/docs/spec/), [Kubernetes CSI](https://kubernetes-csi.github.io/docs/)
- [The Raft consensus algorithm](https://raft.github.io/)
- Postmortem: [OpenAI, 11 December 2024](https://status.openai.com/incidents/ctrsv3lwd797)
