# Containers

> **Staff depth:** for what happens underneath and staff-level interview questions, see [container runtime internals](../4-staff/container-runtime-internals.md).

## What to understand

- A container is a Linux process with **namespaces** (its own view of PIDs, mounts, network, hostname, users) and **cgroups** (limits on CPU, memory, I/O). There's no hidden VM.
- An **image** is a stack of read-only layers plus metadata. Each Dockerfile instruction that changes the filesystem adds a layer. Layer order matters for build caching.
- **Resource limits:** a memory limit is enforced by the cgroup; going over it gets the process OOM-killed (exit 137). A CPU limit throttles; it doesn't kill. CPU throttling shows up as latency.
- PID 1 in a container doesn't get default signal handling. If your app is PID 1 and doesn't handle SIGTERM, `docker stop` waits and then SIGKILLs it. Use `exec` in entrypoint scripts or a tiny init (`tini`, `--init`).
- Good Dockerfiles: small base image, multi-stage builds, non-root user, pinned versions, no secrets in layers, `.dockerignore`.
- Debugging: `docker logs`, `docker exec`, `docker inspect`, `nsenter` into a container's namespaces from the host, ephemeral debug containers in Kubernetes.

## Labs

1. Write a multi-stage Dockerfile for your app. Get the image under 100 MB if it's Python, much smaller if it's Go.
2. Run it with `--memory=64m` and make it exceed the limit. Find the exit code and the kernel log line.
3. Run it with `--cpus=0.2` and measure the latency change under load.
4. Make your app ignore SIGTERM, time `docker stop`, then fix it.
5. Use `nsenter -t <pid> -n` to run `ss` inside the container's network namespace from the host.
6. Look at the layers with `docker history` and work out which change busts the cache.

## Self-check questions

1. What is a container, in terms of kernel features?

   <details>
   <summary>Answer</summary>

   A normal Linux process (or group of processes) with namespaces that limit what it can see (PID, mount, network, UTS, IPC, user), cgroups that limit what it can use (CPU, memory, I/O, PIDs), a root filesystem from an image (usually overlay layers), and security settings like capabilities and seccomp. There's no separate kernel; that's the difference from a VM.

   </details>

2. What happens when a container hits its memory limit? Its CPU limit?

   <details>
   <summary>Answer</summary>

   Memory: when the cgroup can't reclaim enough, the kernel's OOM killer kills a process in it (exit 137, `OOMKilled` in Kubernetes). CPU: nothing is killed. The container is throttled, meaning it gets no more CPU time until the next CFS period, which shows up as latency. Check `nr_throttled` in `cpu.stat`.

   </details>

3. Why does `docker stop` sometimes take 10 seconds?

   <details>
   <summary>Answer</summary>

   `docker stop` sends SIGTERM, waits 10 seconds by default, then sends SIGKILL. It takes the full 10 seconds when the process ignores SIGTERM. The usual reason is that it runs as PID 1, which gets no default signal handlers, or that a shell-form `CMD` makes `sh` PID 1 and it doesn't forward the signal. Use exec-form `CMD`, handle SIGTERM in the app, or run an init like `tini` (`docker run --init`).

   </details>

4. How do you keep secrets out of image layers?

   <details>
   <summary>Answer</summary>

   Don't `COPY` them in or pass them as `ARG`/`ENV` (they're visible in `docker history` and the image config). Deleting a file in a later layer doesn't remove it from the earlier one. Use BuildKit secret mounts (`RUN --mount=type=secret,...`) for build-time secrets, multi-stage builds so build tooling never reaches the final image, and inject runtime secrets from the orchestrator or a secrets manager.

   </details>

## Links

- [Docker: get started](https://docs.docker.com/get-started/) and [build best practices](https://docs.docker.com/build/building/best-practices/).
- [namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html), [cgroups(7)](https://man7.org/linux/man-pages/man7/cgroups.7.html).
- [School of SRE level 102: containers and orchestration](https://linkedin.github.io/school-of-sre/).
