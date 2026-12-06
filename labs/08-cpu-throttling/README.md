# Lab 08: CPU throttling at 30% CPU

**Runs on:** docker compose. **Time:** 30 minutes. **Practises:** cgroup v2 `cpu.max`, `cpu.stat`, why averages hide bursts.

## The story

The API's p99 latency doubled after a cost-saving change. The dashboard says the container averages about 0.3 cores, and someone set its CPU limit to 0.5 "to leave headroom". Nobody sees a problem on the CPU graph.

## Start

```bash
./setup.sh
curl -s localhost:8088/stats
```

### Symptoms

- `/stats` shows p50 near 300 ms and p99 near 500 ms. Each request needs only about 40 ms of CPU.
- `docker stats lab-throttle-api-1` shows CPU well under 100% of one core.
- No errors anywhere.

### Your task

Find out where the time goes, fix it, and run `./check.sh`.

<details>
<summary>Hint</summary>

A CPU limit in cgroup v2 is a quota per period: `cpu.max` reads `50000 100000`, which means 50 ms of CPU every 100 ms. Burst four requests in parallel and the quota is gone in about 12 ms of wall time; every thread then waits for the next period. The average looks fine because the container is idle between bursts.

```bash
docker compose exec api cat /sys/fs/cgroup/cpu.max
docker compose exec api cat /sys/fs/cgroup/cpu.stat    # run twice, 10 s apart
```

Compare how much `nr_throttled` grew against `nr_periods`.

</details>

<details>
<summary>Solution</summary>

`cpu.stat` shows about half of all periods throttled (`nr_throttled` / `nr_periods` near 0.5) and `throttled_usec` climbing. The service is bursty: four workers each want 40 ms of CPU at the same moment, which needs 160 ms of CPU in a period that only allows 50 ms. Requests queue behind the throttle, so latency is many times the CPU cost.

`./solution.sh` raises the limit to 4 CPUs with a `compose.override.yaml`. Throttled periods drop to zero and p50 falls to about 40 ms, which is the real CPU cost.

In real life the options are:

- Raise the limit to cover the burst (the worker count times one core), or remove CPU limits and rely on requests (`cpu.weight`) for fairness, which many teams do for latency-sensitive services.
- Match concurrency to the limit: four workers under a 0.5-CPU limit guarantees throttling.
- `cpu.max.burst` lets a cgroup bank unused quota for short bursts.
- Alert on throttling ratio (`container_cpu_cfs_throttled_periods_total` over `container_cpu_cfs_periods_total` in cAdvisor metrics), not only on CPU usage.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Change `cpus` to 1 and 2 and watch how p99 and the throttle ratio move. Where does it stop mattering?
- Read [Linux internals: cgroups v2](../../path/4-staff/linux-internals.md#cgroups-v2) and the [container runtime page](../../path/4-staff/container-runtime-internals.md).
