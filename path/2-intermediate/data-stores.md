# Data stores: SQL, transactions and caches

Part of the [data track](../../tracks/data.md). **Prerequisites:** [programming](../1-beginner/programming.md) and [Linux fundamentals](../1-beginner/linux.md). No database background needed: this page starts at "what is a table".

Most outages that aren't a bad deploy end up at a database: a slow query, a lock, a full disk, a replica that fell behind, a connection limit. You don't need to be a DBA, but you need to read a query plan, know what a transaction protects you from, and know which questions to ask when the database is "slow".

**Time:** 12-16 hours, with a PostgreSQL container to practise in.

## Set up a practice database

```bash
docker run -d --name pg -e POSTGRES_PASSWORD=pass -p 127.0.0.1:5432:5432 postgres:17-alpine
docker exec -it pg psql -U postgres
```

Every example below was run on PostgreSQL 17 with this schema and data:

```sql
CREATE TABLE customers (
  id      bigserial PRIMARY KEY,
  email   text UNIQUE NOT NULL,
  country text NOT NULL
);
CREATE TABLE orders (
  id          bigserial PRIMARY KEY,
  customer_id bigint NOT NULL REFERENCES customers(id),
  status      text NOT NULL,
  total_cents int  NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);
INSERT INTO customers (email, country)
  SELECT 'user'||g||'@example.com', (ARRAY['IE','GB','DE','US'])[1+g%4]
  FROM generate_series(1,10000) g;
INSERT INTO orders (customer_id, status, total_cents, created_at)
  SELECT 1+(g%10000), (ARRAY['paid','paid','paid','refunded','pending'])[1+g%5],
         100+(g*37)%9000, now() - (g % 720) * interval '1 hour'
  FROM generate_series(1,200000) g;
ANALYZE;
```

## Relational basics

A **table** is a set of rows with the same columns. Each column has a type (`bigint`, `text`, `timestamptz`). A **primary key** identifies each row uniquely. A **foreign key** (`customer_id REFERENCES customers(id)`) says a value must exist in another table, and the database enforces it: you can't insert an order for a customer who doesn't exist.

Splitting data into tables so each fact lives in one place is **normalisation**. A customer's email is stored once in `customers`, not copied onto every order, so changing it is one update.

### Reading data

```sql
SELECT id, status, total_cents FROM orders WHERE customer_id = 42 ORDER BY created_at DESC LIMIT 5;
SELECT status, count(*) FROM orders GROUP BY status;
SELECT count(*) FROM orders WHERE created_at > now() - interval '1 day';
```

`WHERE` filters rows, `GROUP BY` collapses them into groups, aggregate functions (`count`, `sum`, `avg`, `max`) work on each group, `HAVING` filters groups, `ORDER BY` sorts and `LIMIT` cuts.

### Joins

A join combines rows from two tables on a condition.

```sql
-- revenue per country from paid orders
SELECT c.country, count(*) AS orders, sum(o.total_cents)/100.0 AS revenue
FROM orders o
JOIN customers c ON c.id = o.customer_id
WHERE o.status = 'paid'
GROUP BY c.country
ORDER BY revenue DESC;
```

- `JOIN` (inner): only rows that match on both sides.
- `LEFT JOIN`: every row from the left table, with NULLs where the right side has no match. The classic use is "find rows with no match":

```sql
SELECT count(*) FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.id IS NULL;      -- customers who never ordered
```

### Writing data

```sql
INSERT INTO customers (email, country) VALUES ('a@example.com', 'IE');
UPDATE orders SET status = 'refunded' WHERE id = 17;
DELETE FROM orders WHERE status = 'pending' AND created_at < now() - interval '30 days';
```

Two habits that prevent incidents: run the `WHERE` as a `SELECT count(*)` first to see how many rows you're about to change, and do it inside a transaction (`BEGIN; ... ; ROLLBACK;` until you're sure).

## Indexes

Without an index, finding rows means reading the whole table. This is the plan PostgreSQL chose for one customer's orders before any index existed:

```text
EXPLAIN ANALYZE SELECT * FROM orders WHERE customer_id = 42;

 Seq Scan on orders  (cost=0.00..4167.00 rows=20 width=34) (actual time=0.010..8.072 rows=20 loops=1)
   Filter: (customer_id = 42)
   Rows Removed by Filter: 199980
 Execution Time: 8.089 ms
```

It read 200,000 rows to return 20. Add an index and run it again:

```text
CREATE INDEX orders_customer_id_idx ON orders (customer_id);

 Bitmap Heap Scan on orders  (cost=4.45..78.13 rows=20 width=34) (actual time=0.045..0.074 rows=20 loops=1)
   Recheck Cond: (customer_id = 42)
   ->  Bitmap Index Scan on orders_customer_id_idx  (cost=0.00..4.45 rows=20 width=0) (actual time=0.038..0.038 rows=20 loops=1)
         Index Cond: (customer_id = 42)
 Execution Time: 0.102 ms
```

About 80 times faster, and it stays fast as the table grows, because a B-tree index lookup is O(log n).

### How to read EXPLAIN

- `EXPLAIN` shows the plan and the planner's **estimates**. `EXPLAIN ANALYZE` actually runs the query and adds **actual** times and row counts ([PostgreSQL: using EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html)). Don't `EXPLAIN ANALYZE` a `DELETE` on production unless it's inside a transaction you roll back.
- Read from the innermost (most indented) node out.
- `Seq Scan` on a big table with a selective filter usually means a missing index.
- Compare estimated `rows=` with actual `rows=`. A big difference means the statistics are stale (run `ANALYZE`) or the planner can't estimate the condition, and it's probably choosing a bad plan.
- `Rows Removed by Filter` large compared with rows returned: the index isn't doing the filtering.

### Composite indexes and column order

An index on `(status, created_at)` is sorted by status, then by time within each status. The PostgreSQL docs put the rule this way: equality on the leading columns plus a range on the next column limit how much of the index is scanned ([multicolumn indexes](https://www.postgresql.org/docs/current/indexes-multicolumn.html)).

```sql
CREATE INDEX orders_status_created_idx ON orders (status, created_at);
-- good fit: equality on status, range on created_at
EXPLAIN SELECT id FROM orders WHERE status = 'pending' AND created_at > now() - interval '1 day';
--   Bitmap Index Scan on orders_status_created_idx  (cost=0.00..21.57 ...)
-- poor fit: no condition on the leading column
EXPLAIN SELECT id FROM orders WHERE created_at > now() - interval '1 day';
--   Bitmap Index Scan on orders_status_created_idx  (cost=0.00..2228.30 ...)
```

The second query still used the index, but it had to scan all of it (cost 2228 against 21), because without a status the matching times are spread through every status section. An index on `created_at` alone, or `(created_at, status)`, fits that query.

### What indexes cost

Every index is updated on every insert, and on updates to its columns. Each one uses disk and memory. Unused indexes are pure cost: `pg_stat_user_indexes.idx_scan = 0` over a long period means nobody reads it. On a big busy table, create indexes with `CREATE INDEX CONCURRENTLY` so writes aren't blocked while it builds.

### Clustered and heap tables

- **MySQL InnoDB** stores the rows inside the primary key's B-tree (the **clustered index**). Secondary indexes store the primary key, and a lookup through one goes to the clustered index for the row ([MySQL: clustered and secondary indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html)). A long primary key makes every secondary index bigger, and random UUID primary keys scatter inserts across the tree.
- **PostgreSQL** keeps rows in a separate **heap**, and all indexes are secondary: an index scan reads the index, then the heap ([index-only scans](https://www.postgresql.org/docs/current/indexes-index-only-scans.html)).

## Transactions and ACID

A **transaction** groups statements so they succeed or fail together.

```sql
BEGIN;
UPDATE accounts SET balance = balance - 30 WHERE id = 1;
UPDATE accounts SET balance = balance + 30 WHERE id = 2;
COMMIT;      -- or ROLLBACK; to undo both
```

**ACID** is what a transaction promises:

| Letter | Meaning | What breaks without it |
|---|---|---|
| Atomicity | all statements apply or none do | money leaves one account and never arrives |
| Consistency | constraints (keys, `NOT NULL`, `CHECK`) hold after every commit | orders pointing at customers who don't exist |
| Isolation | concurrent transactions don't see each other's half-done work, to a degree set by the isolation level | two requests overwrite each other's changes |
| Durability | once `COMMIT` returns, the change survives a crash | a confirmed payment disappears after a power cut |

Durability comes from the **write-ahead log** (WAL in PostgreSQL, redo log in InnoDB): the change is written and flushed to the log before commit returns, and replayed after a crash. The [staff databases page](../4-staff/databases-and-storage.md) covers what that means for replication and failover.

### Isolation levels

The SQL standard defines four levels by which anomalies they allow. The ones you'll meet:

- **Dirty read:** seeing another transaction's uncommitted change.
- **Non-repeatable read:** reading the same row twice in one transaction and getting different values.
- **Phantom read:** re-running a query and getting a different set of rows ([PostgreSQL docs](https://www.postgresql.org/docs/current/transaction-iso.html) define these).
- **Lost update:** two transactions read a value, both compute a new one, the second write silently replaces the first.

Defaults differ, which matters when you move between databases:

- **PostgreSQL:** Read Committed is the default. Each statement sees data committed before it started ([transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html)).
- **MySQL InnoDB:** Repeatable Read is the default. Plain reads in a transaction see the snapshot from the first read, and range locks (gap and next-key locks) block inserts into ranges a locking statement scanned ([InnoDB isolation levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)).

### A lost update, reproduced

Balance starts at 100. Session A reads it, the app computes 100 - 30 = 70, and writes 70. Meanwhile session B subtracts 50 and commits:

```sql
-- session A                                   -- session B
BEGIN;
SELECT balance FROM accounts WHERE id = 1;     -- 100
                                               UPDATE accounts SET balance = balance - 50 WHERE id = 1;  -- commits, 50
UPDATE accounts SET balance = 70 WHERE id = 1;
COMMIT;
-- final balance: 70. It should be 20. B's change is lost.
```

This ran exactly like that on PostgreSQL's default Read Committed. Three fixes:

1. **Let the database do the arithmetic:** `UPDATE accounts SET balance = balance - 30 WHERE id = 1`. The update waits for B's row lock and applies to the new value.
2. **Lock the row when you read it:** `SELECT balance FROM accounts WHERE id = 1 FOR UPDATE;`. B waits until A commits.
3. **Use Repeatable Read or Serializable and retry.** Running session A at `BEGIN ISOLATION LEVEL REPEATABLE READ` made PostgreSQL refuse A's update with `ERROR: could not serialize access due to concurrent update`. The application must catch that and retry the whole transaction.

Optimistic locking is the application-level version of option 3: add a `version` column and `UPDATE ... SET balance = 70, version = version + 1 WHERE id = 1 AND version = 7`. If zero rows changed, someone else got there first; re-read and retry.

### Locks and long transactions

Writes lock the rows they change until commit. PostgreSQL uses MVCC, so reading never blocks writing and writing never blocks reading ([MVCC intro](https://www.postgresql.org/docs/current/mvcc-intro.html)), but two writers to the same row queue up. A transaction left open (a script that ran `BEGIN` and is waiting on a human, or an app that forgot to commit) holds its locks and, in PostgreSQL, stops `VACUUM` from cleaning up dead row versions anywhere in the database.

```sql
-- what's running, and for how long
SELECT pid, state, now() - xact_start AS xact_age, wait_event_type, left(query, 60)
FROM pg_stat_activity WHERE state <> 'idle' ORDER BY xact_age DESC NULLS LAST;
-- who is blocking whom
SELECT pid, pg_blocking_pids(pid) AS blocked_by, left(query, 60)
FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0;
```

A **deadlock** is two transactions each waiting for a lock the other holds. Databases detect it and abort one of them. Prevent it by touching rows in the same order everywhere (for example, always lock the lower account ID first).

## MySQL and PostgreSQL compared

Both are mature, both run huge production systems, and most SRE work is the same on either. The differences that come up in operations and interviews:

| | PostgreSQL | MySQL (InnoDB) |
|---|---|---|
| Default isolation | Read Committed | Repeatable Read |
| Table storage | heap; all indexes secondary | clustered on the primary key |
| Old row versions | kept in the table; `VACUUM` (autovacuum) removes them | kept in undo logs; purged in the background |
| Connections | one process per connection; use a pooler such as PgBouncer | one thread per connection; handles more connections, still benefits from pooling |
| Replication | WAL streaming (physical), asynchronous by default; logical replication too | binlog-based; asynchronous by default, semi-synchronous available |
| Online schema changes | many `ALTER`s are quick but take a brief exclusive lock; set `lock_timeout` | tools such as gh-ost or pt-online-schema-change for big tables |
| Typical "it's slow" first look | `pg_stat_activity`, `pg_stat_statements`, `EXPLAIN (ANALYZE, BUFFERS)` | `SHOW PROCESSLIST`, `performance_schema`, slow query log, `EXPLAIN ANALYZE` |
| Common surprise | table bloat and transaction ID wraparound if vacuum can't keep up | replication lag from one huge transaction; gap-lock deadlocks under Repeatable Read |

PostgreSQL streaming replication is asynchronous by default, so a replica can be slightly behind the primary ([PostgreSQL high availability](https://www.postgresql.org/docs/current/warm-standby.html)). That's why reading your own write from a replica can show old data.

## Replication, backups and the read path

- **Primary and replicas.** All writes go to the primary; replicas apply its log and serve reads. Replication lag is the gap. Reads that must see the latest write (a user's own profile after saving) go to the primary.
- **Failover.** When the primary dies, a replica is promoted. With asynchronous replication, the last few transactions on the old primary can be lost. Tools such as Patroni (PostgreSQL) or Orchestrator (MySQL) automate it.
- **Backups.** A nightly dump plus continuous log archiving gives point-in-time recovery: restore the dump, replay the logs to one second before someone ran `DELETE` without a `WHERE`. A replica is not a backup; it replays the `DELETE` too. A backup you haven't restored is a hope, not a backup.
- **Connection pooling.** Opening a connection is expensive and each one uses server memory. Apps use a pool; at scale a central pooler sits in front of the database.

## Beyond relational

| Kind | Examples | Good for | Watch out for |
|---|---|---|---|
| Key-value / cache | Redis, Memcached | sessions, rate-limit counters, caching expensive reads | memory limits and eviction; data loss on restart if persistence is off |
| Document | MongoDB, DynamoDB (also key-value) | flexible records read by key | queries the access pattern didn't plan for; hot partitions |
| Wide-column | Cassandra, ScyllaDB, Bigtable | huge write volume, time series by key | modelling by query; tombstones from deletes; tunable consistency |
| Search | Elasticsearch, OpenSearch | full-text search, log search | heap size, shard count, mapping explosions |
| Time series | Prometheus TSDB, InfluxDB, TimescaleDB | metrics | label cardinality ([lab 12](../../labs/12-tsdb-cardinality/)) |
| Log / stream | Kafka, Redis Streams, Kinesis | event pipelines, decoupling services | consumer lag, partitions, delivery guarantees ([queues and streaming](../4-staff/queues-and-streaming.md)) |

### Caching in front of a database

**Cache-aside** is the common pattern: the app reads the cache; on a miss it reads the database and writes the result to the cache with a TTL. On a write, it updates the database and deletes the cache key.

```python
def get_user(user_id):
    key = f"user:{user_id}"
    cached = redis.get(key)
    if cached is not None:
        return json.loads(cached)
    user = db.fetch_user(user_id)
    redis.set(key, json.dumps(user), ex=300)    # 5-minute TTL caps staleness
    return user
```

What goes wrong:

- **Stampede.** A hot key expires and a thousand requests miss at once and all hit the database. Fixes: one request refreshes while others wait or serve the stale value (a lock or "single flight"), or refresh slightly before expiry, with jitter on TTLs.
- **Cold cache.** After a cache restart or flush, the database takes full read load it was never sized for. Warm it gradually, or shed load.
- **Memory full.** Redis's eviction behaviour is set by `maxmemory-policy`. The default in `redis.conf` is `noeviction`, which returns errors on writes once the limit is reached ([redis.conf](https://raw.githubusercontent.com/redis/redis/unstable/redis.conf), [eviction docs](https://redis.io/docs/latest/develop/reference/eviction/)). A cache usually wants `allkeys-lru` or `allkeys-lfu`.
- **Persistence.** Redis can snapshot (RDB) or log every write (AOF); with AOF's default `appendfsync everysec` you can lose about a second of writes on a crash ([Redis persistence](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)). If the data matters, it shouldn't live only in a cache.

## Exercises

Use the practice database above. Solutions were checked against it.

1. Write a query that returns the three customers (by email) with the most revenue from paid orders.

   <details>
   <summary>Solution</summary>

   ```sql
   SELECT c.email, sum(o.total_cents) AS cents
   FROM customers c JOIN orders o ON o.customer_id = c.id
   WHERE o.status = 'paid'
   GROUP BY c.email
   ORDER BY cents DESC
   LIMIT 3;
   ```

   On the practice data this returns `user7028@example.com` (108980), `user5082@example.com` and `user3136@example.com`. Group by `c.id` instead if emails could repeat; here they're unique.

   </details>

2. Insert three customers with no orders, then count customers who have never ordered, two different ways.

   <details>
   <summary>Solution</summary>

   ```sql
   INSERT INTO customers (email, country)
     SELECT 'new'||g||'@example.com', 'IE' FROM generate_series(1,3) g;
   SELECT count(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL;
   SELECT count(*) FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);
   ```

   Both return 3. `NOT EXISTS` is often clearer and is safe with NULLs, unlike `NOT IN (subquery)`, which returns nothing if the subquery yields a NULL.

   </details>

3. The query `SELECT id FROM orders WHERE status = 'pending' AND created_at > now() - interval '1 day'` is slow. Find out why and fix it.

   <details>
   <summary>Solution</summary>

   `EXPLAIN` shows a `Parallel Seq Scan on orders` with both conditions in the `Filter`. Create `CREATE INDEX CONCURRENTLY orders_status_created_idx ON orders (status, created_at);`. The plan becomes a `Bitmap Index Scan on orders_status_created_idx` with both conditions in the `Index Cond`, and the estimated cost drops from about 5,150 to about 1,700 (most of what's left is fetching the 1,100 rows from the heap). Equality column first, range column second.

   </details>

4. Two workers both run "read stock; if stock > 0, set stock = stock - 1" for the last item. Both succeed. Explain what happened and give two fixes.

   <details>
   <summary>Solution</summary>

   A lost update (or a race on a check-then-act): both read stock = 1 before either wrote, both decided to sell. Fix 1: one atomic statement, `UPDATE items SET stock = stock - 1 WHERE id = $1 AND stock > 0`, and treat "0 rows updated" as sold out. Fix 2: `SELECT stock FROM items WHERE id = $1 FOR UPDATE` inside a transaction so the second worker waits and then sees 0. Optimistic locking with a version column also works.

   </details>

5. Your app's reads go to a replica. A user changes their display name, the page reloads and shows the old name. Why, and what do you do?

   <details>
   <summary>Solution</summary>

   Replication lag: the write went to the primary and the replica hadn't applied it when the read arrived. Options: read the user's own data from the primary for a short time after they write (read-your-writes), route by session, or have the app wait until the replica has replayed past the write's log position. Also check how big the lag actually is; if it's seconds, find out why.

   </details>

6. A migration `ALTER TABLE orders ADD COLUMN note text;` hangs and the site starts timing out. What's going on?

   <details>
   <summary>Solution</summary>

   The `ALTER` needs an exclusive lock on the table. It's waiting behind a long-running query or an idle-in-transaction session that holds a lock on `orders`, and every new query on `orders` now queues behind the `ALTER`. Find the blocker with `pg_blocking_pids`, cancel the `ALTER` to restore traffic, then retry with `SET lock_timeout = '3s'` so it gives up instead of blocking everyone. The [staff databases page](../4-staff/databases-and-storage.md) goes deeper.

   </details>

7. You add Redis as a cache in front of a product catalogue. A week later the database falls over every day at midnight. What do you suspect?

   <details>
   <summary>Solution</summary>

   Something makes many keys expire or get dropped at once: keys written by a midnight batch job with the same TTL, or a nightly cache flush or restart. All of them miss together and the database takes the full read load (a stampede). Add jitter to TTLs, refresh hot keys before they expire, collapse concurrent misses for the same key into one database read, and make sure the database can survive a cold cache or that traffic sheds gracefully.

   </details>

8. Explain to a new engineer why a database replica isn't a backup.

   <details>
   <summary>Solution</summary>

   A replica copies every change, including mistakes. A `DELETE` without a `WHERE`, a bad migration or corruption from an application bug reaches the replica within seconds. A backup is a copy from a point in time that you can restore from, ideally with log archiving so you can recover to just before the mistake, stored somewhere the same mistake or attacker can't reach, and restored regularly to prove it works.

   </details>

## Interview questions

1. What's the difference between an inner join and a left join? `easy`

   <details>
   <summary>Answer</summary>

   An inner join returns only rows that match in both tables. A left join returns every row from the left table, with NULLs for the right table's columns where there's no match. Use a left join with `WHERE right.id IS NULL` to find rows with no match.

   </details>

2. A query got slow overnight with no code change. How do you investigate? `medium`

   <details>
   <summary>Answer</summary>

   Example answer: First check whether it's the query or the database: are other queries slow too (CPU, I/O, locks, connections)? Then `EXPLAIN (ANALYZE, BUFFERS)` the query and compare with a known good plan if one was saved. Common causes with no code change: the data grew past the point where the planner switches plans, statistics are stale so estimates are far off (`ANALYZE` the table), table bloat because vacuum is behind, a dropped or invalid index, a lock held by a long transaction, or a noisy neighbour on shared storage. `pg_stat_statements` shows whether its mean time changed and when.

   </details>

3. What does each letter of ACID protect against? `easy`

   <details>
   <summary>Answer</summary>

   Atomicity: partial changes (all or nothing). Consistency: constraint violations. Isolation: interference between concurrent transactions, to the degree the isolation level allows. Durability: losing committed data in a crash, provided by the write-ahead log being flushed before commit returns.

   </details>

4. PostgreSQL and MySQL have different default isolation levels. What are they and why might it matter when migrating an app? `medium`

   <details>
   <summary>Answer</summary>

   PostgreSQL defaults to Read Committed; MySQL InnoDB to Repeatable Read. Code that relied on MySQL's snapshot for the whole transaction (reading the same rows twice and expecting the same values) can behave differently on PostgreSQL. In the other direction, MySQL's gap locks under Repeatable Read can cause deadlocks or blocked inserts that the app never saw on PostgreSQL. Either way, check the code paths that read-then-write and make them use atomic updates, `SELECT ... FOR UPDATE` or retries.

   </details>

5. When would you not add an index? `medium`

   <details>
   <summary>Answer</summary>

   When the table is small enough that a scan is cheap; when the column has few distinct values and queries match a big share of rows (an index on a boolean usually isn't used); when the table is write-heavy and the query is rare, because every index slows every insert; and when an existing composite index already covers the query through its leading columns.

   </details>

6. Explain a lost update and how to prevent it. `medium`

   <details>
   <summary>Answer</summary>

   Two transactions read the same value, each computes a new value from what it read, and the second write replaces the first, so one change disappears. Prevent it with an atomic update (`SET x = x - 1`), a row lock on read (`SELECT ... FOR UPDATE`), optimistic locking with a version column, or a stricter isolation level with retries on serialization errors.

   </details>

7. What's cache-aside, and what's a cache stampede? `medium`

   <details>
   <summary>Answer</summary>

   Cache-aside: the app checks the cache, and on a miss loads from the database and fills the cache with a TTL; writes go to the database and invalidate the key. A stampede is many concurrent misses for the same hot key, usually when it expires, all hitting the database together. Prevent it with request coalescing (one loader per key), early refresh, TTL jitter, and serving stale data while refreshing.

   </details>

8. Your primary database fails and a replica is promoted. What can go wrong? `hard`

   <details>
   <summary>Answer</summary>

   Example answer: With asynchronous replication, transactions committed on the old primary but not yet replicated are lost. If the old primary comes back and still accepts writes, you have split brain: two primaries diverging, so you need fencing (shut it off, revoke its address). Clients may keep connecting to the old address until DNS or the proxy updates. The new primary may be cold (empty buffer cache) and slow at first. Remaining replicas need to follow the new primary. And the app needs to retry the writes that failed during the switch, which is only safe if they're idempotent.

   </details>

## Checkpoint: you can now

- write SELECTs with joins, grouping and aggregates, and change data safely inside a transaction
- read an `EXPLAIN ANALYZE` plan and add the right index, including column order for composite indexes
- explain ACID, the main isolation anomalies and the PostgreSQL and MySQL defaults
- reproduce and fix a lost update three different ways
- find long transactions and lock blockers
- explain replication lag, failover risk and why replicas aren't backups
- choose between relational, key-value, document, wide-column and stream stores, and run a cache without stampedes

**Next:** [queues and streaming](../4-staff/queues-and-streaming.md) and [lab 13](../../labs/13-kafka-consumer-lag/), then [databases and storage reliability](../4-staff/databases-and-storage.md) at staff depth.
