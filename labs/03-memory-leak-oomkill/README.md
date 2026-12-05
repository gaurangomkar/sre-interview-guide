# Lab 03: Memory leak and OOMKill

**Runs on:** kind. **Time:** 30 minutes. **Practises:** reading pod status, exit code 137, cgroup memory, telling a leak from a limit that's too low.

## The story

A worker that renders responses has been "randomly restarting" since a release that added caching. Someone suggests doubling the memory limit.

## Start

```bash
./setup.sh
kubectl -n lab-oom get pods -w
```

## Symptoms

- The container dies after 20-30 seconds of running, `RESTARTS` climbs, and the pod sits in `CrashLoopBackOff` for longer each time.
- The logs look healthy up to the moment it dies.

## Your task

1. Prove why it's restarting.
2. Decide whether raising the limit is the right fix.
3. Fix it and run `./check.sh`, which watches for 60 seconds without a restart.

<details>
<summary>Hint 1</summary>

```bash
kubectl -n lab-oom describe pod -l app=worker      # look at Last State
kubectl -n lab-oom logs deploy/worker --previous   # the run that died
kubectl -n lab-oom get events --sort-by=.lastTimestamp
```

</details>

<details>
<summary>Hint 2</summary>

There's no metrics-server in this cluster, so `kubectl top` won't work. Read the cgroup directly while the pod is up:

```bash
while true; do kubectl -n lab-oom exec deploy/worker -- cat /sys/fs/cgroup/memory.current; sleep 2; done
```

Does memory level off, or keep climbing? Now read the code in the `worker-code` ConfigMap.

</details>

<details>
<summary>Solution</summary>

`describe` shows `Last State: Terminated, Reason: OOMKilled, Exit Code: 137`. 137 is 128 + 9: the process got SIGKILL. The kernel's OOM killer did it because the container hit its 100Mi cgroup limit.

`memory.current` climbs by about 4 MiB a second and never levels off. The logs show `cache size` equal to the request count. The `response_cache` dict stores every response and never evicts anything. That's a leak, not a limit that's slightly too low: doubling the limit just doubles the time between crashes.

Fix: bound the cache. `./solution.sh` swaps in an LRU cache capped at 20 entries (`collections.OrderedDict` with `popitem(last=False)`), and memory settles around 25-30 MiB.

How to tell a leak from an undersized limit in general: plot memory over time. A leak climbs steadily with traffic or time. An undersized limit hits a plateau that happens to sit above the limit, often at startup or under peak load.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Remove the memory limit entirely and watch what happens to the node (`docker stats sre-labs-control-plane`). Then put it back. This is why limits exist.
- Read the [Kubernetes docs on memory requests and limits](https://kubernetes.io/docs/tasks/configure-pod-container/assign-memory-resource/).
- Related scenario: [CrashLoopBackOff, exit 137, failed liveness](../../interview/troubleshooting-scenarios.md#11-crashloopbackoff-exit-137-failed-liveness-service-with-no-endpoints).
