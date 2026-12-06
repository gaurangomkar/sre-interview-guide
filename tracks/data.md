# Data track: zero to staff

Databases, caches and message queues, from "what is a table" to running replicated databases and Kafka at staff interview depth. Each step lists what you need first, what you'll be able to do after it, a rough part-time time estimate and a checkpoint to pass before moving on.

**Total time:** roughly 2-3 months part-time from zero; 3-4 weeks for steps 5-9 if you already run databases.
**You need:** Docker, to run PostgreSQL and the Kafka lab locally.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [SQL basics: tables, keys, queries and joins](../path/2-intermediate/data-stores.md#relational-basics) | 2 | 6-8 h |
| 2 | [Indexes and query plans](../path/2-intermediate/data-stores.md#indexes) | 2 | 4-6 h |
| 3 | [Transactions, isolation and locks](../path/2-intermediate/data-stores.md#transactions-and-acid) | 2 | 4-6 h |
| 4 | [MySQL vs PostgreSQL, replication, backups and caches](../path/2-intermediate/data-stores.md#mysql-and-postgresql-compared) | 2 | 4-6 h |
| 5 | [Queues and streaming](../path/4-staff/queues-and-streaming.md) | 4 | 10-12 h |
| 6 | [Lab 13: Kafka consumer lag](../labs/13-kafka-consumer-lag/README.md) | 4 | 1 h |
| 7 | [Databases and storage reliability](../path/4-staff/databases-and-storage.md) | 4 | 15-20 h |
| 8 | [Distributed systems at staff level](../path/4-staff/distributed-systems-at-scale.md): consensus, exactly-once, partitioning, backpressure | 4 | 10-15 h |
| 9 | [Lab 10: etcd database space exceeded](../labs/10-etcd-nospace/README.md) and [lab 11: retry storm](../labs/11-retry-storm/README.md) | 4 | 2-3 h |
| 10 | [NALSD walkthroughs](../interview/nalsd-walkthroughs.md): size storage, replication and queues with numbers | 4 | 6-8 h |

## Step by step

### 1. SQL basics

- **Prerequisites:** [programming](../path/1-beginner/programming.md) and Docker installed. No database experience.
- **You'll learn:** tables, types, primary and foreign keys, normalisation; SELECT with WHERE, GROUP BY and aggregates; inner and left joins; INSERT, UPDATE and DELETE done safely.
- **Checkpoint:** exercises 1 and 2 on the data stores page, without looking at the solutions.

### 2. Indexes and query plans

- **Prerequisites:** step 1.
- **You'll learn:** B-tree indexes, reading `EXPLAIN` and `EXPLAIN ANALYZE`, composite index column order, what indexes cost, clustered (InnoDB) versus heap (PostgreSQL) storage.
- **Checkpoint:** exercise 3. You can look at a plan and say whether the planner's row estimates are right and which index would help.

### 3. Transactions, isolation and locks

- **Prerequisites:** step 2.
- **You'll learn:** ACID, the write-ahead log, isolation anomalies, the PostgreSQL and MySQL defaults, a lost update reproduced and fixed three ways, optimistic locking, finding blockers and long transactions, deadlocks.
- **Checkpoint:** exercises 4 and 6. You can reproduce the lost update in two `psql` sessions yourself.

### 4. MySQL vs PostgreSQL, replication, backups and caches

- **Prerequisites:** step 3.
- **You'll learn:** how the two big open-source databases differ operationally; primary and replicas, replication lag, failover; point-in-time recovery; NoSQL families; cache-aside, stampedes, Redis eviction and persistence.
- **Checkpoint:** exercises 5, 7 and 8, and the data stores page's interview questions out loud.

### 5. Queues and streaming

- **Prerequisites:** step 4, and the retries and backpressure sections of [distributed systems at staff level](../path/4-staff/distributed-systems-at-scale.md). The page starts from what a queue is, so this jump to tier 4 is bridged inside it.
- **You'll learn:** queues versus logs, delivery guarantees and what "exactly once" really covers, Kafka partitions, ISR, acks and consumer groups, rebalancing, Redis Streams, RabbitMQ and SQS; what to alert on, draining backlogs, poison messages, the outbox pattern.
- **Checkpoint:** you can answer that page's ten interview questions, and explain why RF 3 with `min.insync.replicas=2` is the usual choice.

### 6. Lab 13

- **Prerequisites:** step 5.
- **You'll practise:** a consumer group that more workers didn't speed up.
- **Checkpoint:** you find the cause from `kafka-consumer-groups.sh --describe` before reading the hints, and can list the three caveats of adding partitions.

### 7. Databases and storage reliability

- **Prerequisites:** steps 3-4.
- **You'll learn:** what "committed" means on disk, synchronous and asynchronous replication, failover and split brain, backups and restore testing, vacuum and XID wraparound, connection pooling, schema migrations at scale.
- **Checkpoint:** the page's interview questions out loud, including designing backups for a 10 TB database with a 5-minute RPO.

### 8. Distributed systems at staff level

- **Prerequisites:** step 7.
- **You'll learn:** consensus and quorums, leases and fencing, exactly-once as a whole-system property, partitioning and hot keys, backpressure, metastable failures.
- **Checkpoint:** you can explain fencing tokens and why a lease alone doesn't prevent two writers.

### 9. Labs 10 and 11

- **Prerequisites:** step 8.
- **You'll practise:** etcd refusing all writes after hitting its space quota, and a retry storm that outlives its trigger.
- **Checkpoint:** both labs' `check.sh` pass after your fix, and you can explain each failure in three sentences.

### 10. Design practice

- **Prerequisites:** steps 5-9.
- **You'll practise:** sizing storage, replicas, partitions and queues with real numbers in a NALSD-style design.
- **Checkpoint:** in a 45-minute mock, you can size a Kafka cluster and a database tier for a stated load, and name what fails first.

## You've finished the track when

- You can write and tune SQL, read plans, and explain isolation levels with a concrete anomaly for each.
- You can run a failover, a point-in-time restore and a consumer-lag incident in your head, step by step, including what to check before each action.
- You've done labs 10, 11 and 13.
