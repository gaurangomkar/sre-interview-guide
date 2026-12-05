# Containers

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
2. What happens when a container hits its memory limit? Its CPU limit?
3. Why does `docker stop` sometimes take 10 seconds?
4. How do you keep secrets out of image layers?

## Links

- [Docker: get started](https://docs.docker.com/get-started/) and [build best practices](https://docs.docker.com/build/building/best-practices/).
- [namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html), [cgroups(7)](https://man7.org/linux/man-pages/man7/cgroups.7.html).
- [School of SRE level 102: containers and orchestration](https://linkedin.github.io/school-of-sre/).
