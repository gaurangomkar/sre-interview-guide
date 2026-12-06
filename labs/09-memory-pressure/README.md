# Lab 09: Slow, not dead: memory pressure in a container

**Runs on:** docker compose. **Time:** 30-45 minutes. **Practises:** cgroup memory accounting, page cache, refaults, `memory.events`.

## The story

A lookup service got slower after it was moved to a smaller container. It hasn't been OOM-killed once, memory usage is flat at the limit, and nothing alerts. Latency is ten to fifty times what it was.

## Start

```bash
./setup.sh
curl -s localhost:8089/stats
```

### Symptoms

- p99 latency tens of milliseconds for a request that reads 8 small blocks from a local file.
- `docker stats` shows memory at or just under the 300 MiB limit, steady.
- No OOM kills, no restarts, no errors.

### Your task

Explain why it's slow when nothing has failed, fix it, and run `./check.sh`.

<details>
<summary>Hint</summary>

A cgroup's memory limit covers page cache as well as process memory. Look at what the cgroup is doing to stay under its limit:

```bash
docker compose exec api cat /sys/fs/cgroup/memory.events
docker compose exec api grep -E '^(anon|file|workingset_refault_file) ' /sys/fs/cgroup/memory.stat
docker compose exec api cat /sys/fs/cgroup/memory.pressure
```

Run the `memory.stat` command twice, ten seconds apart. Which counter is growing fast?

</details>

<details>
<summary>Solution</summary>

The process holds about 200 MB of anonymous memory (its in-memory index) and reads a 150 MB data file. Together that's more than the 300 MiB limit, and there's no swap, so the anonymous memory can't go anywhere. The only thing the kernel can reclaim is page cache, so it keeps evicting the data file's pages and the next request reads them back from disk.

- `memory.events` `max` is in the thousands and climbing: the cgroup keeps hitting its limit and reclaiming.
- `workingset_refault_file` grows by thousands per second: pages are being read back soon after being evicted. That's thrashing.
- `oom_kill` stays at 0, because reclaim always succeeds. That's why no alert fires.
- PSI may barely move in this lab because the reads hit a fast disk; on a real host with slower storage, `memory.pressure` `some` rises too.

`./solution.sh` raises the limit to 512 MiB. Refaults drop to near zero and p99 falls to about a millisecond.

In real life: size memory limits for working set (anonymous memory plus the hot part of the page cache), not just for RSS; alert on refault rate and memory PSI, not only on OOM kills; and if the cache doesn't fit, say so explicitly in the design (a smaller index, or a cache tier).

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Set the limit to 400m. Is it fixed? What does that tell you about the working set?
- Read [Linux internals: memory reclaim](../../path/4-staff/linux-internals.md#memory-reclaim-kswapd-and-direct-reclaim).
