# Lab 10: etcd says "database space exceeded"

**Runs on:** docker compose. **Time:** 45 minutes. **Practises:** etcd MVCC, compaction, defragmentation, alarms.

etcd here has a 64 MiB quota so the lab breaks in about a minute; the default is 2 GiB. The image has no shell, but `etcdctl` is inside it.

## The story

A Kubernetes operator stores a large status object and writes it on every reconcile loop. One day every write to the cluster fails. The API server logs say `etcdserver: mvcc: database space exceeded`. The total size of the data stored is under 1 MB.

## Start

```bash
./setup.sh
docker compose logs -f writer
```

### Symptoms

- Within a minute, the writer's `put ok` lines turn into `put failed: ... database space exceeded`.
- `docker compose exec etcd etcdctl put /test hi` fails the same way. Reads still work.
- The keyspace holds one key.

### Your task

Get etcd accepting writes again, stop it from happening again, and run `./check.sh`.

<details>
<summary>Hint</summary>

etcd keeps every revision of every key until it's **compacted**. Compaction makes space reusable inside the database file but doesn't shrink it; **defragmentation** does. Once the backend passes its quota, etcd raises a `NOSPACE` alarm and refuses writes until the alarm is disarmed.

```bash
docker compose exec etcd etcdctl endpoint status -w table   # DB SIZE, RAFT INDEX
docker compose exec etcd etcdctl alarm list
docker compose exec etcd etcdctl endpoint status -w json   # header.revision
```

The [etcd maintenance docs](https://etcd.io/docs/v3.6/op-guide/maintenance/) have the recovery steps.

</details>

<details>
<summary>Solution</summary>

Every 300 KB write creates a new revision. Nothing compacts, so old revisions pile up until the 64 MiB quota is hit. `alarm list` shows `alarm:NOSPACE`.

Recovery, in order:

```bash
rev=$(docker compose exec -T etcd etcdctl endpoint status -w json | grep -o '"revision":[0-9]*' | head -1 | cut -d: -f2)
docker compose exec etcd etcdctl compact "$rev"
docker compose exec etcd etcdctl defrag
docker compose exec etcd etcdctl alarm disarm
```

That alone breaks again in a minute. The two lasting fixes, both in `./solution.sh`:

- Turn on auto-compaction (`--auto-compaction-mode=revision --auto-compaction-retention=1000`). Kubernetes' API server also compacts etcd itself, every 5 minutes by default.
- Fix the writer. It now writes only when the content changes (in the lab, every 30 seconds). Revision auto-compaction runs every 5 minutes, so a writer churning 400 KB every quarter second still outruns it; the write rate is the real bug.

In real life: alert on etcd DB size against the quota (`etcd_mvcc_db_total_size_in_bytes` over `etcd_server_quota_backend_bytes`) and on `etcd_mvcc_db_total_size_in_use_in_bytes` against total, which tells you when a defrag would help. Defrag blocks the member while it runs, so do one member at a time. Find the writer with the API server's per-resource request metrics or etcd's own key counts.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Watch `DB SIZE` with `watch docker compose exec etcd etcdctl endpoint status -w table` before and after the fix.
- Read [Kubernetes internals: etcd](../../path/4-staff/kubernetes-internals.md#etcd).
