# Kubernetes operations: kubectl, access, packaging and day-2 work

Part of the [Kubernetes track](../../tracks/kubernetes.md). **Prerequisites:** [containers](containers.md) and the concepts on the [Kubernetes](kubernetes.md) page. This page is the hands-on half: you build a cluster on your laptop, deploy to it, lock it down, package an app with Helm and Kustomize, and do the routine work (rollouts, drains, quotas) that fills a platform engineer's week.

Every command and manifest here was run on a kind cluster with Kubernetes 1.37, kubectl 1.37 and Helm 4.3.

**Time:** 15-20 hours.

## Your first cluster and deployment

```bash
kind create cluster --name dev            # one-node cluster in a Docker container
kubectl get nodes
kubectl create namespace shop
kubectl -n shop create deployment web --image=nginx:1.29 --replicas=2
kubectl -n shop expose deployment web --port=80
kubectl -n shop rollout status deploy/web
kubectl -n shop get deploy,rs,pods,svc -o wide
```

What you get, and how the pieces connect:

```text
deployment.apps/web   2/2   ...   SELECTOR app=web
replicaset.apps/web-689b9bdbdd   2   2   2   ...   app=web,pod-template-hash=689b9bdbdd
pod/web-689b9bdbdd-bts9d   1/1   Running   10.244.0.6
pod/web-689b9bdbdd-djpdv   1/1   Running   10.244.0.5
service/web   ClusterIP   10.96.87.208   80/TCP   app=web
```

The Deployment owns a ReplicaSet, which owns the pods. The Service selects pods by the label `app=web`, and its EndpointSlice lists their IPs (`kubectl -n shop get endpointslices` showed `10.244.0.6,10.244.0.5`). Delete a pod and the ReplicaSet makes a new one; that's the reconcile loop in action.

### From imperative to declarative

`kubectl create` is fine for learning. In real work you keep YAML in Git and `kubectl apply` it, so the cluster matches what's reviewed. Generate a starting point instead of typing from memory:

```bash
kubectl create deployment api --image=nginx:1.29 --dry-run=client -o yaml > deployment.yaml
kubectl explain deployment.spec.strategy.rollingUpdate     # field docs from the API server
kubectl apply -f deployment.yaml
kubectl diff -f deployment.yaml          # what would change; exit code 1 if anything would
```

A production-shaped Deployment has requests and limits, probes, and runs as non-root:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  namespace: shop
spec:
  replicas: 3
  selector:
    matchLabels: {app: api}
  template:
    metadata:
      labels: {app: api}
    spec:
      securityContext:
        runAsNonRoot: true
      containers:
        - name: api
          image: ghcr.io/example/api:1.4.2     # a pinned tag, never :latest
          ports:
            - containerPort: 8080
          resources:
            requests: {cpu: 100m, memory: 128Mi}
            limits: {memory: 256Mi}
          readinessProbe:
            httpGet: {path: /ready, port: 8080}
            periodSeconds: 5
          livenessProbe:
            httpGet: {path: /healthz, port: 8080}
            periodSeconds: 10
            failureThreshold: 3
```

## kubectl by object

The commands you'll use most, grouped by what you're looking at.

**Anything**

```bash
kubectl get <kind> [-n ns | -A] [-o wide|yaml|json] [-l app=web] [-w]
kubectl describe <kind> <name>                 # spec, status and recent events
kubectl events --for deployment/web            # events for one object
kubectl get pods -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.podIP}{"\n"}{end}'
kubectl get pods -o custom-columns=NAME:.metadata.name,RESTARTS:.status.containerStatuses[0].restartCount
kubectl api-resources                          # every kind the cluster knows, with short names
kubectl config get-contexts; kubectl config use-context <ctx>   # which cluster you're pointing at
```

Check the context before anything destructive. Many teams put the context in their shell prompt for that reason.

**Pods**

```bash
kubectl logs <pod> [-c container] [--previous] [-f] [--since=10m]
kubectl exec -it <pod> -- sh
kubectl debug -it <pod> --image=busybox:1.37 --target=<container>   # ephemeral container sharing the process namespace
kubectl port-forward pod/<pod> 8080:8080
kubectl delete pod <pod>                        # the controller replaces it
```

`kubectl debug --target` is how you get a shell next to a distroless container that has no shell. On the test cluster, `ps` inside the debug container showed nginx's worker processes from the target container.

**Deployments**

```bash
kubectl rollout status deploy/web
kubectl set image deploy/web nginx=nginx:1.29-alpine
kubectl rollout history deploy/web
kubectl rollout undo deploy/web [--to-revision=1]
kubectl rollout restart deploy/web              # new pods, same spec (picks up changed Secrets used as env vars)
kubectl scale deploy/web --replicas=5
kubectl rollout pause|resume deploy/web
```

A rolling update creates a new ReplicaSet and shifts pods across, limited by `maxSurge` and `maxUnavailable`, both 25% by default ([Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)).

**Services and networking**

```bash
kubectl get svc,endpointslices -n shop
kubectl get endpointslices -l kubernetes.io/service-name=web
kubectl run tmp --rm -it --image=busybox:1.37 --restart=Never -- wget -qO- -T 3 http://web.shop
kubectl get ingress,gateway,httproute -A
kubectl get networkpolicy -n shop
```

**Nodes**

```bash
kubectl get nodes -o wide
kubectl describe node <node>          # conditions, capacity, allocated requests, taints
kubectl cordon <node>                 # no new pods
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data   # evict pods, respecting PDBs
kubectl uncordon <node>
kubectl top nodes; kubectl top pods   # needs metrics-server
```

**Config and storage**

```bash
kubectl create configmap app-config --from-file=config.yaml --dry-run=client -o yaml
kubectl create secret generic db --from-literal=password=... --dry-run=client -o yaml
kubectl get pvc,pv -A
kubectl get storageclass
```

**The cluster itself**

```bash
kubectl get --raw '/readyz?verbose'        # API server health checks
kubectl get pods -n kube-system
kubectl version
```

## Access control: RBAC and service accounts

Every request to the API server is authenticated (who are you?) and then authorised (may you do this?). RBAC is the usual authoriser. Its objects:

- **Role:** a list of allowed verbs on resources, in one namespace. **ClusterRole:** the same, cluster-wide or reusable. Permissions only add; there are no deny rules ([RBAC docs](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)).
- **RoleBinding:** grants a Role (or a ClusterRole, limited to the binding's namespace) to users, groups or service accounts. **ClusterRoleBinding:** grants a ClusterRole everywhere.
- **ServiceAccount:** the identity a pod runs as. Its token is mounted into the pod and used to call the API.

A CI deployer that can update Deployments and read pod logs in `shop`, and nothing else:

```yaml
apiVersion: v1
kind: ServiceAccount
metadata: {name: deployer, namespace: shop}
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: {name: deploy-manager, namespace: shop}
rules:
  - apiGroups: ["apps"]
    resources: ["deployments"]
    verbs: ["get", "list", "watch", "update", "patch"]
  - apiGroups: [""]
    resources: ["pods", "pods/log"]
    verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata: {name: deployer-can-deploy, namespace: shop}
subjects:
  - kind: ServiceAccount
    name: deployer
    namespace: shop
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: deploy-manager
```

Test it without logging in as it:

```bash
kubectl -n shop auth can-i patch deployments --as=system:serviceaccount:shop:deployer    # yes
kubectl -n shop auth can-i delete deployments --as=system:serviceaccount:shop:deployer   # no
kubectl -n shop auth can-i get secrets --as=system:serviceaccount:shop:deployer          # no
kubectl -n default auth can-i patch deployments --as=system:serviceaccount:shop:deployer # no
kubectl -n shop auth can-i --list --as=system:serviceaccount:shop:deployer
```

Those four answers are what the test cluster returned. Things to know:

- `get` or `list` on Secrets lets you read every secret in scope. Treat it like admin.
- Permission to create pods in a namespace is, in practice, permission to use any service account and mount any secret in that namespace.
- `cluster-admin` bound to a CI system or a broad group is the most common finding in cluster audits.
- Pods that don't call the API should set `automountServiceAccountToken: false`.

## Sharing a cluster: namespaces, quotas and limits

- **ResourceQuota** caps the total a namespace can request (CPU, memory, pod count, PVCs, LoadBalancers).
- **LimitRange** sets per-container defaults and bounds, so a pod without requests gets sensible ones.

```yaml
apiVersion: v1
kind: ResourceQuota
metadata: {name: team-quota, namespace: shop}
spec:
  hard:
    requests.cpu: "2"
    requests.memory: 2Gi
    limits.memory: 4Gi
    pods: "10"
---
apiVersion: v1
kind: LimitRange
metadata: {name: defaults, namespace: shop}
spec:
  limits:
    - type: Container
      defaultRequest: {cpu: 100m, memory: 128Mi}
      default: {memory: 256Mi}
```

Once a quota covers CPU or memory, pods must declare requests for them or be rejected; a LimitRange with defaults avoids that ([resource quotas](https://kubernetes.io/docs/concepts/policy/resource-quotas/)).

What a quota rejection looks like matters, because it's easy to miss. On the test cluster, a Deployment asking for 3 CPUs in a namespace with a 2-CPU quota was created without error and its pods simply never appeared. `kubectl rollout status` timed out. The reason was only in the ReplicaSet's events:

```text
Warning  FailedCreate  replicaset-controller  Error creating: pods "big-8bbb6f5cd-tpst4" is forbidden:
  exceeded quota: team-quota, requested: requests.cpu=3, used: requests.cpu=100m, limited: requests.cpu=2
```

So when a Deployment shows `0/1` and there are no pods at all to describe, describe the ReplicaSet.

## Network policy

By default every pod can reach every other pod. A NetworkPolicy selects pods and lists what may reach them (ingress) or what they may reach (egress). Once any policy selects a pod for a direction, everything not allowed in that direction is denied.

```yaml
# deny all ingress to every pod in the namespace
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: default-deny-ingress, namespace: shop}
spec:
  podSelector: {}
  policyTypes: ["Ingress"]
---
# then allow only frontend pods to reach web on port 80
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: web-from-frontend, namespace: shop}
spec:
  podSelector:
    matchLabels: {app: web}
  ingress:
    - from:
        - podSelector:
            matchLabels: {role: frontend}
      ports:
        - port: 80
```

A trap worth knowing from experience: on the kind cluster used to test this page, both policies were accepted and had no effect; a pod without the `frontend` label could still reach `web`. The Kubernetes docs are explicit that creating a NetworkPolicy without a network plugin that implements it does nothing ([network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/)). Calico and Cilium enforce them. Always test a policy from a pod that should be blocked.

Default-deny egress also blocks DNS. Allow UDP and TCP 53 to the cluster DNS pods, or nothing resolves.

## Pod security

Pod Security Admission applies one of three levels from the Pod Security Standards to a namespace: `privileged`, `baseline` or `restricted` ([Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/)). Turn it on with labels:

```bash
kubectl label ns shop pod-security.kubernetes.io/enforce=baseline \
                      pod-security.kubernetes.io/warn=restricted
```

`warn` and `audit` modes let you see what would break before you enforce.

## Packaging: Helm and Kustomize

Raw YAML gets repetitive across environments. Two tools dominate, and many teams use both.

### Helm

A **chart** is templated YAML plus a `values.yaml` of defaults. A **release** is one installed copy of a chart, with numbered revisions.

```bash
helm create demo                       # scaffold: Chart.yaml, values.yaml, templates/
helm template demo ./demo --set replicaCount=2    # render locally, change nothing
helm install demo ./demo -n web --create-namespace --wait
helm upgrade demo ./demo -n web --set replicaCount=3 --wait
helm history demo -n web
helm rollback demo 1 -n web --wait
helm get values demo -n web --all      # what the release is actually running with
helm list -A
```

On the test cluster, `helm history` after the rollback showed revision 3, "Rollback to 1": a rollback is a new revision, not a rewind. Helm stores each revision as a Secret of type `helm.sh/release.v1` in the release's namespace (`sh.helm.release.v1.demo.v1`, `.v2`, `.v3`), so deleting those Secrets makes Helm forget the release.

Operational habits: pin chart versions; render with `helm template` and review the diff in CI (the helm-diff plugin helps); always `--wait` with a timeout so a failed rollout fails the pipeline; and keep values files in Git, not `--set` flags in someone's shell history.

### Kustomize

Kustomize patches plain YAML instead of templating it, and it's built into kubectl (`kubectl apply -k`). A **base** holds the common manifests and **overlays** change them per environment.

```text
kz/
  base/
    deployment.yaml
    service.yaml
    kustomization.yaml      # resources: [deployment.yaml, service.yaml]
  overlays/prod/
    kustomization.yaml
```

```yaml
# overlays/prod/kustomization.yaml
namespace: shop-prod
resources:
  - ../../base
images:
  - name: nginx
    newTag: 1.29-alpine
patches:
  - target: {kind: Deployment, name: api}
    patch: |-
      - op: replace
        path: /spec/replicas
        value: 3
```

```bash
kubectl kustomize overlays/prod      # render
kubectl apply -k overlays/prod
kubectl diff -k overlays/prod        # exit 0 = no change, 1 = changes
```

Changing the patch to 4 replicas and running `kubectl diff -k` showed exactly `-  replicas: 3` / `+  replicas: 4`, with exit code 1. That exit code is what a drift check in CI keys on.

**Which one?** Helm when you're distributing an app for others to install with many options, or consuming third-party software (most vendors ship charts). Kustomize for your own services where environments differ by a few fields. GitOps tools (Argo CD, Flux) run either.

## Operators and custom resources

A **CustomResourceDefinition** (CRD) adds a new kind to the API, for example `PostgresCluster`. An **operator** is a controller that watches those resources and does the work a human operator would: create the StatefulSet, configure replication, take backups, run the failover. The Kubernetes docs describe operators as software extensions that use custom resources to manage applications, following the control-loop principle ([operator pattern](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)).

```bash
kubectl get crds
kubectl api-resources --api-group=postgres-operator.crunchydata.com   # example group
kubectl get postgresclusters -A
kubectl describe postgrescluster main -n db          # status and conditions written by the operator
kubectl logs -n postgres-operator deploy/pgo         # the operator's own logs
```

Running operators well: the operator is now part of your data path's control plane. Check how it behaves when it's down (does the database keep running?), pin its version, read its upgrade notes, and know which manual steps it can't do. A CRD deleted by mistake deletes every custom resource of that kind, and with them, often, what they manage.

## Day-2 work

### Node maintenance

```bash
kubectl cordon node-1
kubectl drain node-1 --ignore-daemonsets --delete-emptydir-data --timeout=10m
# patch, reboot or replace the node
kubectl uncordon node-1
```

`drain` evicts pods through the Eviction API, which respects PodDisruptionBudgets ([safely drain a node](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/)). A drain that hangs is usually a PDB that allows zero disruptions (for example `minAvailable` equal to the replica count) or a single-replica app with a PDB.

### Cluster upgrades

The order: read the release notes and deprecated APIs, upgrade the control plane one minor version at a time, then node pools (surge new nodes, drain old ones), then add-ons. Check workloads for removed API versions before, not after. The [Kubernetes internals page](../4-staff/kubernetes-internals.md) covers version skew rules.

### Capacity hygiene

- Requests should reflect real usage. Compare requests with actual use per namespace; big gaps waste nodes, and requests below use cause noisy neighbours and evictions.
- Memory limit equal to request for important workloads (no overcommit). CPU limits are a debate; throttling is the cost (see [lab 08](../../labs/08-cpu-throttling/)).
- PriorityClasses so critical system pods win when the cluster is full.

## Exercises

Use a kind cluster. Solutions were checked on one.

1. Create a namespace `shop` with a two-replica nginx Deployment and a Service. Prove the Service routes to both pods.

   <details>
   <summary>Solution</summary>

   ```bash
   kubectl create ns shop
   kubectl -n shop create deployment web --image=nginx:1.29 --replicas=2
   kubectl -n shop expose deployment web --port=80
   kubectl -n shop get endpointslices -l kubernetes.io/service-name=web   # two IPs
   kubectl -n shop run tmp --rm -it --image=busybox:1.37 --restart=Never -- wget -qO- http://web
   ```

   The EndpointSlice lists both pod IPs; compare with `kubectl -n shop get pods -o wide`.

   </details>

2. Roll out a new image, then roll it back, and show the revision history.

   <details>
   <summary>Solution</summary>

   `kubectl -n shop set image deploy/web nginx=nginx:1.29-alpine`, `kubectl -n shop rollout status deploy/web`, `kubectl -n shop rollout history deploy/web` (revisions 1 and 2), `kubectl -n shop rollout undo deploy/web`. Add `kubectl annotate deploy/web kubernetes.io/change-cause="..."` before each change if you want the history's CHANGE-CAUSE column filled in.

   </details>

3. Give a service account permission to restart Deployments in `shop` and nothing else. Prove it can't read Secrets.

   <details>
   <summary>Solution</summary>

   `kubectl rollout restart` patches the Deployment, so the Role needs `get` and `patch` on `deployments` in the `apps` group. Use the RBAC example above with only those verbs. Check with `kubectl -n shop auth can-i patch deployments --as=system:serviceaccount:shop:deployer` (yes) and `... get secrets ...` (no).

   </details>

4. Add a quota of 2 CPUs to `shop`, then create a Deployment requesting 3. What happens, and where do you see why?

   <details>
   <summary>Solution</summary>

   The Deployment is created, but no pods appear and `rollout status` hangs. `kubectl -n shop describe rs -l app=<name>` shows `FailedCreate ... exceeded quota: team-quota, requested: requests.cpu=3 ... limited: requests.cpu=2`. The Deployment's `ReplicaFailure` condition carries the same message: `kubectl get deploy <name> -o jsonpath='{.status.conditions[?(@.type=="ReplicaFailure")].message}'`.

   </details>

5. Write a default-deny ingress policy for `shop` and a rule that lets only `role=frontend` pods reach `web`. How do you prove it works?

   <details>
   <summary>Solution</summary>

   Use the two policies above. Prove it from both sides: from a pod labelled `role=frontend`, `wget -T 3 http://web` must succeed; from a pod without the label it must time out. If both succeed, your CNI doesn't enforce NetworkPolicy (as happened on the kind test cluster); install Calico or Cilium, or test on a cluster that does.

   </details>

6. Scaffold a Helm chart, install it, upgrade it to 3 replicas, roll back, and explain the history.

   <details>
   <summary>Solution</summary>

   `helm create demo`, `helm install demo ./demo -n web --create-namespace --wait`, `helm upgrade demo ./demo -n web --set replicaCount=3 --wait`, `helm rollback demo 1 -n web --wait`, `helm history demo -n web`. The history has three revisions: install, upgrade, and "Rollback to 1". Rolling back creates a new revision with the old revision's manifests and values.

   </details>

7. Build a Kustomize base and a prod overlay that changes the namespace, the image tag and the replica count. How would CI detect drift between Git and the cluster?

   <details>
   <summary>Solution</summary>

   Use the layout above. In CI, run `kubectl diff -k overlays/prod` against the cluster on a schedule; exit code 0 means no drift, 1 means a difference (someone changed something by hand, or a merge wasn't applied), and anything higher is an error. GitOps controllers do the same continuously and can revert drift.

   </details>

8. A node needs a kernel patch. Drain it safely. The drain hangs on one pod; what do you check?

   <details>
   <summary>Solution</summary>

   `kubectl cordon`, then `kubectl drain node --ignore-daemonsets --delete-emptydir-data --timeout=10m`. If it hangs, the output names the pod and says the eviction would violate a disruption budget. `kubectl get pdb -A` shows `ALLOWED DISRUPTIONS 0`: often a PDB with `minAvailable` equal to replicas, or the other replicas aren't Ready so nothing can be spared. Fix the PDB or the unhealthy replicas; don't force-delete unless you've accepted the outage for that app.

   </details>

## Checkpoint: you can now

- build a local cluster, deploy, expose, scale, roll out and roll back with kubectl
- move from imperative commands to reviewed YAML with `apply` and `diff`
- find anything with `get`, `describe`, `events`, jsonpath and custom columns, and debug distroless pods with `kubectl debug`
- write least-privilege RBAC and test it with `auth can-i`
- share a cluster safely with namespaces, quotas, LimitRanges, NetworkPolicies and Pod Security Admission
- package an app with Helm and with Kustomize, and say when to use each
- explain what an operator is and how to run one safely
- drain nodes, plan an upgrade and keep requests honest

**Next:** the [Kubernetes scenario bank](../../interview/kubernetes-scenarios.md), the Kubernetes labs ([01](../../labs/01-dns-failure/), [03](../../labs/03-memory-leak-oomkill/), [04](../../labs/04-crashloopbackoff/), [06](../../labs/06-bad-deploy-rollback/)), then [Kubernetes internals](../4-staff/kubernetes-internals.md).
