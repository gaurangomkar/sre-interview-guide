# Kubernetes

Part of the [Kubernetes track](../../tracks/kubernetes.md). This page covers the concepts; [Kubernetes operations](kubernetes-ops.md) is the hands-on half, and the [scenario bank](../../interview/kubernetes-scenarios.md) is for practice.

Learn it after Linux and containers, not before. A common line on r/kubernetes: "before you even think about learning K8s you better be intimately familiar with linux… then move to containers then K8s" ([thread](https://www.reddit.com/r/kubernetes/comments/1eyjlog/kubernetes_advice/)).

> **Staff depth:** for what happens underneath and staff-level interview questions, see [Kubernetes internals](../4-staff/kubernetes-internals.md).

## What to understand

### Objects you'll use every week

- **Pod:** one or more containers sharing a network namespace and volumes.
- **Deployment / ReplicaSet:** desired number of pods, rolling updates, rollback (`kubectl rollout undo`).
- **StatefulSet:** stable identity and storage, for databases and the like.
- **DaemonSet:** one pod per node (log shippers, node agents).
- **Service:** stable virtual IP and DNS name in front of pods chosen by a **label selector**. Types: ClusterIP, NodePort, LoadBalancer. A Service with the wrong selector has no endpoints.
- **Ingress / Gateway API:** HTTP routing from outside into Services. Gateway API is the newer, more expressive option. The community ingress-nginx controller, which many tutorials still use, is being retired: best-effort maintenance ended in March 2026 with no further releases or security fixes ([Kubernetes blog](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)). Expect a "how would you migrate off it" question; [Gateway API](https://gateway-api.sigs.k8s.io/) is the usual answer.
- **ConfigMap / Secret:** config and credentials. Secrets are base64, not encrypted, unless you set up encryption at rest.
- **Probes:** readiness (should this pod get traffic?), liveness (should it be restarted?), startup. A bad liveness probe causes restart loops; a bad readiness probe silently removes pods from the Service.
- **Requests and limits:** requests drive scheduling; limits drive throttling and OOM kills.
- **HPA:** scale replicas on a metric. Utilisation is a percentage of the **request**, so no request means no CPU-based scaling.
- **PodDisruptionBudget:** how many pods may be down during voluntary disruption (node drains, upgrades).

### How it works underneath

- Control plane: API server, etcd, scheduler, controller manager. Everything is "desired state in etcd, controllers reconcile".
- Node: kubelet, container runtime, kube-proxy (or an eBPF CNI).
- Pod networking: every pod gets an IP; the CNI plugin makes that work.
- Cluster DNS (CoreDNS): `service.namespace.svc.cluster.local`.
- Scheduling: requests, node affinity, taints and tolerations, topology spread.

### Debugging, in order

1. `kubectl get pods -o wide` → status, restarts, node.
2. `kubectl describe pod` → events (image pull errors, failed scheduling, probe failures, OOMKilled).
3. `kubectl logs` and `kubectl logs --previous` (the crashed container's logs).
4. `kubectl get endpointslices -l kubernetes.io/service-name=<svc>` → is the Service pointing at anything? The older `kubectl get endpoints` still works but the v1 Endpoints API is deprecated since Kubernetes 1.33 and prints a warning ([Kubernetes blog](https://kubernetes.io/blog/2025/04/24/endpoints-deprecation/)).
5. `kubectl exec` / `kubectl debug` → test DNS and connectivity from inside.
6. `kubectl describe node` → conditions and allocated resources.

### Statuses worth knowing cold

| You see | First check |
|---|---|
| `CrashLoopBackOff` | `logs --previous`, exit code, recent config change |
| `OOMKilled` / exit 137 | memory limit vs actual usage, leak vs undersized limit |
| `ImagePullBackOff` | image name/tag, registry credentials, network to registry |
| `Pending` | `describe` events: insufficient resources, taints, affinity, PVC not bound |
| Service has no endpoints | selector labels vs pod labels; are pods Ready? |
| Node `NotReady` | kubelet running? node network? disk/memory pressure? |
| Node `MemoryPressure` / `DiskPressure` | which pods are using it; kubelet will start evicting |

A LinkedIn post by Aditya Jaiswal on node conditions (NotReady, MemoryPressure and the first check for each) is the kind of thing interviewers ask; the table above covers the same ground.

## Labs

1. kind or k3s cluster. Deploy your app with requests, limits, probes, a Service and an Ingress or a Gateway (Envoy Gateway, Cilium or another Gateway API implementation).
2. Break the Service selector. Find it using only `kubectl`.
3. Set the readiness probe to a path that 404s. Notice the pods run but get no traffic.
4. Set the liveness probe too aggressive. Watch restarts climb.
5. Set the memory limit below what the app needs. Find `OOMKilled` in `describe`.
6. Fill a node's disk (in kind, inside the node container) until `DiskPressure` and evictions start.
7. Add an HPA on CPU and load test. Then remove the CPU request and see why it stops working.
8. Stretch: [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way).

## Self-check questions

1. Why did this pod get OOMKilled with exit 137? `medium`

   <details>
   <summary>Answer</summary>

   The container's memory use reached its `limits.memory`, and the kernel OOM killer sent SIGKILL (128 + 9 = 137). Check `kubectl describe pod` for `Last State: Terminated, Reason: OOMKilled`. Then decide: is it a leak (memory climbs until it dies, see [lab 03](../../labs/03-memory-leak-oomkill/)) or a limit set too low for normal peak use? For JVMs and similar runtimes, check that the heap settings fit inside the limit with room for everything else. A node-level OOM can also kill pods that are under their limits if the node runs out of memory.

   </details>

2. The Service has endpoints but `curl` to it hangs. Which layers do you check, in order? `medium`

   <details>
   <summary>Answer</summary>

   Endpoints exist, so selectors match and pods are Ready. Then: can you reach a pod IP directly on the target port (`kubectl exec` into another pod and curl the pod IP)? If not, the app isn't listening on that port, or it's bound to 127.0.0.1. If pod IP works but the Service IP doesn't, check the Service's `targetPort`, then NetworkPolicies, then kube-proxy (its logs and iptables or nftables rules on the node). Check DNS separately with `nslookup`. A hang rather than "refused" points at policy or routing dropping packets.

   </details>

3. NotReady vs MemoryPressure: what's the first thing you check for each? `medium`

   <details>
   <summary>Answer</summary>

   NotReady: the kubelet stopped reporting. Check the node's conditions and whether the kubelet and container runtime are running (`systemctl status kubelet`, `journalctl -u kubelet`), then network to the API server. MemoryPressure: the node is low on memory and evicting pods. Check which pods use the most memory and whether their requests are honest; overcommitted limits are the usual cause.

   </details>

4. Readiness vs liveness probe. What goes wrong if you mix them up? `medium`

   <details>
   <summary>Answer</summary>

   Readiness decides whether a pod gets traffic; failing it removes the pod from Service endpoints without restarting it. Liveness decides whether to restart the container. If you use a liveness probe where you meant readiness, a dependency outage or a slow start makes the kubelet restart every pod, turning a slowdown into an outage. If readiness is missing or too weak, broken pods get traffic ([lab 06](../../labs/06-bad-deploy-rollback/)). Keep liveness cheap and local to the process.

   </details>

5. Why might an HPA never scale up? `medium`

   <details>
   <summary>Answer</summary>

   No metrics (metrics-server not installed, or the custom metric isn't available, so `kubectl describe hpa` shows `unknown`); pods with no CPU requests, so utilisation can't be calculated; `maxReplicas` already reached; the metric never crosses the target because the bottleneck is elsewhere (a database, not CPU); or new pods stay Pending because the cluster has no room and the cluster autoscaler is missing or capped.

   </details>

6. What happens to running pods if the control plane goes down? `medium`

   <details>
   <summary>Answer</summary>

   They keep running. The kubelet manages local containers and restarts them, and kube-proxy's existing rules keep routing. What stops: anything needing the API server. No new scheduling, no rescheduling if a node dies, no scaling, no deploys, no new Service endpoints. If the control plane is down for long enough, nodes can't renew their leases, but there's nothing running to act on that until it comes back.

   </details>

## Links

- [Kubernetes tutorials](https://kubernetes.io/docs/tutorials/).
- [Debug pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/) and [debug Services](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/) (official, and very good).
- [Node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/).
- [kind](https://kind.sigs.k8s.io/), [k3s](https://k3s.io/), [Play with Kubernetes](https://labs.play-with-k8s.com/).
- [roadmap.sh Kubernetes](https://roadmap.sh/pdfs/roadmaps/kubernetes.pdf) as a checklist.
