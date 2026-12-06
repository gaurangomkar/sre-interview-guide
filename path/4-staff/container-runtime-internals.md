# Container runtime internals

The [intermediate containers page](../2-intermediate/containers.md) covers images, Dockerfiles and the basics of namespaces and cgroups. This page goes one level down: what the kubelet, containerd, the shim and runc each do, how image layers become a root filesystem, what actually isolates a container, and the failure modes that come from those layers. Staff interviews use these to test whether you can debug a node, not just a pod.

## How it works underneath

### The stack, top to bottom

| Layer | What it does | Standard |
| ----- | ------------ | -------- |
| kubelet | Decides what should run on the node, calls the runtime over gRPC | [CRI](https://github.com/kubernetes/cri-api) |
| containerd (or CRI-O) | Pulls and stores images, prepares root filesystems with a snapshotter, manages containers and pod sandboxes | [containerd](https://containerd.io/) |
| shim (`containerd-shim-runc-v2`) | One per pod or container. Starts the low-level runtime, holds the container's stdio, reports exit status | [containerd runtime v2](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md) |
| runc (or crun, gVisor, Kata) | Reads an OCI bundle (`config.json` plus rootfs), creates namespaces and cgroups, applies seccomp and capabilities, `pivot_root`s and execs the process | [OCI runtime spec](https://github.com/opencontainers/runtime-spec) |
| kernel | Namespaces, cgroups, overlayfs, seccomp, LSMs | |

- containerd doesn't launch containers directly; the shim does, by fork/exec of an OCI runtime such as runc ([runtime v2](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md)). In this detached mode there's no long-running runc process once the container has started ([runc terminals and modes](https://github.com/opencontainers/runc/blob/main/docs/terminals.md)); the shim stays as the container's parent. That's why you can restart containerd without killing running containers.
- A **pod sandbox** is created first (CRI `RunPodSandbox`): it holds the network namespace that all containers in the pod share, set up by the CNI plugin. Then each container is created inside it.
- Images follow the [OCI image spec](https://github.com/opencontainers/image-spec): a manifest pointing at a config and a list of layer tarballs, all addressed by digest. A tag is a mutable pointer; a digest isn't.

### What runc does, step by step

Roughly, for `runc create` then `runc start` on an OCI bundle ([runtime spec](https://github.com/opencontainers/runtime-spec/blob/main/runtime.md)):

1. Reads `config.json`: the process to run, mounts, namespaces, cgroup path, capabilities, seccomp profile, rlimits.
2. Starts `runc init` in new namespaces (`clone` with the namespace flags; joins existing ones, such as the pod sandbox's network namespace, with `setns`).
3. Puts that process in the cgroup and writes the limits (`cpu.max`, `memory.max`, `pids.max`).
4. Inside, sets up mounts (`/proc`, `/dev`, `/sys`, bind mounts for volumes), then `pivot_root`s into the root filesystem so the host's tree isn't reachable.
5. Drops capabilities, sets the UID and GID, sets `no_new_privs`, and loads the seccomp filter, last, because after that most of the syscalls needed for setup are blocked.
6. Waits on a FIFO until `start`, then `execve`s the user's process, which replaces `runc init`. runc exits; the shim stays as the parent.

Why it matters for an SRE: the setup steps run with root privileges on the host, so bugs in them are container escapes. Two real ones:

- **CVE-2019-5736:** a malicious container could overwrite the host's `runc` binary through `/proc/self/exe` and get root on the host the next time runc ran ([oss-security disclosure](https://seclists.org/oss-sec/2019/q1/119)).
- **CVE-2024-21626 ("Leaky Vessels"):** a leaked file descriptor in runc 1.1.11 and earlier could give a new container process a working directory on the host filesystem; a malicious image could use it through `runc run` ([runc advisory](https://github.com/opencontainers/runc/security/advisories/GHSA-xr7r-f8xq-vfvv)).

Both were fixed by upgrading runc, which on a fleet means knowing which runc version every node runs and being able to roll a node image fast.

### PID 1, signals and exit codes

- The first process in a PID namespace is its init. The kernel only delivers signals to it from inside the namespace if it has installed a handler for them ([pid_namespaces(7)](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html)). An app that never handles `SIGTERM`, running as PID 1, ignores the kubelet's `SIGTERM` and is `SIGKILL`ed at the end of the grace period.
- PID 1 also inherits orphaned children and must reap them, or they become zombies. A small init (`tini`, `dumb-init`, Docker's `--init`) forwards signals and reaps.
- Shell-form `CMD foo` runs `/bin/sh -c foo`, so the shell is PID 1 and may not forward signals. Use exec form (`CMD ["foo"]`) or `exec` in the entrypoint script.
- Exit codes above 128 are 128 plus the signal number: **137** is `SIGKILL` (OOM kill or the end of a grace period; check `reason: OOMKilled` in the pod status), **143** is `SIGTERM` handled by exiting. **139** is `SIGSEGV`.

### Logs and memory, as the node sees them

- A container's stdout and stderr go to the shim, which writes them to a file under `/var/log/pods/`. The kubelet rotates it at `containerLogMaxSize` (default 10 Mi) and keeps `containerLogMaxFiles` (default 5) ([kubelet config](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/)). A pod that logs 50 MB a minute loses most of its logs between agent reads unless the agent keeps up; log shippers tail these files, so a slow shipper means gaps, not backpressure.
- Container memory usage (`memory.current`) includes page cache. The kubelet's **working set** is usage minus `inactive_file`, on the assumption that inactive file pages can be reclaimed ([node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/)). Dashboards that show `container_memory_usage_bytes` scare people about cache; `container_memory_working_set_bytes` is what eviction uses. Neither is exactly what the OOM killer sees at the cgroup limit, which is why a container can be OOM-killed while its working set graph shows headroom between scrapes.
- Runtimes size themselves from the limits they can see. Modern JVMs read the cgroup memory limit and set the default max heap to a percentage of it (`-XX:MaxRAMPercentage`); Go before 1.25 set `GOMAXPROCS` to the node's CPU count whatever the CPU limit; 1.25 made it cgroup-aware ([Go 1.25 notes](https://go.dev/doc/go1.25)). Check each runtime version rather than assume.

### Root filesystem: overlayfs

- Each layer is unpacked once into a snapshot. At container start, the snapshotter mounts an **overlay**: read-only `lowerdir`s (the image layers), a writable `upperdir` for this container, and a `workdir` on the same filesystem as the upper ([overlayfs](https://docs.kernel.org/filesystems/overlayfs.html)).
- Reading a file finds it in the topmost layer that has it. Writing to a file from a lower layer triggers **copy-up**: the whole file is copied to the upper layer first. A container that appends to a 2 GB file from the image copies 2 GB on the first write.
- Deleting a lower file writes a **whiteout** in the upper layer. Deleting a file in a later Dockerfile step doesn't shrink the image; the bytes are still in the earlier layer.
- The upper layer is on the node's disk (container runtime storage), counts as ephemeral storage, and disappears with the container. Heavy writes there compete with every other pod on the node for disk I/O.

### Isolation: what actually separates containers

- **Namespaces** give each container its own view of PIDs, mounts, network, hostname, IPC and (optionally) users; **cgroups** limit CPU, memory, PIDs and I/O. See [namespaces and cgroups](linux-internals.md#cgroups-v2).
- **Capabilities.** Root's privileges are split into capabilities. Docker's default set keeps 14, including `CHOWN`, `DAC_OVERRIDE`, `NET_RAW`, `SETUID` and `SYS_CHROOT`, and drops the rest, such as `SYS_ADMIN` ([Docker run reference](https://docs.docker.com/engine/containers/run/)). containerd's CRI defaults are similar. Drop `ALL` and add back what you need.
- **seccomp** filters system calls. Docker's default profile is an allowlist that blocks around 44 of 300+ syscalls ([Docker seccomp](https://docs.docker.com/engine/security/seccomp/)). In Kubernetes, pods run **Unconfined** unless you set `seccompProfile: RuntimeDefault` or enable the kubelet's `seccompDefault` (default `false`) ([kubelet config](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/), [seccomp tutorial](https://kubernetes.io/docs/tutorials/security/seccomp/)). Privileged containers always run unconfined.
- **User namespaces** map container root to an unprivileged host UID. In Kubernetes you opt in per pod with `hostUsers: false`; the feature is stable since v1.36 ([user namespaces](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/)).
- **LSMs** (AppArmor, SELinux) add mandatory access control on top.
- All containers on a node share **one kernel**. A kernel bug or a privileged container is a node-level problem. Where that's unacceptable (untrusted code, multi-tenant), use a sandboxed runtime such as [gVisor](https://gvisor.dev/) or [Kata Containers](https://katacontainers.io/), selected with a RuntimeClass.

### Images at scale

- If a pod spec omits `imagePullPolicy`, the default is `IfNotPresent`, except that an image with `:latest` or no tag gets `Always` ([images](https://kubernetes.io/docs/concepts/containers/images/)).
- The kubelet pulls one image at a time by default (`serializeImagePulls: true`); `maxParallelImagePulls` only applies when that's off ([kubelet config](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/)). A node with one huge image pull blocks every other pod's start.
- Image garbage collection runs when disk usage passes `imageGCHighThresholdPercent` (default 85) and cleans down to `imageGCLowThresholdPercent` (default 80).
- At fleet scale, a new deploy can mean thousands of nodes pulling the same multi-GB image at once. The registry, the NAT gateway or the registry's rate limits become the bottleneck. Mitigations: smaller images, a pull-through cache or registry mirror in each region, pre-pulling with a DaemonSet before a big rollout, and lazy-loading snapshotters for very large images.

### Where image pull time goes

A pull has three stages, and they saturate different things:

1. **Resolve and fetch the manifest:** one or two small requests to the registry. Fails on auth, rate limits (HTTP 429) or DNS.
2. **Download layers:** network bound. Layers download in parallel within one image, but the kubelet pulls one image at a time unless `serializeImagePulls` is off.
3. **Unpack layers:** decompress (gzip by default; zstd is faster to decompress) and write each file into a snapshot. CPU and disk bound, and on small nodes often the slowest stage for images with many small files.

Lazy-loading snapshotters change the shape: [stargz](https://github.com/containerd/stargz-snapshotter) and [SOCI](https://github.com/awslabs/soci-snapshotter) start the container before the image is fully downloaded and fetch files on first access. Start-up gets much faster for big images that touch few files, at the cost of a runtime dependency on the registry: a registry outage can now break a container that's already running when it reads a file it hasn't fetched yet.

The **pause container** (the "sandbox" image) holds the pod's namespaces open while app containers come and go. It must be pullable on every node too; a private-registry outage that blocks the pause image blocks every new pod on a fresh node.

## Debug commands and what to look for

| Question | Command | What to look for |
| -------- | ------- | ---------------- |
| What does the runtime see? | `crictl pods`, `crictl ps -a`, `crictl inspect <id>` | Containers the kubelet doesn't know about, exit codes, restart counts |
| Why won't it start? | `crictl inspect <id>`, `journalctl -u containerd -u kubelet --since "10 min ago"` | `CreateContainerError`, seccomp or AppArmor denials, missing mounts |
| Image problems? | `crictl images`, `crictl pull <image>`, `kubectl describe pod` events | `ErrImagePull`, `ImagePullBackOff`, 429s from the registry, slow pulls |
| Disk filling? | `crictl imagefsinfo`, `df -h /var/lib/containerd`, `du -sh` on the container's upper dir | Image storage near the GC threshold, one container writing GBs to its upper layer |
| What's the process tree? | `ps -ef --forest`, `systemd-cgls` | One `containerd-shim-runc-v2` per pod, orphaned shims after crashes |
| Which namespaces is it in? | `lsns -p <pid>`, `nsenter -t <pid> -n ip addr` | Confirm the network namespace; debug with host tools inside the pod's netns |
| What caps and seccomp apply? | `grep -E 'Cap\|Seccomp' /proc/<pid>/status`, decode with `capsh --decode=<hex>` | `Seccomp: 0` means no filter; unexpected capabilities like `CAP_SYS_ADMIN` |
| What does the overlay look like? | `findmnt -t overlay`, `cat /proc/<pid>/mountinfo` | The lowerdir/upperdir paths for that container |
| Debug a distroless pod | `kubectl debug -it <pod> --image=busybox --target=<container>` | Shares the target's process namespace so you can inspect it without a shell in the image |

More commands on the node:

```bash
ctr -n k8s.io containers ls                     # containerd's view, under the namespace the CRI plugin uses
ctr -n k8s.io tasks ls                          # running tasks and their PIDs
runc --root /run/containerd/runc/k8s.io list    # runc's state for the same containers
crictl stats                                    # CPU and memory per container, from the runtime
crictl inspect <id> | jq '.info.runtimeSpec.linux.seccomp.defaultAction, .info.pid'
cat /sys/fs/cgroup/kubepods.slice/.../memory.events   # oom_kill count for that container's cgroup
ls -la /var/log/pods/<ns>_<pod>_<uid>/<container>/    # rotated log files and their sizes
runc --version; containerd --version            # what to compare against advisories
```

Paths under `/sys/fs/cgroup` depend on the cgroup driver (systemd puts pods under `kubepods.slice`) and the QoS class. `crictl inspect` shows the exact cgroup path.

## Failure scenarios

1. **containerd restart during an upgrade.** Running containers keep going because the shims are their parents, but the kubelet can't start or stop anything until containerd is back. If the upgrade also changes the shim version, existing containers keep the old shim until they're recreated. Plan node upgrades as drains, not in-place restarts.
2. **Image pull storm.** A 3 GB image rolled out to 2,000 nodes at once saturates the NAT gateway and hits registry rate limits; pods sit in `ContainerCreating` for an hour, and other teams' deploys stall behind the serial pull queue. Fix: regional mirrors, pre-pulling, smaller images, staggered rollouts.
3. **Disk pressure from writable layers.** An app writes logs to its container filesystem instead of stdout. The node hits the eviction threshold and evicts pods that had nothing to do with it. Fix: `ephemeral-storage` requests and limits, write logs to stdout, alert on per-container writable-layer size.
4. **Copy-up latency.** A database image ships a large data file and the container modifies it at start. The first write copies the whole file, startup takes minutes, and probes kill it. Fix: put data on a volume, not in the image.
5. **Container escape risk from a privileged pod.** A monitoring agent runs `privileged: true` with the host's root filesystem mounted. A compromise of that agent is a compromise of the node. Fix: give it only the capabilities and mounts it needs, use Pod Security Admission to block privileged pods elsewhere.
6. **Zombie processes and PID exhaustion.** An app spawns children and never reaps them, because it runs as PID 1 without an init. Zombies pile up until the pod's PID limit is hit. Fix: a small init (`tini`, or `shareProcessNamespace`), and set `pids` limits so one pod can't exhaust the node.

7. **Pods take the full grace period to stop.** Every rolling deploy takes 30 seconds per pod, and the app logs no shutdown message. The image uses shell-form `CMD`, so `sh` is PID 1 and doesn't forward `SIGTERM`. Fix: exec-form entrypoint or `tini`, and a shutdown handler in the app.
8. **A runc CVE lands on a Friday.** Security asks which nodes are affected. Nobody knows, because runc comes bundled in the node image and inventories only track Kubernetes versions. Fix: export runtime versions as node labels or metrics, keep node images rebuildable in hours, and rehearse a fleet-wide node roll.
9. **OOMKilled with a flat memory graph.** The JVM's heap is sized from the node's RAM because an old JVM version doesn't read cgroup v2 limits. Heap plus metaspace plus thread stacks pass the limit in seconds, between two 30-second scrapes. Fix: upgrade the runtime or set the heap explicitly, and check `memory.events` `oom_kill` rather than trusting the graph.

## Interview questions

1. What happens on the node between the kubelet deciding to run a pod and the app's first instruction? `hard`

   <details>
   <summary>Answer</summary>

   The kubelet calls CRI `RunPodSandbox`; containerd creates the sandbox and calls the CNI plugin to set up the pod's network namespace and IP. The kubelet then asks for each image (`PullImage` if needed); containerd fetches the manifest and layers by digest and unpacks them into snapshots. `CreateContainer` builds an OCI bundle: the overlay rootfs from the snapshots plus a `config.json` with namespaces, cgroup settings, mounts, capabilities and the seccomp profile. `StartContainer` starts a shim, which runs runc; runc creates the namespaces and cgroup, applies seccomp and capabilities, does `pivot_root` into the overlay and execs the entrypoint. runc exits; the shim stays as the parent and reports the exit status later.

   </details>

2. Why can you restart containerd without killing containers, and what can't you do while it's down? `hard`

   <details>
   <summary>Answer</summary>

   Each container's parent is its shim, not containerd, so containers keep running and the shim keeps their stdio and exit status. containerd reconnects to the shims when it comes back. While it's down, the kubelet can't create, stop or inspect containers, can't pull images, and reports the runtime as unhealthy, so new pods on that node don't start and the node may go NotReady if it lasts long enough.

   </details>

3. A container's startup is slow only on the first run on each node. Why? `hard`

   <details>
   <summary>Answer</summary>

   Image pull and unpack: the layers aren't cached on that node yet. With serial pulls (the default), it might also be waiting behind another pod's large image. Check `kubectl describe pod` events for pull timing and the registry or NAT gateway for throttling. Other first-run causes: copy-up of large files from lower layers, page cache being cold for the binary and its libraries, and JIT or cache warm-up in the app itself.

   </details>

4. How do you reduce the blast radius of a container escape in a multi-tenant cluster? `hard`

   <details>
   <summary>Answer</summary>

   Layers. Prevent privileged pods and host mounts with Pod Security Admission (restricted profile). Drop all capabilities, run as non-root, use `RuntimeDefault` seccomp, read-only root filesystem. Use user namespaces (`hostUsers: false`) so container root isn't host root. Put untrusted workloads on a sandboxed runtime like gVisor or Kata via RuntimeClass, and on dedicated nodes with taints. Limit node credentials so a compromised node can't read other tenants' secrets (node authorisation and NodeRestriction). Patch kernels quickly, because all containers share one.

   </details>

5. Explain copy-up and when it matters. `hard`

   <details>
   <summary>Answer</summary>

   In overlayfs, files from image layers are read-only. The first time a container opens one for writing or changes its metadata, the kernel copies the whole file into the container's writable upper layer and the write goes there. For small config files it's irrelevant. It matters for large files: a first write to a multi-GB file copies all of it, causing slow starts, disk I/O spikes, and doubled disk usage. Anything large and mutable belongs on a volume.

   </details>

6. A node shows `DiskPressure` and pods are being evicted. Walk through it. `hard`

   <details>
   <summary>Answer</summary>

   Check which filesystem: nodefs (kubelet, logs, emptyDir, writable layers) or imagefs (images). `crictl imagefsinfo` and `df` on the runtime's directory. If it's images, image GC should run at 85% and clean to 80%; if it can't free enough, images are in use or too big. If it's nodefs, find the biggest writers: container upper layers, emptyDirs, logs not rotated. Short term, the kubelet evicts pods using the most ephemeral storage relative to their requests. Longer term, set ephemeral-storage requests and limits, send logs to stdout with rotation, and size node disks for image churn.

   </details>

7. Your security team wants every pod to use a seccomp profile. How do you roll that out safely? `hard`

   <details>
   <summary>Answer</summary>

   Start with `RuntimeDefault`, which blocks a small set of dangerous syscalls and is compatible with most apps. Audit first: enable it in staging and on a canary node pool (kubelet `seccompDefault: true` makes it the default for all pods on those nodes), watch for `EPERM` failures and audit logs. Roll out per node pool, with an exception process for workloads that need more (they get a custom profile, not Unconfined). Enforce with Pod Security Admission's restricted profile once coverage is high. Custom tight profiles are for high-risk workloads only, because they're expensive to maintain.

   </details>

8. How would you make a 2,000-node rollout of a new 4 GB image safe? `hard`

   <details>
   <summary>Answer</summary>

   First ask why it's 4 GB: multi-stage builds and smaller base images often cut it a lot. For distribution: a registry mirror or pull-through cache close to the nodes, so 2,000 pulls don't cross the internet or one NAT gateway; check registry rate limits. Pre-pull with a DaemonSet that uses the new image (with a no-op command) in waves before the rollout, so the actual deploy only swaps containers. Roll out with a max surge that the registry can handle, and watch pull duration and `ImagePullBackOff`. For very large images, consider a lazy-loading snapshotter so containers start before the whole image is local.

   </details>

9. What's the difference between runc, gVisor and Kata, and when would you use each? `hard`

   <details>
   <summary>Answer</summary>

   runc uses the host kernel directly with namespaces, cgroups and seccomp; it's fast and compatible, and isolation depends on the kernel. gVisor puts a user-space kernel between the app and the host, intercepting syscalls; stronger isolation, but some syscalls are slower or unsupported, which hurts I/O-heavy apps. Kata runs each pod in a lightweight VM with its own kernel; isolation close to a VM, at the cost of startup time and memory per pod. I'd use runc for trusted first-party workloads, and gVisor or Kata via RuntimeClass for untrusted code, customer workloads or CI jobs that run arbitrary builds.

   </details>

10. What does runc do between reading `config.json` and your process's first instruction, and why does the order matter? `hard`

    <details>
    <summary>Answer</summary>

    It creates the namespaces (or joins the sandbox's), puts the init process in its cgroup and applies limits, sets up mounts and `pivot_root`s into the root filesystem, then drops privileges: capabilities, UID/GID, `no_new_privs`, and the seccomp filter last. Then it waits for `start` and `execve`s the user process, and runc itself exits, leaving the shim as parent. The order matters because each step needs privileges the next step removes: mounting needs `CAP_SYS_ADMIN`, so capabilities are dropped after mounts; seccomp blocks syscalls setup needs, so it's loaded last. And because this code runs as root on the host while handling attacker-controlled input (the image), bugs here are escapes, as CVE-2019-5736 and CVE-2024-21626 showed.

    </details>

11. A pod exits with code 137 but `kubectl describe` doesn't say OOMKilled. What else can it be? `hard`

    <details>
    <summary>Answer</summary>

    137 is 128 + 9, so the process got `SIGKILL`. Options: the kubelet killed it at the end of the termination grace period (the app ignored `SIGTERM`, often because it's PID 1 without a handler or behind a shell); a liveness probe failed and the container was restarted (events show "Liveness probe failed"); a process OOM kill inside the container where a child process, not the main one, was killed and the main process then exited (check `memory.events` and `dmesg`); or something on the node, like a node-level OOM, an eviction or a human, sent the kill. I'd check the pod's events and `lastState`, `dmesg` on the node for OOM records and `memory.events` for the cgroup, and the kubelet log around the time.

    </details>

12. How do you get a fleet of 5,000 nodes onto a patched runc within 48 hours? `hard`

    <details>
    <summary>Answer</summary>

    It's a node-image problem, not a package problem. Before the CVE: every node reports its runtime versions (a node label or exporter metric), node images are built by a pipeline that can produce a patched image in hours, and node pools can be rolled by surge-and-drain with PDBs respected. During: build and test the image on a canary pool with representative workloads, check the advisory for whether mitigations exist (for example, whether user namespaces or SELinux block the exploit) to set the urgency per cluster, then roll in waves ordered by exposure: multi-tenant and internet-facing clusters first. Track progress as a fleet metric (nodes on the fixed version) and report it to security. Anything that can't roll in time gets compensating controls: blocking untrusted images, admission rules against `exec` into sensitive pods.

    </details>

13. Your dashboards show container memory at 90% of the limit for a cache-heavy service, but it's never been OOM-killed. Should you raise the limit? `hard`

    <details>
    <summary>Answer</summary>

    Not yet. Check which metric: `container_memory_usage_bytes` includes page cache, which the kernel reclaims under pressure, so 90% can be mostly cache. `container_memory_working_set_bytes` subtracts inactive file pages and is what the kubelet uses for eviction. Then look at whether the cgroup is actually under pressure: `memory.events` `high`/`max` counts, refaults in `memory.stat`, and `memory.pressure`. If those are flat, the memory is doing its job as cache and raising the limit buys nothing. If refaults and pressure are high, the service is thrashing at the limit (see [lab 09](../../labs/09-memory-pressure/)) and needs more memory or a smaller working set.

    </details>

14. ML teams ship 20 GB images and complain that GPU nodes sit idle for 15 minutes after scale-up. What do you change? `hard`

    <details>
    <summary>Answer</summary>

    First measure where the 15 minutes go: node boot, manifest fetch, layer download, unpack. Kubelet and containerd logs with timestamps give the split. Usually it's download and unpack. Options, roughly in order of effort: put the model weights in a volume or object store fetched at start (or a node-local cache) instead of the image, which shrinks the image to the runtime and libraries; a registry mirror in the same region and zone to cut download time and NAT costs; zstd-compressed layers to speed unpack; pre-baked node images or a pre-pull DaemonSet for the common base layers so only the thin top layers are fetched; and lazy-loading snapshotters (SOCI, stargz) when the container touches a small part of the image at start, accepting the runtime dependency on the registry. For GPU nodes, idle minutes are expensive, so I'd put a number on it (GPU-hours lost per week) to rank this against other work.

    </details>

## Links

- Specs: [OCI runtime spec](https://github.com/opencontainers/runtime-spec), [OCI image spec](https://github.com/opencontainers/image-spec), [CRI API](https://github.com/kubernetes/cri-api)
- Runtimes: [containerd](https://containerd.io/), [containerd runtime v2 and shims](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md), [runc](https://github.com/opencontainers/runc), [gVisor](https://gvisor.dev/), [Kata Containers](https://katacontainers.io/)
- Kernel: [overlayfs](https://docs.kernel.org/filesystems/overlayfs.html)
- Security: [Docker seccomp](https://docs.docker.com/engine/security/seccomp/), [Docker capabilities](https://docs.docker.com/engine/containers/run/), [Kubernetes seccomp](https://kubernetes.io/docs/tutorials/security/seccomp/), [user namespaces](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/)
- Kubernetes: [images](https://kubernetes.io/docs/concepts/containers/images/), [kubelet configuration](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/)
