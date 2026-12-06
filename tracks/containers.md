# Containers track: zero to staff

From your first `docker run` to how runtimes, namespaces and cgroups work underneath, and the production problems that come from them. Containers sit between the [Linux](linux.md) and [Kubernetes](kubernetes.md) tracks; this page orders the container-specific steps from both.

**Total time:** roughly 5-7 weeks part-time from Linux basics.
**You need:** Docker on Linux (a VM is fine), and kind for the Kubernetes labs.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Linux fundamentals: processes, signals, memory, filesystems](../path/1-beginner/linux.md) | 1 | 10-15 h |
| 2 | [Containers: from zero to Compose](../path/2-intermediate/containers.md) | 2 | 6-8 h |
| 3 | [Lab 03: memory leak and OOMKill](../labs/03-memory-leak-oomkill/README.md) | 2 | 1 h |
| 4 | [Kubernetes](../path/2-intermediate/kubernetes.md): pods, probes, requests and limits | 2 | 8-10 h |
| 5 | [CI/CD](../path/2-intermediate/cicd.md): building and shipping images | 2 | 4-6 h |
| 6 | [Security basics](../path/2-intermediate/security-basics.md): least privilege and secrets, applied to images | 2 | 3-4 h |
| 7 | [Container runtime internals](../path/4-staff/container-runtime-internals.md) | 4 | 15-20 h |
| 8 | [Lab 08: CPU throttling](../labs/08-cpu-throttling/README.md) and [lab 09: memory pressure](../labs/09-memory-pressure/README.md) | 4 | 3-4 h |
| 9 | [Security and supply chain](../path/4-staff/security-and-supply-chain.md): SBOMs, signing, image CVEs | 4 | 6-8 h |

## Step by step

### 1. Linux fundamentals

- **Prerequisites:** the [Linux track](linux.md) steps 1-4.
- **You'll learn:** processes, PID 1, signals, memory and the OOM killer, filesystems. Containers are all of these with isolation added.
- **Checkpoint:** you can explain what happens to a process on SIGTERM versus SIGKILL.

### 2. Containers

- **Prerequisites:** step 1.
- **You'll learn:** images and layers, Dockerfiles and multi-stage builds, PID 1 and signals (with real exit codes), volumes, networks, Compose, and what a container is in terms of namespaces and cgroups.
- **Checkpoint:** the page's five exercises, including a non-root multi-stage image that stops cleanly.

### 3. Lab 03

- **Prerequisites:** step 2 and kind.
- **You'll practise:** exit code 137, telling a leak from an undersized limit.
- **Checkpoint:** `check.sh` passes.

### 4. Containers in Kubernetes

- **Prerequisites:** step 3 and the [Kubernetes track](kubernetes.md) to step 2.
- **You'll learn:** how requests and limits map to cgroups, probes, restart policies.
- **Checkpoint:** a pod with sensible requests, limits and probes that survives `kubectl drain`.

### 5. Shipping images

- **Prerequisites:** step 2.
- **You'll learn:** building in CI, tagging with the commit SHA, pushing to a registry, caching layers.
- **Checkpoint:** a pipeline that builds and pushes an image on every merge.

### 6. Image security basics

- **Prerequisites:** step 5.
- **You'll learn:** running as non-root, minimal base images, secrets kept out of layers, patching.
- **Checkpoint:** an image that runs as a non-root user and contains no secrets in any layer (`docker history` proves it).

### 7. Runtime internals

- **Prerequisites:** steps 1-6.
- **You'll learn:** the kubelet, containerd, the shim and runc, OCI bundles, PID 1 and exit codes as the node sees them, overlayfs, what actually isolates containers, image pulls at scale.
- **Checkpoint:** walk through what runc does to start a container, step by step, and explain why restarting containerd doesn't kill running containers.

### 8. Labs 08 and 09

- **Prerequisites:** step 7.
- **You'll practise:** CPU throttling at 30% utilisation, and memory pressure that slows a container without killing it.
- **Checkpoint:** both `check.sh` scripts pass.

### 9. Supply chain

- **Prerequisites:** step 7.
- **You'll learn:** SBOMs, signing and verifying images, responding to a CVE in a base image across a fleet.
- **Checkpoint:** you can plan the response to a critical CVE in a base image used by 300 services.

## You've finished the track when

- You can build small, safe images and debug containers that won't start, won't stop or get killed.
- You can explain containers in terms of kernel features, not Docker commands.
- You can diagnose throttling and memory pressure from cgroup metrics.
