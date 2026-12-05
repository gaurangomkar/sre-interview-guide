# Kubernetes first checks

```bash
kubectl get pods -o wide                 # status, restarts, node
kubectl describe pod <pod>               # events, last state, exit code, reason
kubectl logs <pod> --previous            # logs from the crashed container
kubectl get endpointslices -l kubernetes.io/service-name=<svc>   # does the Service point at anything?
kubectl get events --sort-by=.lastTimestamp
kubectl describe node <node>             # conditions, allocated resources
kubectl top pods --sort-by=memory        # needs metrics-server
kubectl rollout history deploy/<name>
kubectl rollout undo deploy/<name>
kubectl debug -it <pod> --image=busybox  # ephemeral debug container
```

| Symptom | First check | Common causes |
|---|---|---|
| CrashLoopBackOff | `logs --previous`, exit code | bad config/secret, missing dependency, app bug, liveness too aggressive |
| OOMKilled / 137 | `describe` → Last State | limit too low, memory leak |
| ImagePullBackOff | `describe` events | wrong tag, registry auth, no route to registry |
| Pending | `describe` events | not enough CPU/memory, taints, affinity, PVC unbound |
| Running but no traffic | `get endpointslices`, readiness | selector/label mismatch, readiness failing |
| Service works by IP, not name | DNS from a pod | CoreDNS down, `ndots`/search domains, network policy |
| Node NotReady | kubelet status and logs on the node | kubelet/runtime down, node network, certs |
| Node MemoryPressure | top pods on that node | pods without limits, leaks; evictions coming |
| Node DiskPressure | images and logs on the node | image bloat, log rotation |
| HPA not scaling | `describe hpa` | no resource requests, metrics-server missing, max reached |

Official guides: [debug pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/), [debug Services](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/).
