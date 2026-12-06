# Distributed systems for SREs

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

### Failure domains

Process, host, rack, zone, region, provider. Know what fails together. Spread replicas across failure domains and keep headroom to lose one (N+1 or N+2).

## Labs

1. Write a client with timeout, retries, exponential backoff and full jitter. Plot request load on the dependency during a 30-second outage with and without jitter.
2. Add an idempotency key to your create endpoint, enforced with a unique constraint. Send the same request 10 times concurrently and confirm one record.
3. Put a queue (Redis list, RabbitMQ or Kafka) between your API and a worker. Stop the worker; watch oldest-message age. Add an alert on it.
4. Add a simple circuit breaker around a dependency call.
5. Kill the cache in front of your database and see what happens under load.

## Self-check questions

1. What happens when a dependency gets slow (not down)? Walk through every layer.

   <details>
   <summary>Answer</summary>

   Calls to it take longer, so each caller holds threads, connections and memory for longer. Their pools fill up, their queues grow, their own latency rises, and they start timing out, so their callers start retrying, which adds more load to the slow dependency. Without timeouts, bounded pools and backpressure, the slowness spreads upstream until the front end fails. That's why "slow" is often worse than "down": a down dependency fails fast. Defences: timeouts shorter than the caller's, bulkheads (separate pools per dependency), circuit breakers, load shedding, and retry budgets.

   </details>

2. Why add jitter to retries?

   <details>
   <summary>Answer</summary>

   If many clients fail at the same moment and retry on the same schedule, the retries arrive in synchronized waves that can knock the recovering service over again. Random jitter spreads them out. See the AWS Architecture Blog post on [exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/).

   </details>

3. Design a payment endpoint so a client retry can't double-charge.

   <details>
   <summary>Answer</summary>

   The client generates an idempotency key per payment attempt and sends it with every retry. The server stores the key with the request hash and the result, using a unique constraint so concurrent duplicates can't both proceed. On a repeat key with the same request it returns the stored result; with a different request it returns an error. Keep keys for a defined period (Stripe [documents](https://docs.stripe.com/api/idempotent_requests) 24 hours for theirs). The payment and the key record must commit atomically, or you need a state machine (pending, then succeeded or failed) that a retry can safely resume.

   </details>

4. Why run 3 etcd nodes and not 2? Why not 4?

   <details>
   <summary>Answer</summary>

   etcd needs a majority (quorum) to commit writes. With 3 nodes the quorum is 2, so it survives one failure. With 2 the quorum is still 2, so losing either node stops writes: worse than one node, since you have two things that can fail. With 4 the quorum is 3, so it still only survives one failure, but every write has to reach more nodes. Use odd numbers: 3 tolerates 1 failure, 5 tolerates 2.

   </details>

5. What's a thundering herd and how do you prevent it?

   <details>
   <summary>Answer</summary>

   Lots of clients do the same thing at the same moment: retries after an outage, every cache entry expiring at once, all cron jobs at the top of the hour, everyone reconnecting after a failover. Prevent it with jittered backoff, staggered TTLs, request coalescing (one request refills a cache key while the others wait), rate limits and load shedding at the server, and gradual ramp-up after recovery.

   </details>

## Links

- [SRE book: addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/) and [handling overload](https://sre.google/sre-book/handling-overload/).
- [Amazon Builders' Library: timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) and [making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).
- [AWS Architecture Blog: exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/).
- *Designing Data-Intensive Applications* by Martin Kleppmann ([site](https://dataintensive.net/)). The best single book for this part of the path.
- *Release It!* by Michael Nygard ([publisher](https://pragprog.com/titles/mnee2/release-it-second-edition/)): stability patterns.
- [The Raft paper and visualisation](https://raft.github.io/).
