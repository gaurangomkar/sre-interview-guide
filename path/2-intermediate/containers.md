# Containers

Part of the [Linux](../../tracks/linux.md) and [Kubernetes](../../tracks/kubernetes.md) tracks. **Prerequisites:** [Linux fundamentals](../1-beginner/linux.md) (processes, signals, filesystems) and [Linux administration](linux-admin.md). You need Docker installed; nothing else.

> **Staff depth:** for what happens underneath and staff-level interview questions, see [container runtime internals](../4-staff/container-runtime-internals.md).

**Time:** 8-10 hours.

## From zero: your first containers

Every command and output in this section was run with Docker 26.1.

### Run, look, stop

```bash
docker run --rm hello-world                 # pull an image, run it, delete the container afterwards
docker run -d --name web -p 127.0.0.1:8080:80 nginx:1.29   # detached, port 8080 on your machine to 80 inside
docker ps                                   # running containers
curl -s localhost:8080 | head -3
docker logs web                             # its stdout and stderr
docker exec -it web sh                      # a shell inside it
docker stop web && docker rm web            # stop, then delete
docker images                               # images you have locally
```

An **image** is the packaged filesystem and settings. A **container** is a running (or stopped) instance of an image. You can run many containers from one image.

### Build your own image

A tiny Python web app:

```python
# app.py
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = f"hello from {os.environ.get('NAME', 'nobody')}\n".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
```

```dockerfile
# Dockerfile
FROM python:3.12-slim          # base image: Debian slim with Python
WORKDIR /app                   # later paths are relative to /app
COPY app.py .                  # copy from the build context into the image
RUN useradd --uid 10001 app    # runs at build time; adds a layer
USER app                       # don't run as root
EXPOSE 8000                    # documentation only; doesn't publish anything
CMD ["python", "-u", "app.py"] # what runs when the container starts (exec form)
```

```bash
docker build -t hello:1 .
docker run -d --name hello -p 127.0.0.1:18000:8000 -e NAME=Gaurang hello:1
curl -s localhost:18000          # hello from Gaurang
docker exec hello id             # uid=10001(app) gid=10001(app) groups=10001(app)
```

The app listens on `0.0.0.0`, not `127.0.0.1`. Inside a container, 127.0.0.1 is the container's own loopback, so a server bound there can't be reached through a published port. That's one of the most common "it works locally but not in Docker" bugs.

### A surprise worth seeing: PID 1 and signals

```bash
time docker stop hello           # real 0m10.2s
docker inspect hello --format '{{.State.ExitCode}}'    # 137
```

`docker stop` sends SIGTERM and waits 10 seconds before SIGKILL. Python is PID 1 in this container, and the kernel doesn't apply default signal actions to PID 1 in a namespace, so SIGTERM is ignored until the SIGKILL (137 = 128 + 9). With a tiny init in front:

```bash
docker run -d --init --name hello2 hello:1
time docker stop hello2          # real 0m0.1s, exit code 143 (128 + 15, SIGTERM)
```

In Kubernetes the same thing turns every rollout into a 30-second wait per pod (the default grace period). Handle SIGTERM in the app, or use an init such as `tini`.

### Data: volumes and bind mounts

A container's writable layer disappears with the container. Keep data in a volume:

```bash
docker volume create data
docker run --rm -v data:/data busybox:1.37 sh -c 'echo saved > /data/f'
docker run --rm -v data:/data busybox:1.37 cat /data/f      # saved, in a new container
docker run --rm -v "$PWD":/work -w /work busybox:1.37 ls   # bind mount: a host directory
```

### Networks: containers find each other by name

```bash
docker network create appnet
docker run -d --name web --network appnet -e NAME=web hello:1
docker run --rm --network appnet busybox:1.37 wget -qO- http://web:8000    # hello from web
```

On a user-defined network, Docker's embedded DNS resolves container names. On the default bridge network it doesn't, which is why tutorials always create a network.

### Compose: several containers as one app

```yaml
# compose.yaml
services:
  web:
    build: .
    environment:
      NAME: compose
    ports:
      - "127.0.0.1:18000:8000"
    depends_on: [cache]
  cache:
    image: redis:8-alpine
```

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f web
docker compose down              # add -v to delete volumes too
```

Compose creates a network for the project, so `web` reaches Redis at `cache:6379`. Most of this guide's [labs](../../labs/README.md) run on Compose.

## How it works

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

## Exercises

1. Run nginx so that `curl localhost:8080` on your machine returns its welcome page, then find where nginx writes its access log inside the container and read it without opening a shell.

   <details>
   <summary>Solution</summary>

   `docker run -d --name web -p 127.0.0.1:8080:80 nginx:1.29`, then `curl -s localhost:8080`. The official nginx image symlinks `/var/log/nginx/access.log` to stdout, so `docker logs web` shows the request. Check with `docker exec web ls -l /var/log/nginx/`.

   </details>

2. Your container's app works with `docker exec web curl localhost:8000` but `curl localhost:18000` from the host gets "connection reset" even though you used `-p 18000:8000`. What's wrong?

   <details>
   <summary>Solution</summary>

   The app is listening on 127.0.0.1 inside the container, which is the container's own loopback. Published ports forward to the container's network interface, so nothing answers. Make the app listen on `0.0.0.0`. Check with `docker exec web ss -ltn` (or `netstat`) if the image has the tools.

   </details>

3. `docker stop` takes 10 seconds and the exit code is 137. Explain, and fix it two ways.

   <details>
   <summary>Solution</summary>

   The main process is PID 1 and doesn't handle SIGTERM, so it ignores it; Docker waits 10 seconds and sends SIGKILL (137). Fix 1: handle SIGTERM in the app (in Python, `signal.signal(signal.SIGTERM, ...)` and shut down the server). Fix 2: run with `--init` (or `ENTRYPOINT ["tini", "--"]`) so a small init is PID 1 and forwards signals. Also make sure `CMD` uses exec form; shell form makes `/bin/sh` PID 1, and it doesn't forward signals either.

   </details>

4. Two containers on the default network can't reach each other by name. Why, and what do you do?

   <details>
   <summary>Solution</summary>

   The default bridge network doesn't provide name resolution between containers. Create a user-defined network (`docker network create appnet`) and run both with `--network appnet`, or use Compose, which does this for you. Then `http://<container-name>:<port>` works.

   </details>

5. Rebuilding your image after changing one line of code reinstalls all dependencies and takes five minutes. How do you fix the Dockerfile?

   <details>
   <summary>Solution</summary>

   Copy the dependency list and install dependencies before copying the code, so the install layer is cached until the dependency list changes:

   ```dockerfile
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   COPY . .
   ```

   `docker history <image>` shows the layers; the build output says `CACHED` for each reused step.

   </details>

## Self-check questions

1. What is a container, in terms of kernel features? `medium`

   <details>
   <summary>Answer</summary>

   A normal Linux process (or group of processes) with namespaces that limit what it can see (PID, mount, network, UTS, IPC, user), cgroups that limit what it can use (CPU, memory, I/O, PIDs), a root filesystem from an image (usually overlay layers), and security settings like capabilities and seccomp. There's no separate kernel; that's the difference from a VM.

   </details>

2. What happens when a container hits its memory limit? Its CPU limit? `medium`

   <details>
   <summary>Answer</summary>

   Memory: when the cgroup can't reclaim enough, the kernel's OOM killer kills a process in it (exit 137, `OOMKilled` in Kubernetes). CPU: nothing is killed. The container is throttled, meaning it gets no more CPU time until the next CFS period, which shows up as latency. Check `nr_throttled` in `cpu.stat`.

   </details>

3. Why does `docker stop` sometimes take 10 seconds? `medium`

   <details>
   <summary>Answer</summary>

   `docker stop` sends SIGTERM, waits 10 seconds by default, then sends SIGKILL. It takes the full 10 seconds when the process ignores SIGTERM. The usual reason is that it runs as PID 1, which gets no default signal handlers, or that a shell-form `CMD` makes `sh` PID 1 and it doesn't forward the signal. Use exec-form `CMD`, handle SIGTERM in the app, or run an init like `tini` (`docker run --init`).

   </details>

4. How do you keep secrets out of image layers? `medium`

   <details>
   <summary>Answer</summary>

   Don't `COPY` them in or pass them as `ARG`/`ENV` (they're visible in `docker history` and the image config). Deleting a file in a later layer doesn't remove it from the earlier one. Use BuildKit secret mounts (`RUN --mount=type=secret,...`) for build-time secrets, multi-stage builds so build tooling never reaches the final image, and inject runtime secrets from the orchestrator or a secrets manager.

   </details>

## Checkpoint: you can now

- run, inspect, debug, stop and remove containers, and explain image versus container
- write a Dockerfile that runs as non-root, caches well and handles signals
- use volumes, bind mounts, user-defined networks and Compose
- explain a container as namespaces plus cgroups, and what memory and CPU limits do

**Next:** [Kubernetes](kubernetes.md), then [Kubernetes operations](kubernetes-ops.md).

## Links

- [Docker: get started](https://docs.docker.com/get-started/) and [build best practices](https://docs.docker.com/build/building/best-practices/).
- [namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html), [cgroups(7)](https://man7.org/linux/man-pages/man7/cgroups.7.html).
- [School of SRE level 102: containers and orchestration](https://linkedin.github.io/school-of-sre/).
