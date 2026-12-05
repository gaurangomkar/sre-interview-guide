# NALSD and infrastructure design walkthroughs

Five worked problems with the arithmetic shown. Try each one on paper, timed, **before** reading the answer.

The numbers below are my assumptions for practice, not facts about any company. In an interview, state your assumptions out loud and let the interviewer correct them. Machine throughput figures in particular ("one machine handles N writes/s") vary hugely; say you'd measure them.

Method and theory: [Stage 3 NALSD](../stages/stage-3-distributed-systems/nalsd.md) and [SRE Workbook chapter 12](https://sre.google/workbook/non-abstract-design/).

## Timing guide (45 minutes)

| Minutes | What |
|---|---|
| 0-5 | Requirements and numbers |
| 5-12 | Simple design |
| 12-25 | Scale and size |
| 25-35 | Failure domains |
| 35-40 | Operations: SLIs, alerts, rollout |
| 40-45 | Interviewer's twist |

---

## 1. Join logs written in several datacenters

**Prompt.** Ad impressions and clicks are logged in three datacenters. Join each click to the impression it came from, within an hour, and write joined records for billing and analytics.

**Assumptions.**

- 100,000 impressions/s on average across all DCs, 2 KB each.
- Clicks are 1% of impressions: 1,000/s, 1 KB each.
- A click arrives within 1 hour of its impression; keep a 2-hour window for safety.
- Only about 200 bytes of each impression is needed for the join (IDs, timestamp, ad, price).

**Volume.**

- Impressions: 100,000 × 2 KB = 200 MB/s ≈ 1.6 Gbit/s. Per day: 200 MB/s × 86,400 ≈ 17 TB.
- Clicks: 1,000 × 1 KB = 1 MB/s.

**Simple design.** Store impressions in a key-value store keyed by query ID with a 2-hour TTL. For each click, look up the impression, emit the joined record.

**Sizing the join store.**

- Store full impressions: 100,000/s × 7,200 s × 2 KB = 1.44 TB. With 3 replicas: 4.3 TB.
- Store only the 200-byte join fields: 100,000 × 7,200 × 200 B = 144 GB, 432 GB with 3 replicas. Ten times smaller. Say this out loud; it's the kind of thing the round rewards.
- Write rate: 100,000/s × 3 replicas = 300,000 writes/s. Lookups are only 1,000/s. **Writes are the bottleneck, not storage.**
- If one storage node does 20,000 writes/s (an assumption to measure): 300,000 / 20,000 = 15 nodes, plus headroom and spares → about 20, split across the DCs.

**The cross-DC question.** Shipping every impression to every DC costs 200 MB/s × 2 = 400 MB/s (3.2 Gbit/s) of cross-DC traffic. Better: encode the serving DC in the query ID. A click is routed to the DC that holds its impression; only clicks cross DCs, about 1 MB/s.

**Failure.** If a DC dies, impressions held only there are lost for the window, so clicks can't be joined (and can't be billed). Options:

- replicate only the 200-byte join fields to one other DC: 100,000 × 200 B = 20 MB/s (160 Mbit/s). Cheap.
- or hold unjoined clicks and re-join from the impression logs once they're recovered.

**Operate.** SLIs: join rate (joined / clicks), join latency, unjoined-click backlog. Alert on join rate dropping, which is also the billing-risk signal.

**Twist to expect:** "traffic goes up 10×". Writes go to 3M/s → ~150 nodes at the same assumption. Storing the compact form is now essential; consider batching writes.

---

## 2. Distribute a file to 10,000 nodes, cheaply

**Prompt.** Push a 1 GB binary to 10,000 servers as fast and cheaply as possible. (Meta PE and LinkedIn have asked versions of this; see [rounds/design.md](rounds/design.md).)

**Assumptions.** 10 Gbit/s NICs everywhere. 40 servers per rack, so 250 racks. Two datacenters. 1 GB = 8 Gbit.

**Naive: one source sends to everyone.**

- Total data: 10,000 × 1 GB = 10 TB = 80,000 Gbit.
- At 10 Gbit/s: 8,000 s ≈ 2.2 hours, best case, and the source NIC is saturated the whole time.

**Tree / doubling.** Every node that has the file sends it on.

- If every holder sends to one new node per round, the number of holders doubles: log2(10,000) ≈ 14 rounds.
- Each round moves 8 Gbit at 10 Gbit/s ≈ 0.8 s. So about 11 s of transfer, plus coordination overhead.

**Chunked peer-to-peer (BitTorrent-style).** Split into 4 MB chunks (256 chunks). Nodes forward chunks as soon as they have them, so transfers pipeline instead of waiting for the whole file. Total time approaches one file transfer time (~0.8 s) plus tree depth × chunk time. In practice coordination dominates.

**Make it cheap.**

- Cross-DC: send the file to each DC once (2 GB of cross-DC traffic instead of 10 TB).
- Cross-rack: seed one node per rack (250 GB across the core network), then distribute inside the rack where bandwidth is cheap.

**Failure and safety.**

- Checksum every chunk; a node that gets a bad chunk fetches it from another peer.
- A node dying mid-transfer is fine: its peers fetch from someone else.
- Don't push a bad binary to 10,000 machines at full speed. Stage it: 1 node → 1 rack → 1% → 10% → all, with health checks between stages. Fast distribution and fast activation are separate decisions.

**Operate.** Track % of nodes with the right version and hash, stragglers, and time to 99%.

---

## 3. Webhook delivery

**Prompt.** Deliver events to customer HTTP endpoints with retries, backoff, at-least-once delivery, dedupe and signatures. (Stripe SWE loops have asked this; [r/InterviewCoderHQ](https://www.reddit.com/r/InterviewCoderHQ/comments/1r0hr05/stripe_swe_interview_experience_fulltime_onsite/).)

**Assumptions.** 50 million events/day, peak 3× average, 2 KB each. Retry for up to 3 days. Median endpoint latency 300 ms; timeout 10 s; at any moment about 5% of deliveries go to endpoints that time out.

**Rates.**

- Average: 50,000,000 / 86,400 ≈ 580/s. Peak ≈ 1,750/s.
- Storage: 50M × 2 KB = 100 GB/day. 3-day retry window: 300 GB; with 3 replicas, 900 GB.

**Concurrency (Little's law: in-flight = rate × time).**

- Healthy deliveries: 1,750/s × 95% × 0.3 s ≈ 500 in flight.
- Timing-out deliveries: 1,750/s × 5% × 10 s ≈ 875 in flight.
- About 1,400 concurrent requests at peak. The slow 5% need more connections than the healthy 95%. That's the insight.
- At 200 connections per worker: 7 workers, plus N+2 → 9-10.

**Design.**

- Durable queue of events. Workers pull and deliver.
- **Per-endpoint isolation:** a concurrency cap and separate retry queue per endpoint, so one dead customer can't use all the workers (head-of-line blocking).
- Retries with exponential backoff and jitter, up to 3 days, then dead-letter and notify the customer.
- **At-least-once:** every event has a stable ID; tell receivers to dedupe on it.
- **Signatures:** HMAC over timestamp + body with a per-customer secret; receivers reject old timestamps to stop replays. Support two active secrets during rotation.
- Circuit-break endpoints that keep failing; probe them occasionally.

**Failure.** Worker dies mid-delivery → message not acked → redelivered (that's why receivers dedupe). Queue region down → events buffer at the producer or fail over to another region's queue.

**Operate.** SLIs: delivery latency (event created → first successful delivery) for healthy endpoints, and backlog age. Report per-customer failure rates to customers themselves.

---

## 4. Rate limiter, one host then distributed

**Prompt.** Limit each API key to N requests per minute across a fleet. (Uber, Stripe, Atlassian and Booking.com reports mention rate limiters.)

**Assumptions.** 100,000 requests/s across 50 API hosts. 1 million API keys.

**Single host.** Token bucket per key in memory: tokens and last refill time, refill lazily on each request. A few dozen bytes per key, so 1M keys is tens of MB.

**Why that breaks with 50 hosts.** Each host enforces its own limit, so a key spread over 50 hosts gets up to 50× its limit.

**Distributed.**

- Central store (e.g. Redis) holding bucket state per key, updated atomically (a Lua script that refills, checks and decrements in one step).
- Load: 100,000 ops/s. Shard by key across several primaries with replicas so one node's limit (measure it) isn't the bottleneck.
- Added latency: one in-datacenter round trip per request, typically sub-millisecond to a millisecond. If that's too much, batch: each host takes tokens in chunks and spends them locally.

**Failure.**

- Store unavailable: fail open (allow, protect availability) or fail closed (deny, protect the backend)? Usually fail open with a local fallback limit of N / number of hosts.
- Hot key: one customer sends 30% of traffic. Local pre-aggregation on each host before touching the central store.

**Operate.** Track 429 rate per key and overall, limiter latency, store health. Alert if 429s jump for many keys at once (probably a limiter bug, not abuse).

---

## 5. Multi-region payments API with idempotency

**Prompt.** A payments API must survive the loss of a region without double-charging anyone. (PayPal, Mastercard and Razorpay reports all centre on this; see their [company pages](../companies/README.md).)

**Assumptions.** 2,000 payment requests/s at peak. Two active regions. Each payment calls an external acquirer that can take up to 5 s.

**Idempotency.**

- Client sends an idempotency key with each payment.
- Server inserts (key, request hash, status=pending) with a unique constraint **before** calling the acquirer. A duplicate insert means "already seen": return the stored result or "in progress".
- After the acquirer responds, store the result against the key.
- Keys kept for 24 hours: 2,000/s × 86,400 ≈ 173M keys/day. At ~200 bytes each, ~35 GB/day before replication.

**The hard case: we called the acquirer and crashed before saving the result.** You don't know if the customer was charged. Don't retry blindly. Query the acquirer by your reference, or wait for its callback, and reconcile. Every payment needs a reference you sent to the acquirer so you can ask later.

**Multi-region.**

- If the idempotency store is per region and a client retries into the other region, you can double-charge. Either route by key to a home region, or replicate the idempotency record synchronously before calling the acquirer.
- Synchronous cross-region writes add a round trip between regions to every payment (tens of milliseconds within a continent; measure your own). That's usually acceptable for payments; it's the price of not double-charging.

**Failure.** Region down: clients fail over; in-flight payments in the dead region are "unknown" until reconciled. Reconciliation jobs compare your ledger with the acquirer's settlement files daily.

**Operate.** SLIs: payment success rate split by acquirer and method, latency, and count of payments stuck in "unknown". Alert on success-rate drops per acquirer, not just overall.

---

## More prompts to practise without a worked answer

- Observability pipeline: ingest, cardinality limits, backpressure, retention (Datadog-style).
- GitHub-like file hosting with load balancing and observability (Apple).
- Monitoring and alerting system, self-hosted vs managed (Spotify).
- Deploy a web app to 50 servers (Visa).
- Distributed job scheduler with alerting (LinkedIn SSE, [LeetCode discuss](https://leetcode.com/discuss/post/6487244/)).
