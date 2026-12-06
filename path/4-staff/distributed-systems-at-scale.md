# Distributed systems at staff level

The [advanced distributed systems page](../3-advanced/distributed-systems.md) covers timeouts, retries, idempotency and replication one at a time. At staff level the questions are about how those pieces interact across hundreds of services: why a 43-second network blip turned into a day of degradation, why adding retries made an outage longer, and how you design so one bad deploy or one noisy customer can't take everything down. This page covers the mechanics and the numbers you should be able to work out on a whiteboard.

## How it works underneath

### Consensus and quorums

- Consensus lets a group of machines agree on one sequence of values even when some of them crash. Paxos was the first solution; Raft, Zab and others solve the same problem ([SRE book, managing critical state](https://sre.google/sre-book/managing-critical-state/)). etcd, Consul and ZooKeeper are the systems you'll meet in practice.
- Raft in one paragraph: one node is the **leader** for a numbered **term**. It appends client writes to its log, sends them to followers, and commits an entry once a **majority** has stored it. Followers that don't hear heartbeats within the election timeout start an election; a candidate needs votes from a majority, and nodes only vote for candidates whose log is at least as up to date as their own, so a committed entry is never lost ([Raft](https://raft.github.io/)).
- These algorithms handle **crash** failures, not **Byzantine** ones (nodes that lie because of bugs or attackers). That's the normal trade-off in infrastructure.
- Every committed write costs at least one network round trip from the leader to a majority, plus a durable disk write on each of them. Consensus latency is therefore set by your **slowest majority member**, not your fastest. Put replicas in different failure domains, but remember that cross-region round trips go straight into write latency.

**Quorum math.** With N members, a quorum is ⌊N/2⌋ + 1, and the group tolerates ⌊(N−1)/2⌋ failures.

| Members | Quorum | Failures tolerated | P(no quorum) if each member is independently up 99% of the time |
| ------- | ------ | ------------------ | ---------------------------------------------------------------- |
| 3       | 2      | 1                  | ~3 × 10⁻⁴                                                        |
| 4       | 3      | 1                  | worse than 3: more members, same tolerance                       |
| 5       | 3      | 2                  | ~1 × 10⁻⁵                                                        |
| 7       | 4      | 3                  | ~3 × 10⁻⁷                                                        |

The independence assumption is the part to attack in an interview. Three replicas in one rack, one power feed or one cloud zone fail together, and then the maths above means nothing. The SRE book recommends five replicas for consensus systems so you can lose one to maintenance and still survive an unplanned failure ([managing critical state](https://sre.google/sre-book/managing-critical-state/)).

**Leaderless quorums** (Dynamo-style stores such as Cassandra) use N replicas, a write quorum W and a read quorum R. If R + W > N, every read set overlaps every write set, so a read sees the latest acknowledged write (ignoring sloppy quorums and concurrent writes). N=3, W=2, R=2 is the common choice. W=1, R=1 is fast and available but gives you eventual consistency ([Eventually consistent](https://www.allthingsdistributed.com/2008/12/eventually_consistent.html)). For what each consistency model actually promises, use the [Jepsen consistency map](https://jepsen.io/consistency).

### Tail latency and fan-out

- If one server is slow 1% of the time, a request that waits on 100 such servers in parallel is slow 1 − 0.99¹⁰⁰ ≈ 63% of the time. Even with a one-in-10,000 tail per server, a fan-out of 2,000 makes almost one in five requests slow ([The Tail at Scale](https://www.barroso.org/publications/TheTailAtScale.pdf), Dean and Barroso, CACM 2013).
- So at scale you can't make every component fast enough. You make the **system** tolerant of slow components. Techniques from the same paper:
  - **Hedged requests:** send a second copy to another replica if the first hasn't answered within, say, the 95th-percentile latency. That caps extra load at around 5%. In their BigTable benchmark, hedging after 10 ms cut 99.9th-percentile latency for a 1,000-key read from 1,800 ms to 74 ms for only 2% more requests.
  - **Tied requests:** enqueue on two servers that cancel each other when one starts work.
  - **Micro-partitions:** many more shards than machines, so load can be moved in small pieces and recovery is spread over many machines.
  - **Canary requests:** send a risky fan-out query to one or two leaves first, so a query of death doesn't crash thousands of servers at once.
  - **Good-enough answers:** return results from the leaves that answered in time rather than wait for all of them.
- Hedging only works when the work is idempotent and the slowness is per-replica. If the slowness is shared (a hot key, a saturated database), hedging doubles the load on the thing that's already struggling.

### Retries, amplification and budgets

- Retries multiply through layers. If each of three layers makes up to 3 attempts, one user request can turn into 3³ = 27 calls to the bottom layer during an outage, exactly when it can least afford it.
- Google's guidance ([handling overload](https://sre.google/sre-book/handling-overload/)):
  - a **per-request budget**: at most 3 attempts, then fail up the stack;
  - a **per-client budget**: retry only while retries are under 10% of requests, so a fully failing backend sees at most about 1.1× normal load instead of 3×;
  - **retry at one layer only**, and send back an "overloaded, don't retry" error so callers don't pile on.
- Use **exponential backoff with jitter** so clients don't retry in waves ([AWS: timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)).
- **Deadline propagation:** pass the remaining time budget downstream so a backend doesn't do work for a caller that has already given up ([addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/)).

### Load shedding and admission control

- **Throughput vs goodput:** throughput is every request the server receives; goodput is the share it answers correctly and fast enough to be useful. An overloaded server can be 100% busy with 0% goodput because every response arrives after the client timed out ([AWS: load shedding](https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/)).
- **Shed early and cheaply.** Rejecting a request should cost much less than serving it. Base the decision on concurrency or queue time, not CPU averages.
- **Criticality.** Google tags requests as `CRITICAL_PLUS`, `CRITICAL`, `SHEDDABLE_PLUS` or `SHEDDABLE` and sheds from the bottom. Capacity is provisioned for the two critical classes ([handling overload](https://sre.google/sre-book/handling-overload/)).
- **Client-side adaptive throttling.** Each client tracks `requests` and `accepts` over the last two minutes and rejects locally with probability max(0, (requests − K × accepts) / (requests + 1)), with K = 2 as the usual value. A backend that's rejecting everything stops seeing most of that traffic, because clients drop it before it hits the network ([handling overload](https://sre.google/sre-book/handling-overload/)).
- **Queues:** a bounded queue is a buffer for bursts, not for sustained overload. For freshness-sensitive work, prefer LIFO-ish processing during a backlog so new requests succeed while the old ones (whose callers have probably gone) wait or are dropped ([AWS: insurmountable queue backlogs](https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/)).

### Metastable failures

- A **metastable failure** is one where a trigger pushes the system into a bad state that **keeps itself going after the trigger is gone** ([Brooker's summary of Bronson et al.](https://brooker.co.za/blog/2021/05/24/metastable.html)). The usual sustaining loop is retries, timeouts or cache misses: the system is slow, so clients retry, so it's slower.
- They're common. A study of real incidents found 22 metastable failures across 11 organisations and at least 4 of 15 major AWS outages in the previous decade ([Metastable Failures in the Wild, OSDI'22](https://www.usenix.org/conference/osdi22/presentation/huang-lexiang)).
- Typical triggers: a load spike, a deploy that briefly halves capacity, a cache flush (all traffic goes to the database), a network blip that causes a reconnect storm.
- The tell: you fix the trigger and nothing improves. Recovery needs you to break the loop by cutting load below the stable point: shed traffic, turn off retries, block a client class, warm caches before letting traffic back, or bring traffic back in steps.
- Example: in December 2021 an automated scaling activity in AWS's main network triggered unexpected behaviour from many clients in the internal network. The surge of connections overwhelmed the devices between the two networks, and the resulting latency and errors caused "even more connection attempts and retries", which kept the congestion going. Monitoring was also affected, which slowed diagnosis ([AWS summary](https://aws.amazon.com/message/12721/)).

### Cells, shuffle sharding and blast radius

- A **cell** is a complete, independent copy of a service that serves a slice of customers, with a thin routing layer in front. A bad deploy, a poison request or a noisy customer hurts one cell, not everyone ([AWS cell-based architecture](https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html)).
- Design points: cells have a maximum size you've load-tested; the router must be simpler and more reliable than anything behind it; deploys go cell by cell; cross-cell calls are avoided or treated as dependencies with their own limits.
- **Shuffle sharding** gives each customer a random subset of workers. With 8 workers and 2 per customer there are C(8,2) = 28 possible pairs, so a customer whose requests crash workers takes out their own pair, and most other customers share at most one worker with them ([AWS: shuffle sharding](https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/)).
- Shared control planes break the isolation. Roblox's 73-hour outage in October 2021 started with a relatively new streaming feature in Consul under unusually high load and a pathological BoltDB performance issue; a **single Consul cluster supporting multiple workloads** made it worse ([Roblox postmortem](https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021)).

### Failover and the CAP trade-off in practice

- In October 2018, 43 seconds of lost connectivity between GitHub's US East network hub and its primary US East data center led to 24 hours and 11 minutes of degraded service. Orchestrator (their Raft-based MySQL failover tool) promoted primaries on the West Coast; some writes on the East Coast hadn't replicated, and the application tier couldn't cope with cross-country latency to the new primaries. GitHub chose to restore consistency first, "to prioritize data integrity over site usability and time to recovery" ([GitHub post-incident analysis](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/)).
- The lesson isn't "never fail over automatically". It's that failover decisions need to know about topology and latency your application can support, and that a partition forces a choice between availability and consistency you should make in advance, not at 3 a.m.

### Time, leases and fencing

- Clocks on different machines disagree, and NTP-disciplined clocks can jump. Never order events across machines by wall-clock time without a bound on the error.
- Google's Spanner makes that bound explicit: its TrueTime API returns an interval, and in production the uncertainty ε was a sawtooth of about 1 to 7 ms, 4 ms most of the time. To commit, Spanner waits out the uncertainty ("commit wait") so timestamps respect real-time order ([Spanner paper, OSDI 2012](https://research.google/pubs/spanner-googles-globally-distributed-database-2/)). The design point: they bought correctness with bounded clock error and a few milliseconds of latency.
- A **lease** is a lock with a time limit, so a crashed holder doesn't block everyone forever. But the holder can't be sure it still has the lease: a GC pause, a VM freeze or a slow network can outlast it. Kleppmann's example: client 1 takes the lease, pauses, the lease expires, client 2 takes it, and then client 1 wakes up and writes anyway ([How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)).
- The fix is a **fencing token**: a number that goes up every time the lock is granted, sent with every write, and checked by the storage, which rejects anything older than the latest token it has seen. etcd's revision numbers and ZooKeeper's zxid can serve as tokens. A lock without fencing is an efficiency optimisation, not a correctness guarantee.

### Exactly-once is a property of the whole system

- Networks give you at-most-once (no retries) or at-least-once (retries, so duplicates). "Exactly-once" in practice means at-least-once delivery plus **idempotent** processing: the consumer records what it has applied (an idempotency key, a message ID, a sequence number per partition) and ignores repeats.
- **Dual writes** (update the database, then publish an event) fail halfway: the DB commits and the publish fails, or the reverse. The **transactional outbox** pattern writes the event to an outbox table in the same database transaction, and a relay publishes from the table afterwards ([transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html)). Delivery becomes at-least-once, so consumers still dedupe.
- Multi-service workflows that can't share a transaction use a **saga**: a sequence of local transactions, each with a compensating action to undo it if a later step fails ([saga pattern](https://microservices.io/patterns/data/saga.html)). Compensation is business logic (refund, release the hold), not a rollback, and it has to be idempotent too.
- Operational consequence: replaying a queue, re-running a failed batch or failing over a consumer is only safe if processing is idempotent. Ask that question in every design review.

### Partitioning, consistent hashing and hot keys

- `hash(key) mod N` moves almost every key when N changes. **Consistent hashing** places nodes and keys on a ring so adding or removing a node only moves the keys next to it; Dynamo used many **virtual nodes** per server to even out load and let bigger machines take more ([Dynamo paper](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf)).
- Even perfect hashing can't split one key. A **hot key** (a celebrity's profile, one big tenant, a global counter) lands on one partition. Mitigations: cache it close to clients (with request coalescing so a cache miss doesn't become a thousand identical backend reads), replicate reads of it, split it into sub-keys (`counter#0..15`) and sum on read, or move the big tenant to its own shard.
- Find hot keys before they find you: per-key or per-tenant top-N metrics at the storage layer, and load tests with realistic skew (Zipf-like), not uniform random keys.

### Backpressure

- Every queue between two components is either bounded or a memory leak with a delay. **Backpressure** means the slow consumer's limit propagates upstream: a full bounded queue blocks or rejects the producer, TCP's receive window slows the sender, gRPC and HTTP/2 flow control limit streams, and a reactive-streams consumer requests only what it can handle.
- Pick the response at each boundary on purpose: block (fine inside one process), reject fast with a retryable error (at service edges, combined with the load shedding above), or drop the oldest (telemetry, where fresh beats complete).
- An unbounded in-memory queue in front of a slow dependency turns a slowdown into an OOM kill and a restart that loses everything queued. Kafka between services moves the queue to disk and makes the lag visible, which is better, but consumer lag still needs an alert and a plan for catching up.

## Staff-level NALSD

Staff design rounds go past "draw boxes". Interviewers expect you to drive scope, do the arithmetic, and talk about how the system fails and evolves. On top of the [NALSD method](../3-advanced/nalsd.md):

1. **Spend real time on requirements.** In one reported DeepL staff loop, the stated rejection reason was that not enough time went on clarifying requirements and scope; the candidate disputes it, but it shows what interviewers watch for (see [the staff loop page](../../interview/staff-loop.md)).
2. **Put numbers on it.** QPS at peak, bytes per request, storage growth per year, fan-out, replication factor. Use [napkin math](https://github.com/sirupsen/napkin-math) and [latency numbers](https://colin-scott.github.io/personal_website/research/interactive_latency.html) to sanity check.
3. **Show the failure domains.** What happens when a zone, a region, the control plane, a dependency or a single hot customer fails? Which of those does the design survive, and at what cost?
4. **Name the overload story.** Where are the queues, where do you shed, what's the retry policy, and what stops a metastable loop?
5. **Plan for change.** How is it deployed (cell by cell), migrated, and how do you roll back schema changes?
6. **Say what you'd measure.** SLIs per user journey and the few signals that tell you the design assumptions have stopped holding.

The SRE workbook's [non-abstract design chapter](https://sre.google/workbook/non-abstract-design/) is the worked example to study.

## Debug commands and what to look for

Metric names differ by stack; these are the questions to answer, with typical queries.

| Question | Where to look | What's bad |
| -------- | ------------- | ---------- |
| Are retries amplifying load? | Ratio of attempts to unique requests, e.g. `sum(rate(client_requests_total[5m])) / sum(rate(client_logical_requests_total[5m]))` | Above about 1.1 during an incident means retries are adding load |
| Is the server doing useless work? | Requests completed after the client deadline, or server-side cancellation counts | Rising while throughput is flat: goodput collapse |
| Is a queue building? | Queue depth and **time in queue** (not just depth), e.g. `histogram_quantile(0.99, rate(queue_wait_seconds_bucket[5m]))` | Queue time near or above client timeout |
| Is load shedding working? | Rejections by criticality class | Critical traffic being shed while sheddable traffic still succeeds |
| Is one tenant hurting others? | Top-N tenants by request rate, error rate and cost per cell | One tenant dominating a cell, or errors spread across all cells (isolation broken) |
| Is consensus healthy? | `etcdctl endpoint status --cluster -w table`, `etcdctl endpoint health --cluster`, `consul operator raft list-peers` | Leader changes, a member far behind in raft index, slow fsync |
| Is the system metastable? | Compare load, latency and error rate before and after the trigger was removed | Trigger gone, error rate still high: you need to cut load |

In a live incident, the first useful action is often to **reduce offered load** (turn off a retrying client, shed a traffic class, pause batch jobs) and see whether the system recovers. If it does, you've confirmed a sustaining loop.

## Failure scenarios

1. **Retry storm after a brief dependency blip.** A database fails over in 20 seconds. Every service retries 3 times at 3 layers. The database comes back to 10× normal traffic and falls over again. Fix: retry budgets, jitter, retry at one layer, and circuit breakers that open fast.
2. **Cache flush becomes a database outage.** A cache cluster restart sends 100% of reads to a database sized for a 10% miss rate. Even after the cache is back, it can't warm because the database is too slow to answer fills. Fix: shed reads, warm the cache from a snapshot or with a controlled fill, request coalescing.
3. **Slow leader in a consensus group.** One etcd or Consul member has a slow disk. While it's leader, every write is slow; elections bounce leadership around. Fix: find the member with high fsync latency and move or replace it; don't keep adding members.
4. **Split brain after a partition.** A failover tool promotes a new primary while the old one still takes writes from clients on its side. Fix: fencing (old primary must lose its lease before the new one accepts writes), quorum-based leadership, and tooling that reconciles the divergent writes.
5. **One customer takes down every cell.** A customer's request pattern triggers a bug. Because routing spreads that customer across all cells, all of them crash. Fix: pin customers to cells or shuffle shards, and add per-tenant limits and poison-request detection.
6. **The router is the single point of failure.** The cell router depends on a config database that's itself global. A bad config push hits all cells at once. Fix: keep the router's data path static and cached, and roll out config cell by cell like code.

## Interview questions

1. Explain why five etcd members is common and seven is rare. `hard`

   <details>
   <summary>Answer</summary>

   Quorum for N members is a majority, so 3 tolerates one failure, 5 tolerates two, 7 tolerates three. Five lets you take one member down for maintenance and still survive an unplanned failure, which is why the SRE book recommends it for consensus. Each extra member adds a replica the leader must wait on for a majority, adds network and disk load, and the commit latency is set by the slowest member of the fastest majority. Past five, the extra tolerance rarely pays for the write latency, and correlated failures (same zone, same disk type) matter more than the count. Even numbers add load without adding tolerance.

   </details>

2. You have N=3 replicas with W=2, R=2. A client writes, then immediately reads and sees the old value. How? `hard`

   <details>
   <summary>Answer</summary>

   R + W > N should overlap, so look for what breaks the assumption: a **sloppy quorum** or hinted handoff wrote to a node outside the replica set during a failure; the read went to a different coordinator before the write was acknowledged (the client didn't wait for the ack); clocks decided "last write wins" and a node with a fast clock won; or the read used a lower consistency level than you thought (many clients default to ONE). Also check whether "immediately" means a different client, in which case you need read-your-writes or session guarantees, not just quorum overlap.

   </details>

3. A service fans out to 200 shards and its p99 is bad even though each shard's p99 is fine. What do you do? `hard`

   <details>
   <summary>Answer</summary>

   With fan-out, the request is as slow as its slowest shard, so the per-shard p99 becomes the request median quickly (with 200 shards, 1 − 0.99²⁰⁰ ≈ 87% of requests hit at least one shard's p99). Options: hedge requests after the per-shard p95 so the extra load stays around 5%, or use tied requests; reduce per-shard variance (GC pauses, background compaction, noisy neighbours); return partial results when it's acceptable; and reduce fan-out with better partitioning or a two-level tree. Measure the per-shard p99.9 because that's the number that now matters.

   </details>

4. Design the retry policy for a three-tier call chain. `hard`

   <details>
   <summary>Answer</summary>

   Retry at one layer, usually the one closest to the user or the one that knows the operation is idempotent. Everyone else passes errors up quickly. Cap attempts at 3 per request, and add a per-client retry budget so retries are at most about 10% of traffic. Use exponential backoff with full jitter. Propagate deadlines so lower layers stop work when the caller has given up. Have servers return a distinct "overloaded" error that callers treat as non-retryable. Without this, three layers of 3 attempts is a 27× amplification at the bottom during an outage.

   </details>

5. How would you explain goodput to a product team that wants to "just add a bigger queue"? `hard`

   <details>
   <summary>Answer</summary>

   A queue doesn't create capacity; it delays work. Under sustained overload, a bigger queue means every request waits longer, so more of them finish after the user has given up. The server is 100% busy, but goodput (useful, on-time answers) drops towards zero. Bounded queues sized for short bursts, plus fast rejection of what doesn't fit, keep goodput near capacity, and the users who are rejected can retry later and succeed.

   </details>

6. Walk through how client-side adaptive throttling works and when it misbehaves. `hard`

   <details>
   <summary>Answer</summary>

   Each client keeps counts of requests and accepted requests over a recent window (two minutes in Google's description) and rejects locally with probability max(0, (requests − K × accepts) / (requests + 1)). With K = 2, once the backend accepts less than half of what's sent, the client starts dropping the excess before it hits the network. It misbehaves with very few requests per client (the stats are noisy), when a backend rejects for reasons unrelated to load (bad requests count as rejections), and when the cost of rejection at the backend is high, in which case you lower K to throttle harder.

   </details>

7. What is a metastable failure, and how do you get out of one? `hard`

   <details>
   <summary>Answer</summary>

   It's a bad state that sustains itself after the trigger is gone, usually through work amplification: retries, timeouts that cause duplicate work, cache misses that overload the source, or reconnect storms. The OSDI'22 study found 22 of them across 11 organisations. You get out by pushing load below the point where the system can recover: shed or block traffic, disable retries, drain a queue, then bring load back gradually while watching goodput. You prevent them with retry budgets, bounded queues, load shedding, and capacity headroom so a trigger doesn't push you past the tipping point.

   </details>

8. Walk me through the GitHub October 2018 incident and what you'd change. `hard`

   <details>
   <summary>Answer</summary>

   A 43-second connectivity loss between the US East hub and the primary US East data center let Orchestrator promote West Coast primaries. Some East Coast writes hadn't replicated, and the application couldn't handle cross-country write latency. GitHub chose data integrity over availability, restoring from backups and reconciling, which took 24 hours and 11 minutes. Changes worth discussing: failover policy that won't promote across regions automatically when the application can't run there; a short wait before failing over on brief partitions; regular tested cross-region failover; and making the consistency-versus-availability choice ahead of time, with the runbook ready.

   </details>

9. When would you choose a cell-based architecture, and what does it cost? `hard`

   <details>
   <summary>Answer</summary>

   When the blast radius of a single bad deploy, poison request or noisy tenant is unacceptable, and the workload partitions cleanly by customer or key. Costs: more fleets to run and deploy; a routing layer that must be extremely reliable; capacity fragmentation (each cell needs its own headroom); cross-cell features (global search, admin views) become harder; and migrating a big customer between cells is a project. You also need a maximum cell size that you've load-tested, so growth means more cells, not bigger ones.

   </details>

10. A shared consensus cluster (Consul, ZooKeeper, etcd) backs many teams' service discovery and locks. What's your strategy? `hard`

    <details>
    <summary>Answer</summary>

    Treat it as a tier-0 dependency with a small blast radius. Split it by workload or failure domain so one heavy user can't starve the others (Roblox's postmortem calls out a single Consul cluster supporting multiple workloads). Put limits on clients: request rates, watch counts, value sizes. Make clients cache last-known-good data and keep serving if the cluster is unavailable, so discovery failures don't take down the data path. Test new features (such as a new streaming mode) under production-like load before enabling them everywhere, and roll them out per cluster.

    </details>

11. Design a rate limiter for a multi-tenant API at 1 million requests per second across 3 regions. `hard`

    <details>
    <summary>Answer</summary>

    Clarify first: per-tenant limits, burst allowance, how exact it needs to be, and what happens when the limiter itself fails. A global exact limiter at 1M RPS needs a coordination call per request, which adds latency and a dependency. Most designs use local token buckets on each gateway, with each node getting a share of the tenant's limit and periodically syncing usage with a central store (every second or so), accepting some overshoot. Fail open for most tenants if the store is unavailable, with a hard local cap as a backstop. Shard the store by tenant. Numbers: with, say, 300 gateway nodes and a 1-second sync, that's 300 sync calls per second per active tenant shard, not 1M. Talk about hot tenants, how to expose limits in response headers, and how you'd measure overshoot.

    </details>

12. How do you decide whether a hedged request policy is safe to turn on? `hard`

    <details>
    <summary>Answer</summary>

    The request must be idempotent or read-only, the slowness must be per-replica rather than shared, and the extra load must be bounded. Start by hedging only after the p95 latency for that request class, which caps extra load at around 5%, and tag hedges as lower priority or cancel the loser. Check that the backend has headroom for the extra 5% during an incident, not just at normal load. Turn it off automatically when the backend is overloaded, because hedging into a saturated backend makes things worse.

    </details>

13. A team uses a Redis lock with a 10-second TTL so only one worker processes each job. They still see double processing. Why, and what do you recommend? `hard`

    <details>
    <summary>Answer</summary>

    A TTL lock only guarantees mutual exclusion if the holder always finishes, or notices it has lost the lock, within the TTL, and nothing guarantees that: a GC pause, CPU throttling, a slow dependency call or a network delay can stretch past 10 seconds, the lock expires, a second worker takes it, and the first wakes up and finishes its write. Failover of the Redis node itself can also lose a lock that wasn't replicated. Recommendations: make the job processing idempotent (a unique job ID recorded with the result, so a second run is a no-op), which fixes the problem regardless of locking; if a lock is really needed for correctness, use a fencing token from a consensus-backed store (an etcd revision, a ZooKeeper zxid) and have the storage reject writes with an older token. Then measure: log lock-expiry-while-held events, which tell you how often the assumption fails.

    </details>

14. One tenant's traffic makes one shard of your key-value store hot while the rest sit idle. What are your options, short and long term? `hard`

    <details>
    <summary>Answer</summary>

    Short term: protect everyone else first, with per-tenant rate limits or concurrency caps at the front door so one tenant can't saturate the shard; add a cache with request coalescing in front of the hottest keys if it's read-heavy. Then find out whether it's one hot key or one hot tenant spread over many keys, because the fixes differ. One hot key: replicate it for reads, or split writes across sub-keys (a counter split 16 ways and summed on read). A hot tenant: move it to a dedicated shard or cell, which is easiest if routing is by tenant ID through a lookup table rather than pure hashing. Long term: top-N per-key and per-tenant load metrics on every shard, automatic split of hot ranges if the store supports it, and load tests with skewed key distributions. I'd also check the hashing: plain `mod N` or too few virtual nodes can create hot shards with no hot tenant at all.

    </details>

15. An order service writes to its database and then publishes an "order created" event. Downstream, some orders never get shipped. What's wrong and how do you fix it? `hard`

    <details>
    <summary>Answer</summary>

    It's a dual write: if the process crashes or the broker call fails after the database commit, the order exists but no event is published, and nothing retries it. The reverse order has the opposite bug (event for an order that was rolled back). Fix with a transactional outbox: insert the event into an outbox table in the same transaction as the order, and have a relay (a poller or CDC like Debezium) publish from the outbox and mark rows sent. That gives at-least-once publishing, so the shipping consumer must be idempotent on order ID. Operationally: alert on outbox age (oldest unsent row), reconcile daily (orders with no shipment after N hours), and repair the existing missing orders with a one-off backfill through the same idempotent path.

    </details>

## Links

- Google SRE book: [handling overload](https://sre.google/sre-book/handling-overload/), [addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/), [managing critical state](https://sre.google/sre-book/managing-critical-state/), [load balancing in the datacenter](https://sre.google/sre-book/load-balancing-datacenter/)
- SRE workbook: [managing load](https://sre.google/workbook/managing-load/), [non-abstract large system design](https://sre.google/workbook/non-abstract-design/)
- [The Tail at Scale](https://www.barroso.org/publications/TheTailAtScale.pdf) (Dean and Barroso)
- [Raft](https://raft.github.io/), [Paxos made simple](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf), [Jepsen consistency models](https://jepsen.io/consistency)
- AWS Builders' Library: [timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/), [load shedding](https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/), [queue backlogs](https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/), [shuffle sharding](https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/), [cell-based architecture](https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html)
- Metastable failures: [OSDI'22 paper](https://www.usenix.org/conference/osdi22/presentation/huang-lexiang), [Marc Brooker's summary](https://brooker.co.za/blog/2021/05/24/metastable.html)
- Postmortems: [GitHub, October 2018](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/), [Roblox, October 2021](https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021), [AWS, December 2021](https://aws.amazon.com/message/12721/), [Facebook, October 2021](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/)
