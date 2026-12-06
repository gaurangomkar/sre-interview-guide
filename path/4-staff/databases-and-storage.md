# Databases and storage reliability

Most outages that lose data, rather than just time, involve a database: a failover that promoted the wrong replica, a backup that had never been restored, a migration that locked the biggest table at peak, a connection storm after a deploy. Staff SRE interviews use databases to test whether you understand what's actually guaranteed (durability, replication, isolation) and what an operation really does under load. This page uses PostgreSQL for most examples because its docs are precise; the ideas carry over to MySQL and to managed databases.

Part of the [data track](../../tracks/data.md). New to SQL, indexes or isolation levels? Start with [data stores](../2-intermediate/data-stores.md).

## How it works underneath

### Durability: what "committed" means

- PostgreSQL writes every change to the **write-ahead log** (WAL) before changing data pages. A commit is durable when its WAL record is flushed to disk; data pages are written later by checkpoints. After a crash, the server replays WAL from the last checkpoint.
- `synchronous_commit` decides what a commit waits for. Valid values are `remote_apply`, `on` (the default), `remote_write`, `local` and `off`. Without synchronous standbys configured, only `on` and `off` differ: `on` waits for the local WAL flush, `off` doesn't wait at all ([WAL settings](https://www.postgresql.org/docs/current/runtime-config-wal.html)). `off` can lose the last few hundred milliseconds of commits on a crash, but never corrupts the database; it's a legitimate choice per transaction for data you can afford to lose.
- `fsync()` is where durability meets the kernel (see [page cache and writeback](linux-internals.md#page-cache-and-writeback)). After the 2018 "fsyncgate" discussion showed that retrying a failed `fsync()` couldn't be trusted, because the kernel may already have dropped the dirty pages, PostgreSQL changed its behaviour ([PostgreSQL wiki: fsync errors](https://wiki.postgresql.org/wiki/Fsync_Errors)): with `data_sync_retry` off, the default, it raises a PANIC and crashes on a failure to flush data files rather than retry and trust the page cache ([error handling settings](https://www.postgresql.org/docs/current/runtime-config-error-handling.html)). A crash-restart with WAL replay is safer than continuing with unknown data.
- Storage that lies about flushes (a disk or controller cache without power-loss protection, some virtualised volumes misconfigured) breaks all of this. Durability is only as good as the lowest layer that acknowledges a write.

### Replication

- **Physical streaming replication** ships WAL from the primary to standbys, which replay it. Standbys are byte-for-byte copies and can serve reads (hot standby).
- **Asynchronous** by default: the primary commits without waiting. On failover, anything not yet replicated is lost. That window is your RPO, and it grows with replication lag.
- **Synchronous** replication makes commits wait for standbys. `synchronous_standby_names` takes `FIRST n (...)` (priority order) or `ANY n (...)` (quorum) ([replication settings](https://www.postgresql.org/docs/current/runtime-config-replication.html)). With `synchronous_commit = remote_apply`, the commit waits until the standby has applied it, so a read from that standby sees it. Every synchronous level adds the round trip to the standby to every commit, and if no synchronous standby answers, commits wait.
- **Lag** comes in three flavours, all in `pg_stat_replication`: `write_lag`, `flush_lag` and `replay_lag`, the time between the primary flushing WAL and the standby having written, flushed and applied it ([monitoring stats](https://www.postgresql.org/docs/current/monitoring-stats.html)). Replay lag is what readers of the replica see; flush lag is what you'd lose on failover.
- **Standby conflicts:** a long query on a standby can conflict with WAL that removes rows it still needs. The standby waits up to `max_standby_streaming_delay` and then cancels the query. `hot_standby_feedback` stops the cancellations by telling the primary not to clean up those rows, at the cost of bloat on the primary.
- **Replication slots** make the primary keep WAL until a consumer has received it. A slot whose consumer has gone away retains WAL forever; `max_slot_wal_keep_size` defaults to -1 (unlimited) ([replication settings](https://www.postgresql.org/docs/current/runtime-config-replication.html)). An abandoned slot is a classic way to fill the primary's disk. Set a limit, and alert on slot lag.
- **Logical replication** sends row changes rather than WAL bytes. It works across major versions and to different schemas, which makes it the tool for zero-downtime major upgrades and migrations, but it doesn't replicate DDL or sequences by default.

### Failover and split brain

- Automatic failover needs three things: detecting that the primary is gone, choosing the most up-to-date standby, and making sure the old primary can't accept writes any more. The third is the hard one.
- **Split brain** is two nodes both accepting writes. Their histories diverge, and reconciling them later is manual and lossy.
- Patroni, a common PostgreSQL HA manager, keeps a leader key with a TTL in a consensus store (etcd, Consul, ZooKeeper). Defaults: `ttl` 30 s, `loop_wait` 10 s, `retry_timeout` 10 s ([Patroni dynamic configuration](https://patroni.readthedocs.io/en/latest/dynamic_configuration.html)). The primary has to keep renewing the key; a standby can only promote after the key expires.
- That's still not enough on its own. Patroni's docs explain that if Patroni itself hangs or crashes, PostgreSQL could keep accepting commits after the leader key expires, so it supports a **watchdog** device that resets the node if Patroni stops checking in ([Patroni watchdog](https://patroni.readthedocs.io/en/latest/watchdog.html)). That's **fencing**: making the old leader stop, rather than hoping it notices. In clusters with shared storage, the same idea is called STONITH ("shoot the other node in the head").
- **Failover across regions** is a different decision from failover within a region. GitHub's October 2018 incident started with 43 seconds of lost connectivity; their failover tool promoted primaries in another region, some writes hadn't replicated, and the applications couldn't cope with cross-country latency to the new primaries. Recovery took over 24 hours because they chose data integrity over time to recovery ([GitHub post-incident analysis](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/)). Many teams make cross-region promotion a human decision for that reason.

### Backups and restore

- Three kinds, with different uses:
  - **Logical dumps** (`pg_dump`): portable across versions, slow to restore for big databases, good for single tables and migrations.
  - **Physical base backups plus WAL archiving**: restore the base backup, then replay archived WAL to any point in time (**PITR**). This is what lets you recover to one second before someone dropped a table.
  - **Snapshots** (LVM, cloud disk snapshots): fast, but only crash-consistent unless the database is told about them, and usually tied to the same provider and account as the database.
- A backup you haven't restored is a hope. GitLab's January 2017 outage is the standard example: an engineer trying to fix replication wiped the data directory on the primary, thinking it was the secondary, and about 300 GB was gone in a second or two. The daily `pg_dump` backups had been failing silently: the job ran `pg_dump` 9.2 against a 9.6 database, and the failure emails were rejected because DMARC wasn't set up for them. They restored from an LVM snapshot taken manually about 6 hours earlier, losing roughly 5,000 projects' worth of changes, 5,000 comments and 700 new user accounts ([GitLab postmortem](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/)).
- What a restore test should prove: the backup exists and is complete; it restores with the current tools and versions; the restored database passes application-level checks (row counts, recent records, a smoke test); and it does so within your **RTO**. Automate it on a schedule and alert on failure, including the failure of the test itself.
- Keep at least one copy where the same mistake or attacker can't reach it: another account or project, with deletion protection or object lock, and credentials that the production automation doesn't have.

### Vacuum and transaction ID wraparound

- PostgreSQL's MVCC leaves dead row versions behind; **VACUUM** reclaims them. Autovacuum does this in the background. Long-running transactions (including idle-in-transaction sessions and replicas with `hot_standby_feedback`) stop vacuum from removing anything newer than their snapshot, and tables bloat.
- Transaction IDs are 32 bits. To avoid wraparound, every table must be vacuumed (frozen) at least once every two billion transactions ([routine vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html)). Autovacuum forces this once a table's oldest XID passes `autovacuum_freeze_max_age`, 200 million by default. If it can't keep up, the server warns when 100 million transactions remain, and eventually refuses to assign new XIDs: the database stops taking writes.
- Sentry's hosted service had a major outage from exactly this in 2015 ([Sentry: transaction ID wraparound](https://blog.sentry.io/transaction-id-wraparound-in-postgres/)). Monitor `age(datfrozenxid)` per database and the oldest transaction age, and treat a long-running transaction as an incident in the making.

### Connections and pooling

- PostgreSQL uses a process per connection ([how connections are established](https://www.postgresql.org/docs/current/connect-estab.html)), so each connection costs memory and scheduling. `max_connections` is typically 100 by default ([connection settings](https://www.postgresql.org/docs/current/runtime-config-connection.html)), and raising it to thousands usually makes things slower, not faster.
- Most of an app's connections are idle most of the time. A **pooler** like PgBouncer multiplexes many client connections onto few server connections. Its `pool_mode` decides when a server connection goes back to the pool: `session` (when the client disconnects, the default), `transaction` (after each transaction) or `statement` (after each query, no multi-statement transactions) ([PgBouncer config](https://www.pgbouncer.org/config.html)).
- Transaction pooling gives the biggest win and breaks session state: `SET` without `LOCAL`, session advisory locks, `LISTEN`, temporary tables that outlive a transaction ([PgBouncer features](https://www.pgbouncer.org/features.html)). Protocol-level prepared statements work in transaction mode when `max_prepared_statements` is set ([PgBouncer config](https://www.pgbouncer.org/config.html)).
- Size pools with Little's law (see [capacity planning math](capacity-planning-math.md#worked-example-sizing-a-service-end-to-end)): connections busy = query rate × time each query holds a connection. The database's limit is shared by every pod of every service, so the pool size per pod times the maximum pod count must fit, including during a deploy surge.

### Schema migrations at scale

- DDL takes locks. Most `ALTER TABLE` forms need an `ACCESS EXCLUSIVE` lock. The trap is the lock queue: if the `ALTER` has to wait behind one long-running query, every query that arrives after it waits behind the `ALTER`, and the table is effectively down. Always set `lock_timeout` (a few seconds) for migrations, and retry.
- Some operations are cheap now: adding a column with a non-volatile default stores the default in the catalog and doesn't rewrite the table ([ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html)). Others still rewrite the whole table (changing a column's type, most of the time) and need a different approach.
- `CREATE INDEX CONCURRENTLY` builds an index without blocking writes, in several transactions; if it fails, it leaves an invalid index behind that you have to drop and rebuild ([CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html)).
- For MySQL, online schema change tools copy the table in the background and swap it in; GitHub's [gh-ost](https://github.com/github/gh-ost) does this without triggers, using the binlog, and can be paused.
- **Expand and contract** for changes the application depends on: add the new column or table (expand), deploy code that writes both and reads the old, backfill in batches, switch reads, stop writing the old, then drop it (contract). Every step is deployable and reversible on its own; see [progressive delivery](progressive-delivery.md#rollback-or-roll-forward).
- Backfills are load: batch them, throttle on replication lag, and run them as a job that can be stopped and resumed.

## Debug commands and what to look for

```sql
-- replication: per standby, how far behind and in which stage
SELECT application_name, state, sync_state, write_lag, flush_lag, replay_lag,
       pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS replay_bytes_behind
FROM pg_stat_replication;

-- replication slots holding WAL
SELECT slot_name, active, wal_status,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots;

-- on a standby: how stale are reads?
SELECT now() - pg_last_xact_replay_timestamp() AS replay_delay;

-- who's blocking whom
SELECT pid, pg_blocking_pids(pid) AS blocked_by, state, wait_event_type, wait_event,
       now() - query_start AS running_for, left(query, 80)
FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0;

-- oldest transactions (vacuum blockers)
SELECT pid, state, now() - xact_start AS xact_age, left(query, 80)
FROM pg_stat_activity WHERE xact_start IS NOT NULL ORDER BY xact_start LIMIT 5;

-- wraparound headroom
SELECT datname, age(datfrozenxid) FROM pg_database ORDER BY 2 DESC;

-- connection use by state
SELECT state, count(*) FROM pg_stat_activity GROUP BY state;
```

```bash
# PgBouncer admin console
psql -p 6432 -U pgbouncer pgbouncer -c 'SHOW POOLS;'   # cl_waiting > 0 means clients queue for a server connection
psql -p 6432 -U pgbouncer pgbouncer -c 'SHOW STATS;'
# Patroni
patronictl -c /etc/patroni.yml list                   # leader, replicas, lag, timeline
# migration safety
psql -c "SET lock_timeout = '3s'; ALTER TABLE orders ADD COLUMN note text;"
```

What's bad: replay lag growing without recovering; a slot with `active = false` and growing retained WAL; `idle in transaction` sessions hours old; `age(datfrozenxid)` approaching `autovacuum_freeze_max_age` and not dropping; `cl_waiting` above zero for long; two nodes reporting themselves as leader.

## Failure scenarios

1. **The wrong node gets wiped.** An engineer resyncing a broken replica runs the destructive step on the primary. GitLab 2017 is the public example. Fix: prompts and hostnames that make the primary obvious, destructive operations scripted with a check of the node's role, and backups whose restore is tested daily.
2. **Failover loses committed writes.** Asynchronous replication with 5 seconds of lag; the primary's host dies; the standby is promoted, and the last 5 seconds of orders are gone. Fix: decide the RPO explicitly. Synchronous replication to at least one standby in another zone (`ANY 1`) for data that can't be lost, with the latency cost measured and accepted.
3. **Split brain after a network partition.** The old primary is cut off from the consensus store but not from some application servers. It keeps taking writes while a standby is promoted. Fix: fencing (watchdog, or an HA manager that demotes on losing the lease, plus clients that only connect through a path that follows the leader), and an alert on two writable nodes.
4. **Disk full from a forgotten slot.** A CDC pipeline is decommissioned without dropping its replication slot. The primary keeps all WAL; three weeks later the disk fills and the database stops. Fix: `max_slot_wal_keep_size`, alerts on retained WAL per slot, and slot cleanup in the decommission checklist.
5. **A migration takes the site down.** `ALTER TABLE orders ADD CONSTRAINT ...` queues behind a 20-minute analytics query on the primary; every order write queues behind the `ALTER`. Fix: `lock_timeout` on every migration, analytics on replicas, and statement timeouts on the primary.
6. **Connection storm after a deploy.** 400 new pods start at once, each opening 20 connections. The database spends its CPU on authentication and process creation and refuses connections at `max_connections`. Fix: a pooler, small per-pod pools that open lazily, and deploy surge limits that account for connections.
7. **Writes stop: wraparound protection.** Autovacuum can't freeze a huge table because a replica's `hot_standby_feedback` and a stuck transaction hold back the horizon. Warnings were in the logs for days. Fix: monitor XID age, kill long transactions, and alert at a fraction of the limit, not at the warning.
8. **Reads from a replica return old data.** A user updates a profile and the next page, served from a lagging replica, shows the old value. Fix: read-your-writes routing (read from the primary for a short time after a write, or wait for the replica to pass the write's LSN), and a lag threshold above which replicas leave the read pool.

## Interview questions

1. Explain the difference between RPO and RTO, and how replication mode and backups affect each. `hard`

   <details>
   <summary>Answer</summary>

   RPO is how much data you can lose, measured in time; RTO is how long until service is back. Asynchronous replication gives an RPO equal to replication lag at the moment of failure and a short RTO (promote a standby). Synchronous replication to another zone brings RPO to zero for committed transactions, at the cost of a round trip on every commit and a decision about what happens when the standby is unavailable. Backups cover what replication can't: logical damage (a bad `DELETE`, a buggy migration) replicates instantly, so only PITR from base backups plus archived WAL gets you back to before it. Their RTO is restore time, which for a multi-terabyte database is hours, so measure it, don't estimate it.

   </details>

2. Your primary's host dies. Walk me through a safe failover. `hard`

   <details>
   <summary>Answer</summary>

   Confirm it's really gone, not just unreachable from where I'm looking, because promoting while the old primary is alive and reachable by some clients is how split brain starts. Fence it: stop it, cut its network, or rely on the HA manager's lease plus watchdog. Pick the standby with the most WAL received (`pg_last_wal_receive_lsn`), promote it, and point clients at it via whatever follows the leader (DNS, a proxy, the HA manager's endpoint). Check the timeline changed, writes succeed, and the remaining standbys follow the new primary. Then work out the data loss: compare the old primary's last WAL position (if its disk is readable) with what the new primary had. Rebuild the old primary as a standby with `pg_rewind` or a fresh base backup, never by just starting it.

   </details>

3. What is split brain, and how do you prevent it in a PostgreSQL HA setup? `hard`

   <details>
   <summary>Answer</summary>

   Two nodes both accepting writes, so their histories diverge. Prevention has two halves. Only promote with a lease from a consensus store (Patroni's leader key with a TTL in etcd or Consul), so at most one node can hold leadership at a time. And fence the old leader so it can't keep accepting writes after losing the lease: the HA manager demotes it when it can't renew, and a watchdog resets the machine if the manager itself hangs, which Patroni's docs describe as the case the lease alone doesn't cover. Clients should reach the database through something that follows the lease (a proxy or service endpoint), not a fixed IP that the old primary might still answer on.

   </details>

4. Replication lag on a read replica keeps growing during the day and recovers at night. What do you look at? `hard`

   <details>
   <summary>Answer</summary>

   Split lag by stage in `pg_stat_replication`. If `write_lag` and `flush_lag` grow, the replica can't receive or persist WAL fast enough: network bandwidth or the replica's disk. If only `replay_lag` grows, replay is the bottleneck: replay is mostly single-threaded, so one CPU on the replica is saturated, or replay is paused behind queries that conflict with it (check `pg_stat_database_conflicts` and the `max_standby_streaming_delay` setting). Then look at the primary's WAL generation rate by hour: a daytime batch job or a big index rebuild can produce more WAL than one replay process can apply. Fixes depend on the stage: faster storage on the replica, spreading batch writes, moving long analytics queries to a replica that's allowed to lag, or reducing WAL volume (fewer full-page writes after checkpoints, less index churn).

   </details>

5. How would you design and verify backups for a 10 TB PostgreSQL database with an RPO of 5 minutes and an RTO of 2 hours? `hard`

   <details>
   <summary>Answer</summary>

   Continuous WAL archiving (pgBackRest, WAL-G or Barman) to object storage in another account, with archive lag alerted well under 5 minutes; weekly full and daily incremental or differential base backups. Restoring 10 TB in 2 hours needs about 1.4 GB/s sustained, which is beyond many setups, so measure it: if the restore can't meet RTO, the RTO strategy is a promoted replica or a delayed replica, and backups cover the logical-damage case with a longer RTO that the business has agreed to. Verify daily: restore the latest backup to a scratch instance automatically, replay WAL to a recent point, run integrity checks and application-level queries, record the time taken, and alert if any step fails or the restore time trends towards the RTO. The backup copy lives where production credentials can't delete it.

   </details>

6. Why can't you just raise `max_connections` to 5,000? `hard`

   <details>
   <summary>Answer</summary>

   Each PostgreSQL connection is a backend process with its own memory, and the server does work proportional to the number of connections in places like snapshot computation. Thousands of mostly idle connections waste memory, and if they become active together, the database runs thousands of concurrent queries on a few dozen cores, which is slower in total than queueing them. The right shape is few server connections (a small multiple of cores), a pooler in transaction mode in front, and per-service pool limits so one service can't take all of them. I'd size it from Little's law: if the fleet does 20,000 queries a second averaging 2 ms, about 40 connections are busy on average, so a pool of 100 has headroom.

   </details>

7. What does PgBouncer's transaction pooling break, and how do you migrate a service onto it? `hard`

   <details>
   <summary>Answer</summary>

   Anything that assumes the same server session across transactions: session-level `SET` (use `SET LOCAL`), session advisory locks, `LISTEN/NOTIFY`, temporary tables kept across transactions, and, unless `max_prepared_statements` is configured, protocol-level prepared statements. Migration: audit the code and ORM settings for those features, run the service through a transaction-mode pool in staging with the full test suite, then move production traffic for one service at a time, watching errors and PgBouncer's `SHOW POOLS` for waiting clients. Keep a session-mode pool for the few jobs that need session features, like migrations and some background workers.

   </details>

8. A developer wants to add a `NOT NULL` column with a default to a 2-billion-row table. How do you do it safely? `hard`

   <details>
   <summary>Answer</summary>

   On current PostgreSQL, adding a column with a non-volatile default doesn't rewrite the table: the default goes into the catalog, so it's quick. It still needs an `ACCESS EXCLUSIVE` lock briefly, so I'd run it with `lock_timeout` set to a few seconds and retry, at a quiet time, and check nothing long-running is open on the table first, because the lock queue is the real risk. If the default is volatile (like `now()` or a random value), it would rewrite the table; then I'd add the column as nullable, backfill in batches throttled by replication lag, add a `CHECK (col IS NOT NULL) NOT VALID` constraint, validate it separately (which doesn't block writes), and only then set `NOT NULL`. For MySQL, I'd use an online schema change tool like gh-ost.

   </details>

9. Explain transaction ID wraparound and how you'd make sure it never takes down your database. `hard`

   <details>
   <summary>Answer</summary>

   PostgreSQL transaction IDs are 32 bits, so every row must be frozen by vacuum before its XID is about two billion transactions old, or old rows would appear to be in the future. Autovacuum forces a freeze when a table's oldest XID passes `autovacuum_freeze_max_age` (200 million by default). If vacuum can't finish, because of a long-running transaction, a stuck replication slot or feedback holding back the horizon, or a table too big to vacuum fast enough, the server warns near the limit and eventually stops assigning XIDs. Prevent it with monitoring of `age(datfrozenxid)` per database and per big table against the threshold, alerts on transaction age (anything open for more than an hour is suspicious), autovacuum tuned for the biggest tables (cost limits, workers), and a runbook for an emergency manual `VACUUM FREEZE`. Sentry's 2015 outage is the public example.

   </details>

10. How do you run a major PostgreSQL version upgrade for a critical database with minimal downtime? `hard`

    <details>
    <summary>Answer</summary>

    Two common routes. `pg_upgrade` with `--link` is fast (minutes, mostly independent of size) but in place, so you need a tested rollback: a standby kept on the old version, or a snapshot. Logical replication is near zero downtime: build a new cluster on the new version, replicate from the old with logical replication, let it catch up, verify data (row counts, checksums on key tables), then cut over by stopping writes briefly, waiting for the replica to catch up, syncing sequences (logical replication doesn't carry them), and switching the connection endpoint. Rehearse the whole cut-over on a copy with production-like load, check extensions and the application against the new version's release notes, and keep the old cluster for a reverse replication or at least a read-only fallback for a few days.

    </details>

11. Users report they sometimes don't see their own updates. What's happening and what do you change? `hard`

    <details>
    <summary>Answer</summary>

    Reads are routed to replicas, and a read soon after a write hits a replica that hasn't replayed it yet. Options, from simplest: route a user's reads to the primary for a few seconds after they write (session stickiness); record the commit's LSN and only read from a replica whose replay LSN has passed it (or wait for it); or use `synchronous_commit = remote_apply` for the specific writes that must be visible on replicas, accepting the latency. Also take lagging replicas out of the read pool when replay delay passes a threshold, so lag spikes become extra primary load rather than stale reads. And make sure the SLI catches it: a synthetic check that writes and immediately reads back through the normal path.

    </details>

12. Design the database layer for a service that must survive a zone failure with no data loss and a regional failure with at most 1 minute of data loss. `hard`

    <details>
    <summary>Answer</summary>

    Example answer. In the primary region: a primary and two standbys in three zones, with `synchronous_standby_names = 'ANY 1 (...)'` so every commit is on at least two zones' disks before it's acknowledged; automatic failover within the region via an HA manager with leases and fencing. That gives zero RPO for a zone loss with seconds of RTO. Cross-region: an asynchronous standby (or a cascading standby) in the second region, monitored for lag with an alert well under a minute, and WAL archived to object storage in that region too. Regional failover is a human decision with a runbook, because promoting across regions during a partition risks split brain and the application has to move with it. Test both quarterly: kill a zone's database node under load, and run a regional promotion in a game day, measuring actual data loss and time.

    </details>

13. A team wants to run their own PostgreSQL on Kubernetes instead of a managed service. What do you ask? `hard`

    <details>
    <summary>Answer</summary>

    What they get that the managed service doesn't give (extensions, versions, cost at their size), and who's on call for it at 3am. Then the specifics: which operator handles failover and fencing, and has it been tested with node loss, zone loss and API-server unavailability; storage class performance and what happens to a volume when its node dies (some zonal volumes can't move); backups to another account with daily restore tests; how upgrades work; and how pod disruption budgets and node drains interact with the primary. If those answers are solid and someone owns them, fine. If not, the managed service's cost is usually smaller than one data-loss incident.

    </details>

## Links

- PostgreSQL docs: [WAL settings](https://www.postgresql.org/docs/current/runtime-config-wal.html), [replication settings](https://www.postgresql.org/docs/current/runtime-config-replication.html), [monitoring stats](https://www.postgresql.org/docs/current/monitoring-stats.html), [routine vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html), [ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html), [CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html), [error handling](https://www.postgresql.org/docs/current/runtime-config-error-handling.html)
- [PgBouncer configuration](https://www.pgbouncer.org/config.html) and [features](https://www.pgbouncer.org/features.html); [Patroni dynamic configuration](https://patroni.readthedocs.io/en/latest/dynamic_configuration.html) and [watchdog](https://patroni.readthedocs.io/en/latest/watchdog.html); [gh-ost](https://github.com/github/gh-ost)
- Postmortems: [GitLab, January 2017](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/), [GitHub, October 2018](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/), [Sentry, transaction ID wraparound](https://blog.sentry.io/transaction-id-wraparound-in-postgres/)
