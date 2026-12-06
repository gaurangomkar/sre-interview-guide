# Kubernetes scenario bank

Twenty Kubernetes problems of the kind interviewers describe and on-call engineers meet. Each has a difficulty tag, the symptom as you'd hear it, and a folded answer with what to check, the likely causes and the fix. The answers are examples: an interviewer can pick a different root cause, so practise the order of checks, not the punchline.

Before this, work through [Kubernetes operations](../path/2-intermediate/kubernetes-ops.md). For a printable list of first commands, see [Kubernetes first checks](cheatsheets/kubernetes-first-checks.md). For the general method, see the [troubleshooting round](rounds/linux-troubleshooting.md).

A method that works for nearly all of them:

1. **Scope:** one pod, one Deployment, one node, one namespace or everything? Since when, and what changed?
2. **Status and events:** `kubectl get` for the state, `kubectl describe` for the events. Most answers are in the events.
3. **Follow ownership:** pod, then ReplicaSet, Deployment, node; Service, then EndpointSlice, pods.
4. **Logs last, and the right ones:** the container's (`--previous` after a crash), then the controller's or the kubelet's.

## Pods that won't start

### 1. Pending forever `easy`

A new Deployment's pods stay `Pending`.

<details>
<summary>Answer</summary>

`kubectl describe pod` and read the `FailedScheduling` event. It names the reason: `Insufficient cpu` or `memory` (requests don't fit on any node; the cluster autoscaler may be missing, capped or unable to add that node type), `node(s) had untolerated taint`, `didn't match Pod's node affinity/selector`, or `pod has unbound immediate PersistentVolumeClaims`. Fix the cause: lower over-sized requests, add capacity, add the toleration or fix the selector, or fix the PVC (scenario 14). If there's no event at all, check the scheduler is running (`kubectl get pods -n kube-system`).

</details>

### 2. ImagePullBackOff `easy`

<details>
<summary>Answer</summary>

`describe pod` gives the pull error. `not found` or `manifest unknown`: a typo or a tag that was never pushed. `unauthorized` or `denied`: missing or wrong `imagePullSecrets`, or the node's registry credentials expired. `toomanyrequests`: a registry rate limit (Docker Hub's anonymous limits are a classic) — use a mirror or authenticated pulls. Timeouts or DNS errors: the node can't reach the registry (egress, proxy, NAT). Test from the node with `crictl pull <image>`.

</details>

### 3. CreateContainerConfigError `easy`

<details>
<summary>Answer</summary>

The kubelet couldn't build the container's config, almost always because a referenced ConfigMap or Secret (or a key inside one) doesn't exist in the pod's namespace. `describe pod` names it: `secret "db-credentials" not found` or `couldn't find key PASSWORD`. Create it or fix the reference. Common after copying manifests to a new namespace or when a secrets operator hasn't synced yet. Mark references `optional: true` only if the app really works without them.

</details>

### 4. CrashLoopBackOff right after a deploy `medium`

<details>
<summary>Answer</summary>

`kubectl logs <pod> --previous` for the crashed container's output, and `describe` for the exit code. Exit 1 or a stack trace: the app failed at startup, usually config (a missing env var, a bad connection string, a migration that didn't run). Exit 137 with `OOMKilled`: memory limit (scenario 5). Exit 137 without OOM, after the liveness probe failures in events: the probe kills it before it finishes starting; add a startup probe. Exit 0 in a loop: the container's main process exits immediately (wrong command, or it daemonised itself). Mitigate with `kubectl rollout undo` while you look; [lab 04](../labs/04-crashloopbackoff/) has two bugs layered like this.

</details>

### 5. OOMKilled under load, fine at idle `medium`

<details>
<summary>Answer</summary>

`describe pod` shows `Last State: Terminated, Reason: OOMKilled, Exit Code: 137`. Decide between a leak and an undersized limit: does memory climb steadily until death regardless of load (leak; [lab 03](../labs/03-memory-leak-oomkill/)), or track traffic and plateau above the limit (undersized)? For JVM, Node or Go services, check the runtime's heap settings leave room under the limit for non-heap memory. Also check whether it's the container limit or the node running out (node OOM kills show in the node's `dmesg`, and pods can die below their own limits).

</details>

## Traffic

### 6. Service has no endpoints `easy`

<details>
<summary>Answer</summary>

`kubectl get endpointslices -l kubernetes.io/service-name=<svc>` is empty. Either the Service's selector doesn't match the pods' labels (compare `kubectl get svc <svc> -o jsonpath='{.spec.selector}'` with `kubectl get pods --show-labels`), or the pods match but aren't Ready (readiness probe failing; `describe pod` shows it). A selector typo after a refactor of labels is the most common cause.

</details>

### 7. Intermittent 502s or 503s during every deploy `medium`

<details>
<summary>Answer</summary>

Two usual causes. On startup: pods get traffic before they can serve, because there's no readiness probe or it passes too early. On shutdown: the endpoint race. When a pod is deleted, the kubelet sends SIGTERM while kube-proxy and the ingress controller are still removing it from their endpoint lists, so for a second or two traffic still arrives at a process that's exiting. Fix with a correct readiness probe, a short `preStop` sleep (a few seconds) so the pod keeps serving while it's removed, graceful shutdown in the app that drains in-flight requests, and `maxUnavailable: 0` with a sensible `maxSurge`. See [Kubernetes internals](../path/4-staff/kubernetes-internals.md) on graceful termination.

</details>

### 8. Ingress returns 504 for one path only `medium`

<details>
<summary>Answer</summary>

The ingress or gateway reached a backend that didn't answer in time. Check the backend Service for that path has endpoints, then hit a backend pod directly with `kubectl port-forward` to see its own latency. If the app is slow on that path (a heavy query, a slow dependency), the fix is there. If the app answers quickly directly, compare the proxy's timeout settings for that route (annotations or route policy) with the app's, and check the ingress controller's logs for upstream timeouts.

</details>

### 9. DNS lookups from pods are slow, sometimes 5 seconds `hard`

<details>
<summary>Answer</summary>

Pods get `ndots:5` and a search list in `/etc/resolv.conf` ([DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)), so a name like `api.example.com` (two dots) is first tried with each search suffix, multiplying queries to CoreDNS. 5-second delays usually mean a lost UDP packet and a resolver timeout, historically from a conntrack race on parallel A and AAAA queries. Check CoreDNS pods' CPU and errors, then test from a pod with `time nslookup api.example.com`. Fixes: use fully qualified names with a trailing dot for external hosts, lower `ndots` in the pod's `dnsConfig`, scale CoreDNS, run NodeLocal DNSCache. [Lab 01](../labs/01-dns-failure/) and [networking internals](../path/4-staff/networking-internals.md) go deeper.

</details>

### 10. A NetworkPolicy was added but traffic still flows `medium`

<details>
<summary>Answer</summary>

First, does the cluster's network plugin enforce NetworkPolicy at all? Kubernetes accepts the object either way, and without an implementing plugin it has no effect ([network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/)). If it does, check the policy's `podSelector` actually selects the target pods (labels), the policy is in the target's namespace, and `policyTypes` includes the direction you meant. Remember policies only add allowances once something selects the pod; an `allow-all` policy elsewhere selecting the same pods wins. Test from a pod that should be blocked.

</details>

## Rollouts and scaling

### 11. `kubectl rollout status` hangs; no new pods appear `medium`

<details>
<summary>Answer</summary>

No pods at all means the ReplicaSet can't create them, and the pod has nothing to describe. Describe the new ReplicaSet: `FailedCreate` events say why. Common: `exceeded quota` (the namespace's ResourceQuota), a Pod Security Admission rejection (`violates PodSecurity "restricted"`), or an admission webhook denying or timing out. The Deployment's `ReplicaFailure` condition carries the same message. [Kubernetes operations](../path/2-intermediate/kubernetes-ops.md#sharing-a-cluster-namespaces-quotas-and-limits) shows a real quota rejection.

</details>

### 12. HPA shows `<unknown>` and never scales `easy`

<details>
<summary>Answer</summary>

`kubectl describe hpa` shows the reason. `<unknown>` for CPU means no metrics: metrics-server missing or failing, or the pods have no CPU request (utilisation is a percentage of the request). For custom metrics, the adapter (Prometheus Adapter, KEDA) isn't serving the metric name the HPA asks for. Also check `maxReplicas` and whether new pods are stuck Pending for lack of nodes.

</details>

### 13. Cluster autoscaler doesn't add nodes for Pending pods `hard`

<details>
<summary>Answer</summary>

The autoscaler only adds a node if a node from one of its groups would let the pod schedule. Check its logs or status ConfigMap for "pod didn't trigger scale-up" and the reason: the pod requests more than any node type offers, a node selector or affinity matches no group, the group is at its max size, the cloud has no capacity for that instance type in the zone, or a volume is pinned to a zone where the group can't add nodes. Fix the pod's constraints, raise limits, or add a node group that fits.

</details>

## Storage

### 14. PVC stuck Pending `medium`

<details>
<summary>Answer</summary>

`kubectl describe pvc`. No default StorageClass and none named: nothing provisions it. The provisioner (CSI driver) isn't running or lacks cloud permissions: its controller logs show the error. `WaitForFirstConsumer` binding mode: the PVC stays Pending until a pod using it is scheduled, which is normal. Requested size or access mode the class can't provide (`ReadWriteMany` on block storage) also stalls it.

</details>

### 15. Pod stuck ContainerCreating with "Multi-Attach error" `medium`

<details>
<summary>Answer</summary>

A `ReadWriteOnce` volume is still attached to another node, usually because the old pod's node died or is shutting down and the volume hasn't been detached. Check `kubectl get volumeattachments` and the old node's state. The attach-detach controller waits before force-detaching from an unreachable node to avoid two writers. If the old node is definitely gone, deleting the node object (or the old pod with the node confirmed dead) lets it proceed. For StatefulSets this is why a node failure means a few minutes of downtime per replica.

</details>

## Nodes and control plane

### 16. Pods evicted with DiskPressure `medium`

<details>
<summary>Answer</summary>

The kubelet evicts pods when node filesystem or image filesystem free space crosses its eviction thresholds. `kubectl describe node` shows the `DiskPressure` condition; evicted pods say `The node was low on resource: ephemeral-storage`. Find the consumer on the node: container logs not rotated, an app writing to its writable layer or an `emptyDir`, or old images piling up. Set `ephemeral-storage` requests and limits so one pod can't fill the node, and make sure log rotation and image garbage collection are working.

</details>

### 17. Node NotReady after a maintenance window `medium`

<details>
<summary>Answer</summary>

`kubectl describe node` shows when the kubelet stopped posting status. On the node: `systemctl status kubelet` and `journalctl -u kubelet -e`. Common after maintenance: the container runtime didn't start, swap was re-enabled, the disk is full, the kubelet's client certificate expired (kubeadm client certificates expire after one year unless renewed, [kubeadm certs](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-certs/)), the clock is wrong so TLS fails, or the CNI plugin's config is missing so the node reports `NetworkPluginNotReady`.

</details>

### 18. Nobody can create or update pods, cluster-wide `hard`

<details>
<summary>Answer</summary>

Look at the error: if it mentions `failed calling webhook`, an admission webhook (policy engine, sidecar injector, cert manager) is down or timing out, and with the default `failurePolicy: Fail` the API server rejects every request it matches ([admission webhooks](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)). Fix the webhook's pods, or as an emergency, narrow or delete the `ValidatingWebhookConfiguration`/`MutatingWebhookConfiguration`. If the error is `etcdserver: mvcc: database space exceeded`, etcd hit its quota ([lab 10](../labs/10-etcd-nospace/)). Prevention: exclude `kube-system` from webhooks with a namespace selector, run webhooks with several replicas and PDBs, and alert on webhook latency and errors.

</details>

### 19. A namespace is stuck Terminating `hard`

<details>
<summary>Answer</summary>

Deleting a namespace waits for every object in it to be deleted, and some can't be: a resource with a finalizer whose controller is gone (an uninstalled operator), or an aggregated API (`kubectl get apiservices` shows one `False`) so the namespace controller can't list everything. `kubectl get namespace <ns> -o yaml` shows the conditions naming what's stuck. Fix the cause: reinstall the controller long enough to clean up, or fix or remove the broken APIService. Removing finalizers by hand works but can leave cloud resources (load balancers, disks) behind, so check what they guarded first.

</details>

## Releases

### 20. `helm upgrade` fails with "another operation (install/upgrade/rollback) is in progress" `medium`

<details>
<summary>Answer</summary>

A previous Helm operation was interrupted (CI job killed, timeout, laptop closed) and left the release in a `pending-upgrade` or `pending-install` state. `helm history <release>` shows it. Usually `helm rollback <release> <last-deployed-revision>` clears it. If that fails, the pending revision's release Secret (`sh.helm.release.v1.<name>.v<N>`) can be deleted, carefully, after checking what's actually running. Prevent it with `--wait --timeout` in CI and by never running two pipelines for the same release at once.

</details>

## How to practise

- With a partner: they pick a scenario and a root cause, and answer your commands with plausible output.
- Alone: break your own kind cluster in each of these ways (most take one command), then find it cold the next day.
- Out loud: for each, say the first three commands and what result would send you down each branch.
