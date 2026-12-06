# NALSD: non-abstract large system design

Google's SRE design round is **non-abstract large system design**. You design a system and then size it with real numbers (QPS, disk, bandwidth, machine counts, failure domains) instead of stopping at boxes and arrows. The canonical source is [SRE Workbook chapter 12](https://sre.google/workbook/non-abstract-design/).

Other companies ask the same kind of thing without the name. Meta PE has asked "distribute a file to a very large number of nodes, with minimal cost", verbally, no diagrams, and a candidate who prepped product-style design felt they bombed it ([r/leetcode](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/)). LinkedIn has asked how to move a file to 10,000 servers ([Jointaro, 2025](https://www.jointaro.com/interviews/companies/linkedin/experiences/senior-sre-india-march-11-2025-no-offer-positive-9680fd85/)). This is not "design Twitter".

> **Staff depth:** for what happens underneath and staff-level interview questions, see [staff-level NALSD](../4-staff/distributed-systems-at-scale.md#staff-level-nalsd) and [capacity planning math](../4-staff/capacity-planning-math.md).

## The method

The Workbook frames it as iterating through: **is it possible → can we do better → is it feasible (on real hardware, within budget) → is it resilient**. In an interview that becomes:

1. **Clarify requirements.** Inputs, outputs, scale, latency targets, consistency, durability, budget. Write the numbers down.
2. **Simplest design that works on one machine** (if it could). This shows you understand the problem.
3. **Scale it.** Where does one machine stop being enough? Shard, replicate, add queues.
4. **Size it.** Turn requirements into QPS, bytes, bandwidth, machines. Show the arithmetic.
5. **Failure.** A machine dies, a zone dies, a region dies. What breaks, and what do you change?
6. **Operate it.** SLIs and alerts, rollout, what you'd watch.

## Back-of-envelope arithmetic

- 1 day ≈ 86,400 s, round to 10^5 for quick sums.
- 1 million requests/day ≈ 12 requests/s on average. Peak is often 2-3× average or more; ask, or state your assumption.
- 1 TB/day ≈ 12 MB/s ≈ 100 Mbit/s sustained.
- Bandwidth in bits, storage in bytes. Multiply by 8 and say it out loud so the interviewer can see you didn't drop it.
- Replication factor and headroom multiply everything: raw × replicas × (1 + headroom).

The one-pager formula I use:

```text
capacity needed = peak QPS × cost per request × replicas × (1 + headroom)
storage needed  = daily volume × retention days × replicas × (1 + overhead)
machines        = capacity needed / capacity per machine, then + N for failure domains
```

For relative latencies (memory vs SSD vs network vs disk seek vs cross-continent round trip), learn the shape of the classic "latency numbers every programmer should know" list ([one copy](https://gist.github.com/jboner/2841832)). The absolute numbers are dated; the orders of magnitude still hold.

## Labs

1. Read Workbook chapter 12 end to end. Redo its example yourself without looking.
2. Work the three problems in the [walkthroughs](../../interview/nalsd-walkthroughs.md) on paper, timed, before reading the worked answers.
3. Record yourself doing one out loud. Count how often you state an assumption vs silently pick a number.

## Self-check questions

1. Size storage and bandwidth for 3 TB/day of logs, 30-day retention, three replicas. `hard`

   <details>
   <summary>Answer</summary>

   Raw: 3 TB/day x 30 days = 90 TB, x 3 replicas = 270 TB. Add about 30% headroom for growth and uneven disks: roughly 350 TB raw capacity. Ingest bandwidth: 3 TB / 86,400 s is about 35 MB/s average, about 280 Mbit/s. Plan for peaks of 3-5x (say 175 MB/s) and remember that replication triples the internal write traffic. Compression (often 5-10x for logs) changes the storage number a lot, so ask about it. Worked in more detail in the [log join walkthrough](../../interview/nalsd-walkthroughs.md).

   </details>

2. Design file distribution to 10,000 nodes. What's the bottleneck with one source? What changes with a tree or peer-to-peer? `hard`

   <details>
   <summary>Answer</summary>

   With one source, the source's uplink is the bottleneck: 10,000 copies of a 1 GB file is 10 TB, which takes about 8,000 seconds (over 2 hours) through a 10 Gbit/s link, even if every node has bandwidth to spare. A tree (source to rack seeds to nodes) multiplies capacity at each level, so the time is roughly the time for one copy multiplied by the tree depth. Peer-to-peer (BitTorrent-style chunks) uses every node's uplink, so it gets faster as more nodes have pieces. Cost: more complexity, plus you need chunk checksums. See the [worked example](../../interview/nalsd-walkthroughs.md#2-distribute-a-file-to-10000-nodes-cheaply).

   </details>

3. Design webhook delivery with retries and dedupe. What does the receiver need to do? `hard`

   <details>
   <summary>Answer</summary>

   Write events to a durable queue, deliver from workers with timeouts, retry with exponential backoff and jitter up to a deadline (say 24-72 hours), then park failures in a dead-letter queue that customers can see and replay. Isolate customers so one slow endpoint can't block the rest (per-endpoint queues or concurrency limits). Delivery is at-least-once, so every event gets a unique ID. The receiver must dedupe on that ID, verify the signature (HMAC over the body with a timestamp, to stop replays), return 2xx quickly, and do the work asynchronously. See the [webhook walkthrough](../../interview/nalsd-walkthroughs.md#3-webhook-delivery).

   </details>

4. Your design has to survive one region going down. What does that cost? `hard`

   <details>
   <summary>Answer</summary>

   Roughly double the capacity, if each region must carry everything alone (N+1 at region level; with three regions each needs 50% headroom instead of 100%). Plus cross-region data replication and its bandwidth bill, a consistency trade-off (synchronous replication adds latency to every write; asynchronous can lose recent writes on failover), more complex deploys and testing, and regular failover drills, since an untested failover is a hope rather than a plan. Ask what RPO and RTO the business needs before choosing.

   </details>

## Links

- [SRE Workbook: non-abstract large system design](https://sre.google/workbook/non-abstract-design/).
- [Prepfully: Google SRE guide](https://prepfully.com/interview-guides/google-site-reliability-engineer) describes the two-phase approach and a multi-datacenter log-join prompt.
- [system-design-primer](https://github.com/donnemartin/system-design-primer): useful for building blocks, but it's product-style design. Add the numbers and failure domains yourself.
