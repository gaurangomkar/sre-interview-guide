# Stage 3: Distributed systems and large-scale design (NALSD)

How systems fail when there's more than one machine, and how to design them with numbers instead of boxes and arrows.

**Time:** about 6 weeks part-time.

## Goals

- Reason about retries, timeouts, backpressure, idempotency, replication, consistency, load balancing and cascading failure.
- Size a design with real numbers: QPS, storage, bandwidth, machine counts.
- Adapt a design when the load goes up 10-100x or a region goes away.

## Topics

| Topic | What's in it |
|---|---|
| [Distributed systems](distributed-systems.md) | timeouts, retries, idempotency, queues, consistency, overload |
| [NALSD](nalsd.md) | Google's non-abstract design method, back-of-envelope numbers |
| [Postmortems to study](postmortems-to-study.md) | public incident write-ups as case studies |

## Stage labs

1. Add retries with exponential backoff and jitter to your app's calls to its database or a dependency. Then remove the jitter and the backoff, make the dependency slow, and watch a retry storm. Put them back.
2. Add an idempotency key to a "create" endpoint so a retried request doesn't create two records.
3. Work three NALSD problems on paper: log join across datacenters, distributing a file to many nodes cheaply, webhook delivery. Use the [walkthroughs](../../interview/nalsd-walkthroughs.md) to check yourself afterwards, not before.
4. Read and write a short review of two public postmortems.

## Self-check (pass before Stage 4)

One timed NALSD walkthrough (45-60 minutes) out loud, with machine counts, bottlenecks, and a story for what happens when a region fails.
