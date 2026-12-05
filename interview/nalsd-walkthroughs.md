# NALSD and infrastructure design walkthroughs

Eight worked problems with the arithmetic shown. Problems 6-8 hide the model answer in a folded block, so you can attempt them cold. Try each one on paper, timed, **before** reading the answer.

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

## 6. Metrics and observability pipeline

**Prompt.** Build the pipeline that takes metrics from every host and container in the company, stores them, and serves dashboards and alerts. Say how you stop one team from breaking it for everyone. (A secondary source describes Datadog SRE design rounds this way; see the [Datadog page](../companies/datadog.md).)

Try it before you open the answer. Things to decide: how many series, how many samples per second, how many bytes per sample, how long you keep raw data, and what happens when a team ships a label with a user ID in it.

<details>
<summary>Model answer</summary>

**Assumptions.**

- 20,000 hosts, each with about 30 containers.
- About 1,000 series per host (node exporter and system agents) and 100 per container.
- Active series: 20,000 × (1,000 + 30 × 100) = 80 million.
- Scrape every 15 s.
- About 1.5 bytes per sample after compression. Prometheus-style Gorilla encoding usually lands at 1-2 bytes; I'd measure ours.
- Raw data kept 15 days, downsampled data kept 13 months.

**Rates.**

- Samples per second: 80M / 15 s ≈ 5.3 million samples/s.
- Raw storage per day: 5.3M × 86,400 × 1.5 B ≈ 690 GB/day. 15 days ≈ 10 TB. With replication factor 3 for ingest (or 2 plus object storage), budget about 30 TB of hot disk.
- Downsampled to 5-minute resolution, that's 20× fewer samples: about 35 GB/day, 13 TB for 13 months. Put it in object storage, which is cheap.
- Memory is the real constraint. If each active series costs about 4 KB in the ingester head block (measure it; it depends on label size), 80M series × 4 KB = 320 GB of RAM across the ingesters, times replication 3 = about 1 TB. At 64 GB per ingester with headroom: about 20-25 ingesters.

**Design.**

- Agents on each host scrape locally and remote-write to a regional gateway. Local scraping means a network partition loses freshness, not data, if the agent buffers (a write-ahead log on disk, say 2 hours).
- Gateway → a distributor that hashes each series to ingesters (consistent hashing, replication 3). Ingesters hold the last 2 hours in memory, then flush blocks to object storage.
- Queries go through a query frontend that splits long ranges by day and caches results. Recent data comes from ingesters, older data from object storage via store gateways.
- Alerting rules run in a separate ruler component, so a dashboard storm can't delay alerts.

**Stopping one team breaking it.** This is the part the interviewer is waiting for.

- Per-tenant limits: max active series, max samples/s, max labels per series, max label value length. Reject over-limit writes with a clear error and a metric the team can see.
- A cardinality report per tenant per metric, so a team can see that `http_requests_total{user_id=...}` is 4 million series.
- Per-tenant query limits too: max series per query, max time range, query timeout.
- The arithmetic shows why: one label with 1M distinct user IDs on a metric that already has 10 series per pod across 1,000 pods could add up to 10 billion series in theory. Even 1% of that is 100M series, more than the whole company's normal load.

**Failure.**

- An ingester dies: with replication 3 and quorum writes (2 of 3), writes continue. Its replacement replays from the WAL.
- A region's gateway is down: agents buffer locally for 2 hours. Beyond that you lose data, and you should say so plainly.
- The pipeline monitoring itself is a trap. Run a small, separate "meta-monitoring" Prometheus that watches the pipeline and pages through a different path.

**Operate.** SLIs: ingest success rate, end-to-end freshness (time from scrape to queryable, p99), query latency for alert rules separately from dashboards. Alert on freshness for rule evaluation, because that's what decides whether pages fire on time.

**Twist to expect:** "a team ships a deploy that doubles series overnight." The limits reject the excess for that tenant only; everyone else is unaffected; the team gets a clear error. Without limits the ingesters run out of memory and everyone loses alerting.

</details>

---

## 7. Distributed job scheduler

**Prompt.** Teams submit jobs that run on a schedule (cron-like) or once at a set time. Design the scheduler so each job runs once, on time, and the owners hear about it when it doesn't. (LinkedIn has asked a version; [LeetCode discuss](https://leetcode.com/discuss/post/6487244/).)

Decide: how many jobs, how bursty the start times are, what "exactly once" really means here, and how a job's owner finds out it didn't run.

<details>
<summary>Model answer</summary>

**Assumptions.**

- 2 million scheduled jobs. Most run hourly or daily.
- Start times cluster: people love `0 * * * *`. Assume 30% of hourly jobs start at minute 0.
- Each job run takes between 1 second and 1 hour; median 30 s.
- A job is late if it starts more than 60 s after its scheduled time.

**Rates.**

- Say 1.5M hourly jobs and 0.5M daily jobs. Runs per hour: 1.5M + 0.5M / 24 ≈ 1.52M. Average: 1.52M / 3,600 ≈ 420 starts/s.
- The peak matters more. 30% of 1.5M hourly jobs at minute 0 = 450,000 starts in the first few seconds of the hour. Spread over the 60 s lateness budget, that's 7,500 starts/s, nearly 18× the average.
- Concurrent running jobs (Little's law): 420/s × 30 s median ≈ 12,600 at once on average. The long tail of hour-long jobs pushes this up; plan for 30,000-50,000 and measure.

**Design.**

- Job definitions in a replicated database (the source of truth).
- **Time-bucketed trigger table:** for each job, store its next run time. Shard it by job ID across N scheduler workers. Each worker scans its shard for rows due in the next few seconds.
- **Leases, not locks forever:** a worker claims a due run by writing `(job_id, scheduled_time)` with a lease that expires in, say, 30 s. The unique key on `(job_id, scheduled_time)` is what makes duplicate triggering impossible, even if two workers think they own the shard.
- Claimed runs go onto a queue. An executor pool takes them and runs them (in containers on a cluster).
- After a run completes, write the result and compute the next run time.

**"Exactly once" honestly.** The scheduler can guarantee it creates one run record per `(job, scheduled_time)`. It can't guarantee the job's side effects happen once, because an executor can die after the work and before reporting. So: at-least-once execution, idempotent jobs, and an ID per run that jobs can use to dedupe. Say this out loud; it's what the interviewer is checking.

**Smoothing the top of the hour.**

- Add per-job jitter at submission (users who don't care about exact timing get a fixed random offset within, say, 5 minutes). If even half of the minute-0 jobs accept jitter, the peak drops from 7,500/s to roughly 3,750/s plus a flat 750/s spread.
- Pre-load due runs a minute ahead, so the database scan isn't on the critical path at :00.

**Failure.**

- A scheduler worker dies: its shard's leases expire; another worker takes the shard within 30 s. That's inside the 60 s lateness budget.
- The database is unavailable: no new runs are triggered. Already-claimed runs continue. When it comes back, the workers find runs that are past due and must decide: run late, or skip and record "missed". Make this a per-job policy (`catch_up: true/false`), because a backup job should run late and a "send the 9 am email" job shouldn't.
- An executor dies mid-job: the run's heartbeat stops; after a timeout, mark it failed and retry if the job allows it.

**Operate.**

- SLIs: % of runs started within 60 s of schedule (the scheduling SLO), and separately % of runs that succeeded (that's mostly the job owner's problem).
- The alert that matters most: **a job that didn't run at all.** Owners can't notice absence on their own. Track "last successful run" per job and alert the owner when it's older than its interval × 2.
- Watch the minute-0 peak lag every hour; it's your early warning for capacity.

**Twist to expect:** "a region goes down." Run the scheduler active-passive across regions with the trigger table replicated. The passive region takes over the leases. You'll see a burst of runs that were due during the failover, which is exactly why the catch-up policy matters.

</details>

---

## 8. Deploy a web app to 50 servers

**Prompt.** You have a web app running on 50 servers behind a load balancer. Design how a new version gets deployed several times a day, safely. (Visa has asked this; see the [Visa page](../companies/visa.md).)

It sounds simple, and that's the trap. Numbers to decide: how many servers you take out at once, how long each step takes, how you know a version is bad, and how fast you can go back.

<details>
<summary>Model answer</summary>

**Assumptions.**

- 50 servers, peak 10,000 requests/s total, so 200 req/s each.
- Each server can handle 300 req/s before latency degrades (measure it with a load test).
- Draining a server (stop new connections, finish in-flight ones) takes 30 s. Starting the new version and passing health checks takes 60 s.
- Deploys happen 5 times a day.

**How many servers can be out at once?**

- At peak, 10,000 req/s over servers that can each take 300 req/s means you need at least 10,000 / 300 ≈ 34 servers in service. 50 − 34 = 16 can be out at once, in theory.
- Keep headroom for losing a server mid-deploy and for traffic spikes. Take out at most 10% at a time: 5 servers per batch. The remaining 45 run at 10,000 / 45 ≈ 222 req/s each, about 74% of capacity. Fine.

**How long does a rolling deploy take?**

- Each batch: 30 s drain + 60 s start and health check = 90 s.
- 50 / 5 = 10 batches × 90 s = 15 minutes, before bake time.

**Make it safe: a canary first.**

1. Deploy to 1 server (2% of traffic). Bake for 10 minutes.
2. Compare it with the other 49 on error rate and latency. With 200 req/s on the canary, 10 minutes is 120,000 requests. If the normal error rate is 0.1%, you'd expect about 120 errors; a canary at 0.5% would show about 600. That difference is easy to see. If the canary only got 2 req/s, 10 minutes wouldn't be enough to tell; say this, because it shows you know canary analysis is statistics.
3. If it looks healthy, roll the rest in batches of 5, pausing between batches to check the same signals.

Total: 10 minutes canary + about 15 minutes rollout ≈ 25-30 minutes per deploy. Five deploys a day ≈ 2.5 hours of deploying. Acceptable; if not, increase the batch size off-peak.

**Rollback.**

- Keep the previous version on each server (or the previous image in the registry), so rollback is the same rolling process in reverse, with no build step.
- Full rollback: 10 batches × 90 s = 15 minutes. If that's too slow for a bad release, use blue-green instead: run a second set of 50 servers with the new version and switch the load balancer. Rollback is then one switch, seconds. It costs double the servers during the deploy, which you can say is the trade-off.
- Database changes must be backward compatible (expand, then contract in a later deploy), otherwise rollback breaks.

**What counts as bad, automatically?** Error rate on the new version more than 2× the old version's, or p99 latency 20% worse, measured on the canary and after each batch. An automatic halt and rollback on those signals beats a human watching dashboards at 3 am.

**Failure during the deploy.** A server fails to come back healthy: stop the rollout, don't keep going. A different server dies for unrelated reasons mid-deploy: you've only got 44 in service for a few minutes, about 227 req/s each, still under capacity, which is why you left headroom.

**Operate.** Track deploy frequency, deploy duration, change failure rate and time to restore (the four DORA metrics). Freeze deploys automatically when the error budget is exhausted ([Stage 2 SLOs](../stages/stage-2-reliability-operations/slos.md)).

**Twist to expect:** "now it's 5,000 servers in three regions." Same ideas, more stages: one canary server, then one region's 1%, then one full region, then the others, with bake time between. And deploy regions one at a time, never all three at once.

</details>

---

## More prompts to practise without a worked answer

- GitHub-like file hosting with load balancing and observability (Apple).
- Monitoring and alerting system, self-hosted vs managed (Spotify).
- Global DNS-based failover for a public API, including health checks and TTL choice.
- A log search service for 5 TB/day of application logs, with 30 days of retention.
