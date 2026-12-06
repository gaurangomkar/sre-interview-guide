# Distributed systems for SREs

Part of the [distributed systems track](../../tracks/distributed-systems.md). **Prerequisites:** [networking](../1-beginner/networking.md), [programming](../1-beginner/programming.md) and [data stores](../2-intermediate/data-stores.md). **Time:** 10-12 hours with the exercises and labs.

> **Staff depth:** for what happens underneath and staff-level interview questions, see [distributed systems at scale](../4-staff/distributed-systems-at-scale.md).

## What to understand

### Timeouts and retries

- Every remote call needs a timeout. Without one, a slow dependency ties up your threads or connections until you fall over too.
- Retries turn a short blip into success, and a real outage into a much bigger one. Rules:
  - exponential backoff with **jitter** so clients don't retry in sync,
  - a retry budget or cap (e.g. at most 10% extra load from retries),
  - retry at one layer only; retries at every layer multiply,
  - only retry idempotent operations, or make them idempotent.
- Deadlines should propagate: if the user's request has 2 seconds left, don't start a 5-second call.

### Idempotency

- An operation is idempotent if doing it twice has the same effect as doing it once.
- For non-idempotent operations (charge a card, send a message), use an **idempotency key**: the client sends a unique key; the server stores the result against it and returns the stored result on a retry. Enforce uniqueness in the database, not just in application code.
- Payments interviews (Stripe, PayPal, Razorpay, Mastercard) come back to this again and again.

### Delivery semantics

- At-most-once (may lose), at-least-once (may duplicate), and "exactly-once", which in practice means at-least-once delivery plus idempotent processing.

### Queues and backpressure

- Queues absorb bursts and decouple producers from consumers.
- A queue that only grows is an outage in slow motion. Monitor age of the oldest message, not just depth.
- Backpressure: when consumers can't keep up, slow or reject producers instead of buffering forever.
- Kafka consumer lag questions come up at Swiggy and Zomato. Parallelism is capped by partition count.

### Load balancing and overload

- L4 vs L7. Round robin vs least-connections vs least-outstanding-requests.
- **Load shedding:** reject some work early (with 429/503) so the rest succeeds. Better than everyone timing out.
- **Circuit breakers:** stop calling a dependency that's failing, try again later.
- **Cascading failure:** one overloaded component slows, callers retry, load rises, the next component falls over. The SRE book chapter on it is worth reading twice.

### Caching

- Cache hit ratio, TTLs, invalidation.
- **Thundering herd:** a hot key expires and thousands of requests hit the database at once. Fixes: request coalescing, staggered TTLs, serve stale while revalidating.
- If your system only survives because the cache is warm, a cold cache is an outage. Plan capacity for it.

### Replication and consistency

- Leader/follower, multi-leader, leaderless. Synchronous vs asynchronous replication: async is faster but can lose recent writes on failover.
- Strong vs eventual consistency. Read-your-writes. CAP and PACELC at a conversational level.
- Leader election and consensus (Raft, Paxos) conceptually: why you need a majority, why you run 3 or 5 nodes, not 2 or 4.

### Numbers to reason with

A few pieces of arithmetic turn vague answers into convincing ones.

**Retry amplification.** If each of three layers (edge, API, service) tries a failing call 3 times, the bottom layer sees up to 3 × 3 × 3 = 27 attempts for one user request. A dependency that's struggling at 1,000 requests a second can be hit with 27,000. That's why you retry at one layer, cap retries with a budget, and add jitter.

**Little's law.** For any stable system, the average number of items inside it equals the arrival rate times the average time each spends inside: L = λ × W. A service handling 200 requests a second with a 250 ms average latency has 200 × 0.25 = 50 requests in flight. If latency rises to 2 seconds at the same traffic, that's 400 in flight; with a pool of 100 worker threads, requests start queueing and latency climbs further. Slow is how overload starts.

**Queue growth.** If 200 messages a second arrive and consumers process 150, the backlog grows by 50 a second: 180,000 an hour. Once consumers recover to, say, 250 a second, the backlog drains at only 50 a second, so an hour of falling behind takes another hour to catch up. Size consumers for peak plus catch-up, not average.

**Quorums.** A majority of n nodes is floor(n/2) + 1. Three nodes need two and survive one failure; four nodes need three and still survive only one; five need three and survive two. Even numbers add cost without adding fault tolerance, and a 2-2 split leaves no majority on either side.

**Timeout budgets.** If the user-facing deadline is 1 second and a request makes two sequential calls, each call's timeout (including retries) has to fit inside what's left. Two calls with a 2-second timeout and one retry each can take up to 8 seconds, long after the user gave up.

### Failure domains

Process, host, rack, zone, region, provider. Know what fails together. Spread replicas across failure domains and keep headroom to lose one (N+1 or N+2).

## Labs

1. Write a client with timeout, retries, exponential backoff and full jitter. Plot request load on the dependency during a 30-second outage with and without jitter.
2. Add an idempotency key to your create endpoint, enforced with a unique constraint. Send the same request 10 times concurrently and confirm one record.
3. Put a queue (Redis list, RabbitMQ or Kafka) between your API and a worker. Stop the worker; watch oldest-message age. Add an alert on it.
4. Add a simple circuit breaker around a dependency call.
5. Kill the cache in front of your database and see what happens under load.

## Exercises

1. A request passes through a load balancer, an API gateway and a service, each configured to retry failed upstream calls twice (three attempts in total). The database behind the service starts failing every query. How many database queries can one user request cause, and what do you change?

   <details>
   <summary>Solution</summary>

   3 × 3 × 3 = 27. Change it so only one layer retries (usually the one closest to the failing call, or the client with a deadline), give retries a budget (for example at most 10% extra traffic), use exponential backoff with jitter, and add a circuit breaker so the service stops calling the database while it's failing.

   </details>

2. A service runs 20 instances with 50 worker threads each. Traffic is 3,000 requests a second. What average latency can it sustain before requests start queueing for a thread?

   <details>
   <summary>Solution</summary>

   Capacity is 20 × 50 = 1,000 concurrent requests. By Little's law, in-flight requests = 3,000 × W, so W must stay below 1,000 / 3,000 ≈ 333 ms. If a dependency pushes average latency above that, the service saturates even though CPU may look idle. Alert on thread pool saturation, not only CPU.

   </details>

3. A consumer group falls behind for 30 minutes at 400 messages a second arriving and 300 processed. When the incident ends, you scale consumers to process 600 a second. How long until the backlog is gone?

   <details>
   <summary>Solution</summary>

   Backlog: 100 a second × 1,800 seconds = 180,000 messages. Draining at 600 − 400 = 200 a second takes 900 seconds, 15 minutes. Without the scale-up (processing back at, say, 450), it would drain at 50 a second and take an hour.

   </details>

4. Your team wants to run etcd across two data centres with two nodes in each, "so either site can fail". What happens when the link between the sites fails?

   <details>
   <summary>Solution</summary>

   Four nodes need a quorum of three. When the link fails, each site has two, so neither side has a majority and the cluster stops accepting writes: both sites are down for writes, the opposite of the goal. Use an odd number of nodes across three failure domains (for example 2 + 2 + 1 with a tie-breaker in a third location), or accept that one designated site keeps quorum.

   </details>

5. A user-facing endpoint has a 1.5-second deadline. It calls service A, then service B. A's p99 is 200 ms; B's is 400 ms. Set timeouts and a retry policy.

   <details>
   <summary>Example answer</summary>

   Propagate the deadline: pass the remaining time with each call and have each callee stop work when it runs out. A timeout somewhat above A's p99, say 300 ms, with at most one retry only if enough time remains, and B with 600 ms and the same rule. Worst case without retries is 900 ms, which leaves room for one retry of either call. Never set a timeout longer than the time left in the caller's deadline. Hedged requests (sending a second copy after the p95) are another option for read-only calls.

   </details>

6. Design the idempotency storage for a payment API that runs in two regions.

   <details>
   <summary>Example answer</summary>

   Store each idempotency key with the request fingerprint, status (in progress, done) and the stored response, with a unique constraint on the key, and keep it at least as long as clients may retry (24 hours or more). Within a region, insert the key before doing the charge, so a concurrent duplicate fails the insert and waits or returns 409. Across regions, either route all requests for a customer to one home region, or use a globally consistent store for the keys; an asynchronously replicated table can let the same key be processed in both regions during a failover. The [idempotency solution](../../coding/solutions/idempotency.py) shows the single-region logic with tests.

   </details>

## Self-check questions

1. What happens when a dependency gets slow (not down)? Walk through every layer. `medium`

   <details>
   <summary>Answer</summary>

   Calls to it take longer, so each caller holds threads, connections and memory for longer. Their pools fill up, their queues grow, their own latency rises, and they start timing out, so their callers start retrying, which adds more load to the slow dependency. Without timeouts, bounded pools and backpressure, the slowness spreads upstream until the front end fails. That's why "slow" is often worse than "down": a down dependency fails fast. Defences: timeouts shorter than the caller's, bulkheads (separate pools per dependency), circuit breakers, load shedding, and retry budgets.

   </details>

2. Why add jitter to retries? `easy`

   <details>
   <summary>Answer</summary>

   If many clients fail at the same moment and retry on the same schedule, the retries arrive in synchronized waves that can knock the recovering service over again. Random jitter spreads them out. See the AWS Architecture Blog post on [exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/).

   </details>

3. Design a payment endpoint so a client retry can't double-charge. `medium`

   <details>
   <summary>Answer</summary>

   The client generates an idempotency key per payment attempt and sends it with every retry. The server stores the key with the request hash and the result, using a unique constraint so concurrent duplicates can't both proceed. On a repeat key with the same request it returns the stored result; with a different request it returns an error. Keep keys for a defined period (Stripe [documents](https://docs.stripe.com/api/idempotent_requests) 24 hours for theirs). The payment and the key record must commit atomically, or you need a state machine (pending, then succeeded or failed) that a retry can safely resume.

   </details>

4. Why run 3 etcd nodes and not 2? Why not 4? `easy`

   <details>
   <summary>Answer</summary>

   etcd needs a majority (quorum) to commit writes. With 3 nodes the quorum is 2, so it survives one failure. With 2 the quorum is still 2, so losing either node stops writes: worse than one node, since you have two things that can fail. With 4 the quorum is 3, so it still only survives one failure, but every write has to reach more nodes. Use odd numbers: 3 tolerates 1 failure, 5 tolerates 2.

   </details>

5. What's a thundering herd and how do you prevent it? `medium`

   <details>
   <summary>Answer</summary>

   Lots of clients do the same thing at the same moment: retries after an outage, every cache entry expiring at once, all cron jobs at the top of the hour, everyone reconnecting after a failover. Prevent it with jittered backoff, staggered TTLs, request coalescing (one request refills a cache key while the others wait), rate limits and load shedding at the server, and gradual ramp-up after recovery.

   </details>

## Checkpoint: you can now

- Design timeouts, retries, deadlines and idempotency for a call chain, and quantify retry amplification.
- Use Little's law and queue arithmetic to reason about saturation and backlogs.
- Explain delivery semantics, backpressure, load shedding and circuit breakers.
- Explain replication, consistency and why quorums use odd numbers.

**Next:** [lab 11](../../labs/11-retry-storm/) and [lab 13](../../labs/13-kafka-consumer-lag/), then [distributed systems at scale](../4-staff/distributed-systems-at-scale.md).

## Links

- [SRE book: addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/) and [handling overload](https://sre.google/sre-book/handling-overload/).
- [Amazon Builders' Library: timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) and [making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).
- [AWS Architecture Blog: exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/).
- *Designing Data-Intensive Applications* by Martin Kleppmann ([site](https://dataintensive.net/)). The best single book for this part of the path.
- *Release It!* by Michael Nygard ([publisher](https://pragprog.com/titles/mnee2/release-it-second-edition/)): stability patterns.
- [The Raft paper and visualisation](https://raft.github.io/).
