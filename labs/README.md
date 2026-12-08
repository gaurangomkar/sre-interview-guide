# Break-and-fix labs

Seventeen small labs you run on your own machine. Labs 08-13 are for the [staff tier](../path/4-staff/), and labs 15-17 go with the [Google interview track](../interview/google/): the symptoms are the kind that don't show up on the default dashboards. Each one starts a working system, breaks it the way real systems break, and leaves you to find out why from the symptoms. Reading about `lsof +L1` is not the same as needing it.

| # | Lab | Runs on | What breaks | Tier |
|---|---|---|---|---|
| 01 | [DNS failure](01-dns-failure/) | kind | cluster DNS can't resolve external names | beginner, intermediate |
| 02 | [Disk full and inode exhaustion](02-disk-full-inodes/) | docker compose | a deleted file that's still open; then thousands of tiny files use up every inode | beginner |
| 03 | [Memory leak and OOMKill](03-memory-leak-oomkill/) | kind | a cache that never evicts, killed at its limit | intermediate |
| 04 | [CrashLoopBackOff](04-crashloopbackoff/) | kind | two separate bugs, one hiding the other | intermediate |
| 05 | [TLS certificate expiry](05-tls-cert-expiry/) | docker compose | an expired cert, then a reload nobody did | beginner |
| 06 | [Bad deploy and rollback](06-bad-deploy-rollback/) | kind | a release that passes its probe and fails every request | intermediate |
| 07 | [Noisy alert and SLO burn](07-slo-burn-alerting/) | docker compose, Prometheus, Grafana | an alert that pages on every single 500 | intermediate |
| 08 | [CPU throttling at 30% CPU](08-cpu-throttling/) | docker compose | a CPU limit that throttles every burst while average use looks low | staff |
| 09 | [Memory pressure without OOM](09-memory-pressure/) | docker compose | a container that thrashes its page cache at its memory limit, never killed | staff |
| 10 | [etcd database space exceeded](10-etcd-nospace/) | docker compose, etcd | a controller writes a big object every loop until etcd refuses all writes | staff |
| 11 | [Retry storm](11-retry-storm/) | docker compose | a 20-second slowdown turns into an overload that keeps itself going | staff |
| 12 | [Prometheus cardinality explosion](12-tsdb-cardinality/) | docker compose, Prometheus | a user ID in a histogram label | staff |
| 13 | [Kafka consumer lag](13-kafka-consumer-lag/) | docker compose, Kafka | three consumers, one partition: lag grows however many workers you add | staff |
| 14 | [Ansible idempotency](14-ansible-idempotency/) | docker compose, Ansible | every playbook run reports changes and restarts nginx | intermediate |
| 15 | [File descriptor exhaustion](15-fd-exhaustion/) | docker compose | an error path that never closes its socket, until every `connect()` fails with EMFILE | intermediate, Google |
| 16 | [PID exhaustion](16-pid-exhaustion/) | docker compose | a thread per request waiting on a stuck dependency, until nothing can fork | intermediate, Google |
| 17 | [Dead DNS server](17-resolver-failure/) | docker compose | the first nameserver never answers, so every lookup waits 5 seconds | intermediate, Google |

## What you need

- Docker with the compose plugin (`docker compose version` should work). The standalone `docker-compose` works too.
- For labs 01, 03, 04 and 06: [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) and [kubectl](https://kubernetes.io/docs/tasks/tools/).
- `curl`, and about 4 GB of free memory.
- Linux or macOS. On Windows, use WSL2.

The kind labs share one single-node cluster called `sre-labs`. The first setup script creates it from [lib/kind-config.yaml](lib/kind-config.yaml). Delete it when you're done with `kind delete cluster --name sre-labs`.

## How each lab works

Every lab folder has the same files:

| File | What it does |
|---|---|
| `README.md` | the story, the symptoms, hints and the solution (folded, so you don't see it by accident) |
| `setup.sh` | builds the system and breaks it |
| `check.sh` | tells you if it's fixed; exits 0 when it is |
| `solution.sh` | the fix, scripted. Only run it after you've tried |
| `cleanup.sh` | removes everything the lab created |

Work the lab like an incident:

1. Run `./setup.sh` and don't read the manifests or compose file yet. You don't get to read the source in a real outage either, at least not first.
2. Start from the symptom the README gives you. Write down what you check and what each result tells you.
3. Mitigate, then fix properly, then run `./check.sh`.
4. Write three lines: what broke, how you found it, what would have caught it earlier. That's your STAR story material (see [interview/star-bank.md](../interview/star-bank.md)).

To make it closer to an interview, have a friend run `setup.sh` and answer your questions while you talk through it, as in [interview/mocks.md](../interview/mocks.md).

## Testing

`./test-all.sh` runs every lab end to end: setup, check (must fail), solution, check (must pass), cleanup. It takes about 35-40 minutes. `./test-all.sh 08 09` runs only the labs you name. Run it after you change a lab.

Labs 01-07 were last run end to end on 5 Dec 2026, labs 08-14 on 6 Dec 2026, and labs 15-17 on 8 Dec 2026, with Docker 26.1, Compose 2.26, kind 0.33 (Kubernetes 1.37), Prometheus 3.5, Grafana 12.1, etcd 3.6.6, Kafka 4.3.2 and ansible-core 2.22.1.

## If a lab won't start

- **Pods stuck in `ImagePullBackOff` with "server misbehaving" or DNS timeouts:** the kind node can't reach a DNS server. On Linux this is often a host firewall with `FORWARD` set to `DROP` for Docker's bridge networks. Check `sudo iptables -S FORWARD` (and `iptables-legacy` if both are in use). Fixing this is a decent lab in itself.
- **Services with more than one endpoint don't answer:** some minimal kernels don't ship the `xt_statistic` module that kube-proxy's iptables mode needs. The lab cluster uses nftables mode for that reason. If you made your own cluster, use the config in `lib/`.
- **Port 3000 or 9090 already in use (lab 07):** stop whatever is using it, or change the left-hand port in `07-slo-burn-alerting/compose.yaml`. Labs 08, 09, 11, 12, 14, 15, 16 and 17 use ports 8088, 8089, 9000, 9091, 8091-8092, 8093, 8094 and 8095 on 127.0.0.1. Lab 17 creates a Docker network on 10.253.53.0/24; change it in `17-resolver-failure/compose.yaml` if that range is in use on your machine.
