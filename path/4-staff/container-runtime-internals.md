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

## Failure scenarios

1. **containerd restart during an upgrade.** Running containers keep going because the shims are their parents, but the kubelet can't start or stop anything until containerd is back. If the upgrade also changes the shim version, existing containers keep the old shim until they're recreated. Plan node upgrades as drains, not in-place restarts.
2. **Image pull storm.** A 3 GB image rolled out to 2,000 nodes at once saturates the NAT gateway and hits registry rate limits; pods sit in `ContainerCreating` for an hour, and other teams' deploys stall behind the serial pull queue. Fix: regional mirrors, pre-pulling, smaller images, staggered rollouts.
3. **Disk pressure from writable layers.** An app writes logs to its container filesystem instead of stdout. The node hits the eviction threshold and evicts pods that had nothing to do with it. Fix: `ephemeral-storage` requests and limits, write logs to stdout, alert on per-container writable-layer size.
4. **Copy-up latency.** A database image ships a large data file and the container modifies it at start. The first write copies the whole file, startup takes minutes, and probes kill it. Fix: put data on a volume, not in the image.
5. **Container escape risk from a privileged pod.** A monitoring agent runs `privileged: true` with the host's root filesystem mounted. A compromise of that agent is a compromise of the node. Fix: give it only the capabilities and mounts it needs, use Pod Security Admission to block privileged pods elsewhere.
6. **Zombie processes and PID exhaustion.** An app spawns children and never reaps them, because it runs as PID 1 without an init. Zombies pile up until the pod's PID limit is hit. Fix: a small init (`tini`, or `shareProcessNamespace`), and set `pids` limits so one pod can't exhaust the node.

## Interview questions

1. What happens on the node between the kubelet deciding to run a pod and the app's first instruction?

   <details>
   <summary>Answer</summary>

   The kubelet calls CRI `RunPodSandbox`; containerd creates the sandbox and calls the CNI plugin to set up the pod's network namespace and IP. The kubelet then asks for each image (`PullImage` if needed); containerd fetches the manifest and layers by digest and unpacks them into snapshots. `CreateContainer` builds an OCI bundle: the overlay rootfs from the snapshots plus a `config.json` with namespaces, cgroup settings, mounts, capabilities and the seccomp profile. `StartContainer` starts a shim, which runs runc; runc creates the namespaces and cgroup, applies seccomp and capabilities, does `pivot_root` into the overlay and execs the entrypoint. runc exits; the shim stays as the parent and reports the exit status later.

   </details>

2. Why can you restart containerd without killing containers, and what can't you do while it's down?

   <details>
   <summary>Answer</summary>

   Each container's parent is its shim, not containerd, so containers keep running and the shim keeps their stdio and exit status. containerd reconnects to the shims when it comes back. While it's down, the kubelet can't create, stop or inspect containers, can't pull images, and reports the runtime as unhealthy, so new pods on that node don't start and the node may go NotReady if it lasts long enough.

   </details>

3. A container's startup is slow only on the first run on each node. Why?

   <details>
   <summary>Answer</summary>

   Image pull and unpack: the layers aren't cached on that node yet. With serial pulls (the default), it might also be waiting behind another pod's large image. Check `kubectl describe pod` events for pull timing and the registry or NAT gateway for throttling. Other first-run causes: copy-up of large files from lower layers, page cache being cold for the binary and its libraries, and JIT or cache warm-up in the app itself.

   </details>

4. How do you reduce the blast radius of a container escape in a multi-tenant cluster?

   <details>
   <summary>Answer</summary>

   Layers. Prevent privileged pods and host mounts with Pod Security Admission (restricted profile). Drop all capabilities, run as non-root, use `RuntimeDefault` seccomp, read-only root filesystem. Use user namespaces (`hostUsers: false`) so container root isn't host root. Put untrusted workloads on a sandboxed runtime like gVisor or Kata via RuntimeClass, and on dedicated nodes with taints. Limit node credentials so a compromised node can't read other tenants' secrets (node authorisation and NodeRestriction). Patch kernels quickly, because all containers share one.

   </details>

5. Explain copy-up and when it matters.

   <details>
   <summary>Answer</summary>

   In overlayfs, files from image layers are read-only. The first time a container opens one for writing or changes its metadata, the kernel copies the whole file into the container's writable upper layer and the write goes there. For small config files it's irrelevant. It matters for large files: a first write to a multi-GB file copies all of it, causing slow starts, disk I/O spikes, and doubled disk usage. Anything large and mutable belongs on a volume.

   </details>

6. A node shows `DiskPressure` and pods are being evicted. Walk through it.

   <details>
   <summary>Answer</summary>

   Check which filesystem: nodefs (kubelet, logs, emptyDir, writable layers) or imagefs (images). `crictl imagefsinfo` and `df` on the runtime's directory. If it's images, image GC should run at 85% and clean to 80%; if it can't free enough, images are in use or too big. If it's nodefs, find the biggest writers: container upper layers, emptyDirs, logs not rotated. Short term, the kubelet evicts pods using the most ephemeral storage relative to their requests. Longer term, set ephemeral-storage requests and limits, send logs to stdout with rotation, and size node disks for image churn.

   </details>

7. Your security team wants every pod to use a seccomp profile. How do you roll that out safely?

   <details>
   <summary>Answer</summary>

   Start with `RuntimeDefault`, which blocks a small set of dangerous syscalls and is compatible with most apps. Audit first: enable it in staging and on a canary node pool (kubelet `seccompDefault: true` makes it the default for all pods on those nodes), watch for `EPERM` failures and audit logs. Roll out per node pool, with an exception process for workloads that need more (they get a custom profile, not Unconfined). Enforce with Pod Security Admission's restricted profile once coverage is high. Custom tight profiles are for high-risk workloads only, because they're expensive to maintain.

   </details>

8. How would you make a 2,000-node rollout of a new 4 GB image safe?

   <details>
   <summary>Answer</summary>

   First ask why it's 4 GB: multi-stage builds and smaller base images often cut it a lot. For distribution: a registry mirror or pull-through cache close to the nodes, so 2,000 pulls don't cross the internet or one NAT gateway; check registry rate limits. Pre-pull with a DaemonSet that uses the new image (with a no-op command) in waves before the rollout, so the actual deploy only swaps containers. Roll out with a max surge that the registry can handle, and watch pull duration and `ImagePullBackOff`. For very large images, consider a lazy-loading snapshotter so containers start before the whole image is local.

   </details>

9. What's the difference between runc, gVisor and Kata, and when would you use each?

   <details>
   <summary>Answer</summary>

   runc uses the host kernel directly with namespaces, cgroups and seccomp; it's fast and compatible, and isolation depends on the kernel. gVisor puts a user-space kernel between the app and the host, intercepting syscalls; stronger isolation, but some syscalls are slower or unsupported, which hurts I/O-heavy apps. Kata runs each pod in a lightweight VM with its own kernel; isolation close to a VM, at the cost of startup time and memory per pod. I'd use runc for trusted first-party workloads, and gVisor or Kata via RuntimeClass for untrusted code, customer workloads or CI jobs that run arbitrary builds.

   </details>

## Links

- Specs: [OCI runtime spec](https://github.com/opencontainers/runtime-spec), [OCI image spec](https://github.com/opencontainers/image-spec), [CRI API](https://github.com/kubernetes/cri-api)
- Runtimes: [containerd](https://containerd.io/), [containerd runtime v2 and shims](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md), [runc](https://github.com/opencontainers/runc), [gVisor](https://gvisor.dev/), [Kata Containers](https://katacontainers.io/)
- Kernel: [overlayfs](https://docs.kernel.org/filesystems/overlayfs.html)
- Security: [Docker seccomp](https://docs.docker.com/engine/security/seccomp/), [Docker capabilities](https://docs.docker.com/engine/containers/run/), [Kubernetes seccomp](https://kubernetes.io/docs/tutorials/security/seccomp/), [user namespaces](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/)
- Kubernetes: [images](https://kubernetes.io/docs/concepts/containers/images/), [kubelet configuration](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/)
