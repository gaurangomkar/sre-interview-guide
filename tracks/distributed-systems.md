# Distributed systems and design track: zero to staff

From "why does every network call need a timeout?" to staff-level system design interviews (NALSD) and failure modes like metastable outages. This is the track that most separates senior and staff candidates.

**Total time:** roughly 3-4 months part-time; 4-6 weeks for steps 5-9 if you already design production systems.
**You need:** Docker for the labs.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Networking](../path/1-beginner/networking.md) and [programming](../path/1-beginner/programming.md) | 1 | see those pages |
| 2 | [Data stores](../path/2-intermediate/data-stores.md) | 2 | 15-20 h |
| 3 | [Distributed systems for SREs](../path/3-advanced/distributed-systems.md) | 3 | 10-12 h |
| 4 | [Lab 11: retry storm](../labs/11-retry-storm/README.md) and [lab 13: Kafka consumer lag](../labs/13-kafka-consumer-lag/README.md) | 4 | 2 h |
| 5 | [NALSD: non-abstract large system design](../path/3-advanced/nalsd.md) and [capacity planning](../path/3-advanced/capacity-planning.md) | 3 | 8-10 h |
| 6 | [Distributed systems at scale](../path/4-staff/distributed-systems-at-scale.md) | 4 | 20-25 h |
| 7 | [Queues and streaming](../path/4-staff/queues-and-streaming.md) and [databases and storage](../path/4-staff/databases-and-storage.md) | 4 | 15-20 h |
| 8 | [Cloud and multi-region](../path/4-staff/cloud-and-multi-region.md) and [capacity planning maths](../path/4-staff/capacity-planning-math.md) | 4 | 15-20 h |
| 9 | [The design round](../interview/rounds/design.md) and [NALSD walkthroughs](../interview/nalsd-walkthroughs.md) | 4 | 15-20 h |

## Step by step

### 1. Networking and programming

- **Prerequisites:** the [networking](networking.md) and [programming](programming.md) tracks' first steps.
- **You'll learn:** TCP, DNS, load balancers; writing code with timeouts and retries.
- **Checkpoint:** you can explain what happens to a client when a server is slow, not down.

### 2. Data stores

- **Prerequisites:** step 1.
- **You'll learn:** SQL, indexes, transactions and isolation, replication, backups, caches.
- **Checkpoint:** the page's exercises, including the lost-update demo.

### 3. Distributed systems for SREs

- **Prerequisites:** step 2.
- **You'll learn:** timeouts, retries and deadlines, idempotency, delivery semantics, queues and backpressure, overload, caching, replication and consistency, quorums; the arithmetic (retry amplification, Little's law, queue growth).
- **Checkpoint:** the page's six exercises.

### 4. Labs 11 and 13

- **Prerequisites:** step 3.
- **You'll practise:** a retry storm that outlives its trigger, and consumer lag that more workers don't fix.
- **Checkpoint:** both `check.sh` scripts pass.

### 5. NALSD and capacity

- **Prerequisites:** step 3.
- **You'll learn:** Google's non-abstract design method, back-of-envelope numbers, forecasting and headroom.
- **Checkpoint:** a design with real numbers for machines, disks and bandwidth, in 45 minutes.

### 6. Distributed systems at scale

- **Prerequisites:** steps 4-5.
- **You'll learn:** consensus, tail latency and fan-out, retry budgets, load shedding, metastable failures, cells and shuffle sharding, leases and fencing, partitioning and hot keys.
- **Checkpoint:** the page's failure scenarios and interview questions at staff depth.

### 7. Queues and storage at depth

- **Prerequisites:** step 6.
- **You'll learn:** Kafka and queue failure modes, storage engines, replication internals, backup and restore at scale.
- **Checkpoint:** design a pipeline that survives a broker or disk loss without losing or duplicating effects.

### 8. Multi-region and capacity maths

- **Prerequisites:** step 7.
- **You'll learn:** regions, cells, static stability, failover patterns, real provider outages; queueing and headroom arithmetic.
- **Checkpoint:** a multi-region design with failover time, data loss window and cost stated.

### 9. The design round

- **Prerequisites:** steps 5-8.
- **You'll practise:** real prompts from candidate reports, with timed walkthroughs.
- **Checkpoint:** three mock design rounds with a friend, each finished in time with numbers and failure modes.

## You've finished the track when

- You can reason about any call chain's timeouts, retries and idempotency with numbers.
- You can explain consensus, replication and consistency trade-offs and their failure modes.
- You can design a system end to end with capacity, failure domains and a migration plan, inside a 45-minute interview.
