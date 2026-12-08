# Google NALSD practice

Six non-abstract large system design (NALSD) problems worked the way Google describes the method, one stage at a time, with the arithmetic shown. Each stage's answer is folded. Do the stage yourself on paper first, then open it.

This page is for the Google design round. The [general walkthroughs](../nalsd-walkthroughs.md) cover eight other problems (log joining, file distribution, webhooks, rate limiting, payments, metrics, job scheduling, deploys), and the [NALSD method page](../../path/3-advanced/nalsd.md) covers the theory.

## What the round is

Google's 2015 article on hiring SREs describes it like this: you're asked to design a large system concretely, "such as a system to join different types of log entries written in multiple datacenters". Drawing boxes and naming a product isn't enough. Interviewers want "realistic estimates of throughput, storage, and so on for each component", trade-offs between reliability, cost and difficulty, and the ideal candidate can work through each layer "right down to the hardware underpinning it" ([Jones, Underwood and Nukala, ;login: June 2015](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers)).

Candidate reports from 2024-2026 match that. Prompts are production problems rather than "design Instagram": "design a logging system with high availability" ([Jointaro, Jul 2025](https://www.jointaro.com/interviews/companies/google/experiences/se-sre-bengaluru-karnataka-july-1-2025-no-offer-positive-6aed3bc1/)), and a rate limiter that had to stay consistent once it was distributed ([PracHub, Sep 2025](https://prachub.com/interview-experiences/google-sre-interview-experience-coding-networking-and-a-distributed-rate-limiter)). More reports are on the [Google company page](../../companies/google.md).

## The method, as the SRE Workbook gives it

The [Workbook's NALSD chapter](https://sre.google/workbook/non-abstract-design/) splits the work into two phases:

| Phase | Question | What you do |
|---|---|---|
| Basic design | Is it possible? | A design that works if hardware were free. Often one machine. |
| Basic design | Can we do better? | Make it meaningfully faster, smaller or cheaper. |
| Scale up | Is it feasible? | Put the real numbers in. What distributed design fits the money and hardware? |
| Scale up | Is it resilient? | What happens when a machine, a rack, a datacenter fails? |
| Scale up | Can we do better? | Iterate. Replace the part that didn't hold up. |

```mermaid
flowchart LR
    R["Requirements<br>and SLOs"] --> P["Possible?<br>one machine"]
    P --> B1["Better?"]
    B1 --> F["Feasible?<br>numbers, machines"]
    F --> RS["Resilient?<br>failure domains"]
    RS --> B2["Better?"]
    B2 -.->|"a part didn't hold"| P
```

The Workbook says you'll bounce between these. That's fine. What's not fine is skipping "feasible": no numbers is the most common way to fail this round.

## How you're graded

There's no published rubric. This one is built from the ;login: article above, the [Workbook chapter](https://sre.google/workbook/non-abstract-design/) and the [SRE Classroom](https://sre.google/classroom/) workshops. Score yourself after each problem.

| Signal | 1 (no hire) | 3 (borderline) | 5 (strong hire) |
|---|---|---|---|
| Requirements | starts drawing | asks a few questions | writes the API, the SLOs and the load before designing, and asks what's missing |
| Numbers | none, or "a lot of servers" | some numbers, units slip | QPS, bytes, storage, bandwidth and machines for each component, sanity-checked out loud |
| Bottleneck | not found | found when prompted | found unprompted: "writes, not storage, limit this" |
| Failure domains | ignored | "add replicas" | machine, rack, datacenter and network failures, with what users see in each |
| Trade-offs | one answer | names options | picks one, says what it costs and when they'd pick the other |
| Cost | never mentioned | mentioned | compares options in machines or money |
| Operations | none | "add monitoring" | SLIs tied to the SLOs, what pages, how to roll out a change |
| Iteration | defends the first design | patches it | throws away the part that didn't hold up and says why |

Google doesn't publish what changes by level. In practice, the more senior the role, the less help you should need with structure, and the more the interviewer will push on trade-offs and failure modes.

## Reference numbers

Learn these. Google's SRE Classroom hands out a one-page sheet of [latency numbers](https://static.googleusercontent.com/media/sre.google/en//static/pdf/rule-of-thumb-latency-numbers-letter.pdf). The figures below are from it:

| Operation | Time |
|---|---|
| Main memory reference | 100 ns |
| Read 1 MB sequentially from memory | 10 µs |
| SSD 4 KB random read | 20 µs |
| Round trip within the same datacenter | 0.5 ms |
| Read 1 MB sequentially from SSD | 1 ms |
| Read 1 MB sequentially from disk (HDD) | 5 ms |
| Disk seek | 10 ms |
| Read 1 MB over a 1 Gbps network | 10 ms |
| TCP round trip between continents | 150 ms |

The same sheet's rules of thumb: about 200 MB/s sequential from an HDD, about 1 GB/s from an SSD, about 1,000 MB/s from 10 Gbps Ethernet, and no more than 6-7 Europe-US round trips per second.

Handy conversions:

- A day is 86,400 seconds. Call it 100,000 for a first pass, then correct. 1 million a day ≈ 12 per second.
- Peak is usually 2-3× average. Ask, or say which you're assuming.
- 1 Gbit/s = 125 MB/s. 10 Gbit/s ≈ 1.25 GB/s.
- Plan machines at 50-70% of what they can do, not 100%.
- Little's law: things in flight = arrival rate × time each one takes.

Anything else (how many writes a storage node does, how long an image resize takes) is an assumption. Say it's an assumption, pick a round number, and say you'd measure it.

## How to practise

1. Read only the prompt and the givens. Set a 45-minute timer.
2. Work each stage on paper. Say it out loud as if someone's listening.
3. Open the stage's answer only when you've written yours. Note what you missed.
4. At the end, score yourself with the rubric above, and try the twist without opening its answer.

Better: get a friend to read the prompt and give numbers only when you ask for them, as in the [design mock](../mocks.md#4-design--nalsd-60-minutes).

---

## 1. Image server (SRE Classroom)

**Prompt.** Design a service people all over the world use to upload images, search them by user or tag, and view them at full size.

These are the givens from Google's [Distributed ImageServer workshop handout](https://static.googleusercontent.com/media/sre.google/en//static/pdf/sre_classroom_imageserver_handout_letter.pdf). Google publishes its own sample solution with the [workshop](https://sre.google/classroom/imageserver/). The answer below is mine; compare the two afterwards.

- 1 million users. Each uploads 50 images a day and runs 50 searches a day; each search leads to 2 detail views.
- Image 4 MB, thumbnail 256 KB, metadata 8 KB.
- SLOs: detail page (one full-size image) within 200 ms at the 99.9th percentile; search page (10 results with thumbnails) within 250 ms at the 99.9th percentile. SLOs apply only to images 30 days old or newer.
- 3 datacenters (Europe, Asia, North America), 100 Gbps between them, 99.99% network availability.
- A provided storage system: globally replicated, eventually consistent within minutes. Writes start within 200 ms at the 95th percentile; reads start within 100 ms at the 95th percentile. ("Starts within" is the handout's wording. Ask what it means for a 4 MB read; I've treated it as the time for the whole read.)
- Machines: 8 cores, 24 GB RAM, 10 Gbps, and either 2 × 1 TB SSD or 2 × 2 TB HDD.

### Stage 1: requirements and numbers

Write down the API and the load before anything else.

<details>
<summary>Answer: API and load</summary>

API:

- `upload(user, image, tags) -> image_id`
- `search(user_or_tag, page) -> 10 × (thumbnail, metadata)`
- `get(image_id) -> image, metadata`

Load:

| Flow | Rate | Bytes | Bandwidth |
|---|---|---|---|
| Uploads | 1M × 50 / 86,400 ≈ 580/s | 4 MB | 2.3 GB/s ≈ 18.5 Gbit/s |
| Searches | ≈ 580/s, 10 thumbnails each = 5,800 thumbnail reads/s | 256 KB | 1.5 GB/s ≈ 12 Gbit/s |
| Detail views | 2 × 580 ≈ 1,160/s | 4 MB | 4.6 GB/s ≈ 37 Gbit/s |

Storage per day: 200 TB of originals, 12.8 TB of thumbnails, 400 GB of metadata. For the 30 days the SLO covers: 6 PB, 384 TB and 12 TB.

The handout gives averages only. Ask for peak. I'll assume 2× average.

Things to ask: how long do we keep images after 30 days? Can a user delete one? Do uploads have an SLO? (The handout gives none.)

</details>

### Stage 2: is it possible? (one machine)

<details>
<summary>Answer: one machine</summary>

One web server that writes the image to the storage system, makes a thumbnail, writes that too, and keeps metadata in a local database with two indexes (by user, by tag).

It works on paper and fails on every number. 37 Gbit/s of detail views alone is nearly four times one machine's 10 Gbps NIC. Making 580 thumbnails a second is too much CPU for 8 cores if a resize takes more than about 14 ms (8 cores ÷ 580/s). 12 TB of metadata doesn't fit on 2 TB of SSD.

Say this out loud. The point of the one-machine design is to find out which resource runs out first. Here it's **network**, then metadata storage, then CPU.

</details>

### Stage 3: can we do better? The latency problem

Before scaling it out, check the SLOs against the dependency. Look closely at the storage read SLO.

<details>
<summary>Answer: the percentile mismatch</summary>

This is the interesting part of the problem.

The storage system promises reads within 100 ms **at the 95th percentile**. We promise the detail page within 200 ms **at the 99.9th**. Nothing tells us how slow the slowest 5% of storage reads are. If 1 in 1,000 takes 500 ms, we miss our SLO and there's nothing our servers can do about it.

Options:

1. **Ask.** "What's the storage read latency at the 99th and 99.9th percentiles?" This is the right first move.
2. **Hedged or parallel reads.** Send the read to two replicas and take the first answer. If the two are independent, the chance both take longer than 100 ms is 5% × 5% = 0.25%, so 99.75% finish in 100 ms. That isn't 99.9% yet, but you have another 90 ms or so of budget, and if storage p99 is under 190 ms, the chance both miss that is 1% × 1% = 0.01%. It doubles read load on storage, so check storage can take it. A cheaper variant sends the second read only after the first has taken longer than its p95 (about 100 ms), but then the second read has only about 90 ms to finish.
3. **Cache what we can.** We can't cache 6 PB of originals. We can cache thumbnails: 7 days of thumbnails is 89.6 TB, which is 45 SSD machines per datacenter at 2 TB each if you fill them completely (Stage 4 does it properly). Search pages then don't touch the storage system for recent images at all.

The latency budget for a detail view with parallel reads: about 5 ms frontend and load balancer, 2 ms metadata lookup, about 100 ms storage read (most of the time), and sending 4 MB to the user. On a fast connection that's around 110 ms, inside 200 ms. Sending 4 MB over a slow mobile link takes longer than 200 ms whatever you build, so ask whether the SLO is measured at the server (time to first byte) or at the client. It almost certainly has to be server-side.

What the interviewer is looking for: that you noticed the percentiles don't line up, without being told.

</details>

### Stage 4: is it feasible? Size it

Work out machines per service, per datacenter.

<details>
<summary>Answer: sizing</summary>

Split it into services that each do one thing, as the Classroom [NALSD workbook](https://static.googleusercontent.com/media/sre.google/en//static/pdf/nalsd-workbook-letter.pdf) recommends, so each can be sized on its own.

```mermaid
flowchart LR
    U["Users"] --> LB["Load balancer<br>per region"]
    LB --> FE["Frontend<br>(stateless)"]
    FE --> MD["Metadata service<br>by user, by tag"]
    FE --> TC["Thumbnail cache<br>SSD, last 7 days"]
    FE --> ST[("Provided storage<br>originals + thumbnails")]
    FE -->|"upload"| Q["Resize queue"]
    Q --> RW["Resize workers"]
    RW --> ST
    RW --> TC
```

Assume traffic splits evenly across the three regions, and peak is 2× average.

**Frontends.** Detail views are 37 Gbit/s globally on average, 12.3 Gbit/s per region, 25 Gbit/s at peak. Search thumbnails add about 4 Gbit/s per region at average, 8 at peak. Uploads add about 6 Gbit/s inbound per region at average, 12 at peak, but inbound and outbound are separate directions on the NIC. Outbound per region at peak: about 33 Gbit/s. At 50% of a 10 Gbps NIC, that's 7 machines. Add two for a machine being down and one being drained for a deploy: **9 per region, 27 total**. CPU isn't the limit here; the NIC is.

**Resize workers.** Assume a resize takes 50 ms of CPU (an assumption; measure it). Average 580/s × 0.05 s = 29 cores; at peak, 58 cores. Spread over three regions, 20 cores each, at 70% target use, about 28 cores, so 4 machines; with N+2, **6 per region, 18 total**. A queue in front of them absorbs upload bursts, so a backlog is a freshness problem, not an outage.

**Metadata.** 400 GB a day; 12 TB for 30 days (more if images are kept longer). On 2 TB of SSD per machine, filled to 70%, that's about 9 machines per copy. Each region keeps a full copy so search is local: **9 per region, 27 total**, more if retention is longer than 30 days. Search lookups are 580/s globally, which is nothing for 9 SSD machines.

The upload index, "the next image number for this user", is the one piece of state that has to be consistent (the [NALSD workbook](https://static.googleusercontent.com/media/sre.google/en//static/pdf/nalsd-workbook-letter.pdf) makes the same point about its own photo example). Keep it in a consensus-backed store. Everything else can be eventually consistent.

**Thumbnail cache.** 7 days in each region: 89.6 TB ÷ (2 TB × 70%) ≈ 64 machines per region. That's the biggest fleet in the design, so question it. Most thumbnail reads are probably of recent images; ask for the access pattern. If 90% of reads are for images under a day old, a 1-day cache is 12.8 TB, about 10 machines per region.

**Cross-region traffic.** The storage system replicates every upload to the other two regions: 18.5 Gbit/s × 2 = 37 Gbit/s on average, 74 at peak, on a 100 Gbps link. That's already tight, and it's before any other traffic. Say it.

**Total**, with a 1-day thumbnail cache: 27 + 18 + 27 + 30 ≈ 100 machines. With a 7-day cache, 27 + 18 + 27 + 192 ≈ 265.

</details>

### Stage 5: is it resilient?

<details>
<summary>Answer: failures</summary>

| Failure | What happens | What users see |
|---|---|---|
| One frontend | load balancer stops sending to it | nothing |
| One metadata machine | its replicas serve; re-replicate | nothing, if each shard has 3 replicas |
| A whole region | users go to the next region over a 150 ms intercontinental round trip | slower pages; detail views of images uploaded in the last few minutes may be missing, because storage is only eventually consistent |
| Storage slow at the tail | parallel reads hide some of it | SLO burn on the detail page |
| Inter-region link degraded | uploads queue for replication | images uploaded in one region don't show in others for longer |

A region failure also moves its traffic to the other two. Each region sized for one third of peak now gets half. Either size each region for 50% of peak (about 1.5× the frontends) or accept degraded service during a region outage. That's a cost decision; put it to the interviewer.

Note the 30-day clause: older images have no SLO, so they can come from slower storage, and you don't need to cache them.

</details>

### Stage 6: operate it

<details>
<summary>Answer: SLIs, alerts, rollout</summary>

- **SLIs:** detail and search latency at the 99.9th percentile, measured at the frontend for images 30 days old or newer; success rate; upload-to-searchable delay (freshness); resize queue age.
- **Alerts:** multi-window burn rate on the two latency SLOs (see [error-budget math](../cheatsheets/error-budget-math.md)), and resize queue age above a few minutes.
- **Capacity:** NIC use on frontends; cache hit rate; cross-region link use.
- **Rollout:** frontends one region at a time, canary first. Resize workers can be canaried by sending a small share of the queue to the new version and comparing output.

</details>

### Twist

"Uploads go up 10×." Try it before opening.

<details>
<summary>Answer: 10× uploads</summary>

- Upload bandwidth is 185 Gbit/s globally, 62 per region on average and about 125 at peak, so inbound alone needs 13 frontends per region at average load and 25 at peak. Better: have clients upload straight to the storage system with a signed URL, and keep frontends out of the byte path.
- Resize: 580 × 10 × 0.05 s = 290 cores at average, about 52 machines at 70% use, and twice that at peak. The queue lets you size nearer the average if a few minutes of thumbnail delay is acceptable.
- Replication: 370 Gbit/s of cross-region traffic on 100 Gbps links. **This breaks.** Options: don't replicate originals to every region (keep two copies, in the upload region and one other), replicate thumbnails everywhere and fetch originals across regions on demand (detail views of foreign images get slower), or buy more inter-region capacity.
- Storage grows to 2 PB a day; ask about retention again.

The cross-region link is the answer the interviewer is fishing for.

</details>

---

## 2. Publish-subscribe across three datacenters (SRE Classroom)

**Prompt.** Design a pub/sub service. Producers push messages to topics; each consumer pops messages from the topics it subscribes to, in order, independently of other consumers.

Givens from Google's [Distributed PubSub handout](https://static.googleusercontent.com/media/sre.google/en//static/pdf/nalsd-pubsub-handout-letter.pdf) (the [workshop page](https://sre.google/classroom/distributed-pubsub/) has slides and a sample solution):

- API: `subscribe(topic, consumer)`, `push(topic, message)`, `pop(topic, consumer) -> message`. Only messages published after a subscription are delivered.
- 5,000 topics, each with about 10,000 messages a day on average (uneven: some are much busier). 10,000 consumers, each subscribed to 5 topics on average.
- Messages average 5 KB; the maximum is 100 MB. 95% of reads are of messages 10 minutes old or less.
- Three datacenters: New York, Kansas City, Seattle, 100 Gbps between them. If one goes down, clients reconnect to the others by themselves, and the system has to keep working and recover.
- SLOs: any two datacenters can serve peak load; 99% of messages can be popped from any location within 1 second; 99% of operations succeed within 500 ms; at most 0.01% of pushed messages lost per year; at-least-once delivery; keep messages 100 days.
- A provided storage system with 1 second replication delay.
- Machines: 32 cores, 128 GB RAM, 10 Gbps, and either 1 × 2 TB SSD or 1 × 4 TB HDD. The chance a machine fails 0, 1, 2, 3 or more than 3 times a day is 40%, 40%, 15%, 4% and 1%.

### Stage 1: numbers

<details>
<summary>Answer: load and storage</summary>

| What | Arithmetic | Result |
|---|---|---|
| Pushes | 5,000 × 10,000 / 86,400 | ≈ 580/s average |
| Push bandwidth | 580 × 5 KB | ≈ 2.9 MB/s |
| Subscribers per topic | 10,000 × 5 / 5,000 | 10 on average |
| Pops | 580 × 10 | ≈ 5,800/s, ≈ 29 MB/s |
| Stored per day | 50M × 5 KB | 250 GB |
| 100-day retention | 250 GB × 100 | 25 TB per copy |
| Last 10 minutes | 2.9 MB/s × 600 | ≈ 1.7 GB |
| Allowed loss | 50M × 365 × 0.01% | ≈ 1.8M messages a year |

Two things jump out. The average load is small: a single machine could handle it. And the last 10 minutes of data, which serve 95% of reads, fit in RAM on one machine many times over. This problem is about **ordering, durability and failure**, not throughput.

Two things to ask: what's peak for the busiest topic, and how are 100 MB messages split?

</details>

### Stage 2: possible, then better

<details>
<summary>Answer: one machine, then the first fix</summary>

One machine with an append-only log per topic and a table of `(topic, consumer) -> next offset`. Push appends and returns; pop reads at the consumer's offset and moves it on. Ordering is free because one process assigns the order.

At-least-once means the offset moves only after the consumer has the message. If the pop response is lost, the consumer gets the same message again on its next pop. That's allowed; exactly-once isn't required.

What breaks: the machine. With the given failure table, the expected number of failures per machine per day is 0.4 + 0.3 + 0.12 + 0.04 (counting ">3" as 4) ≈ 0.86, and the chance it fails at least once in a day is 60%. One machine means an outage most days and losing anything not yet on disk.

Better: offsets are small. 50,000 subscriptions × about 24 bytes (topic, consumer, offset) is about 1.2 MB. Keep them in a replicated, consistent store. Message bodies are the bulk and can go to the provided storage system.

</details>

### Stage 3: feasible across three datacenters

The SLO says a message must be poppable from any datacenter within 1 second, 99% of the time. The storage system replicates in 1 second. What does that mean?

<details>
<summary>Answer: the replication-delay trap</summary>

If we rely on the storage system to move messages between datacenters, a message pushed in New York reaches Seattle after about 1 second, which leaves no time for anything else. The SLO is at the 99th percentile; the storage system's 1 second is presumably typical, and some replications will take longer. **Relying on storage replication probably misses the SLO.** Say so.

Instead, replicate messages ourselves, synchronously, before acknowledging the push:

```mermaid
sequenceDiagram
    participant P as Producer
    participant L as Topic leader (NY)
    participant K as Replica (Kansas City)
    participant S as Replica (Seattle)
    P->>L: push(topic, msg)
    L->>L: assign sequence number, append to memory log
    par
        L->>K: replicate(seq, msg)
        L->>S: replicate(seq, msg)
    end
    K-->>L: ack
    L-->>P: ok (after 1 remote ack)
    L->>L: write to storage in the background
```

- **One leader per topic** assigns sequence numbers, so ordering holds. Leadership is held through a lease in a consensus-backed lock service, with replicas in all three datacenters.
- **Ack after one remote datacenter has the message.** Now losing a whole datacenter loses no acknowledged messages. Round trips (assumptions; check them): New York-Kansas City about 30 ms, New York-Seattle about 70 ms. Push latency is about one round trip to the nearest other datacenter, well inside 500 ms.
- **Pops are served from any datacenter's replica.** The message is in every datacenter's memory within one round trip, about 70 ms at worst, so the 1-second pop SLO is easy.
- **Storage write in the background** for the 100-day retention. If a leader dies before the background write, the replicas still have the message.

Sizing: topics shard by `topic_id` across leaders. Load is small, so the machine count comes from failure tolerance, not throughput.

- Memory: the hot 10 minutes is 1.7 GB. Keep an hour in RAM (10 GB) on every replica.
- Archive: 25 TB per copy. If we kept it ourselves on 4 TB HDDs at 70%, that's 9 machines per copy. Using the provided storage system for it is simpler.
- Topic servers: "any two datacenters can serve peak". Even 100× average load fits on a few machines, so run **5 topic servers per datacenter** (so a busy topic can have a machine to itself), plus **5 lock-service replicas** spread 2-2-1.
- Inter-DC traffic: 2.9 MB/s × 2 replicas is about 46 Mbit/s on 100 Gbps links. Nothing.

</details>

### Stage 4: resilient

<details>
<summary>Answer: failures and recovery</summary>

| Failure | Handling |
|---|---|
| Topic leader dies | Its lease expires (say 10 seconds). A replica in another datacenter takes the lease and continues from the last sequence number it has. Pushes for that topic fail or queue for up to 10 seconds. With a 0.86/day failure rate per machine and 15 topic servers, that's about 13 failovers a day; each affects the topics on that machine. |
| A datacenter goes down | Clients reconnect elsewhere. Topics led from there fail over. Acked messages are in at least one other datacenter, so nothing is lost. |
| The datacenter comes back | Its replicas catch up from the current leaders by sequence number before serving pops. |
| Split brain | Only the lease holder can assign sequence numbers. A leader that can't renew its lease stops accepting pushes before the lease runs out (fence with the lease epoch). |
| Consumer offset updates lost | The consumer gets some messages twice. At-least-once allows it. |

Check the loss budget: a message is lost only if both the leader and its acknowledging replica fail before the background storage write, which takes seconds. That's far less than 0.01%.

Large messages: store anything over, say, 1 MB as a blob in the storage system and put a pointer in the log. Otherwise one 100 MB message holds up everything behind it in the topic.

</details>

### Twist

"One topic gets 50% of all traffic."

<details>
<summary>Answer: a hot topic</summary>

Ordering per topic forces one leader to assign sequence numbers, so one topic can't be split without losing total order. Options: batch sequence assignment (the leader assigns a range per batch), give the hot topic a dedicated machine, or ask whether the producer needs total order across the topic or only per key. If it's per key, split the topic into partitions keyed by that, the way Kafka does. Say what the product gives up.

</details>

---

## 3. Push a config change to 200,000 machines

**Prompt.** A team needs to push configuration changes to 200,000 machines in 20 clusters. A change must reach every machine within 10 minutes. A bad config has caused outages before. Design the system.

Assumptions (state them, then check with the interviewer): a config bundle is 5 MB; 50 changes a day; each machine has a local agent.

### Stage 1: numbers and the naive design

<details>
<summary>Answer: one server pushes everything</summary>

- Bytes per change: 200,000 × 5 MB = 1 TB.
- One server at 10 Gbit/s (1.25 GB/s): 1 TB ÷ 1.25 GB/s = 800 seconds, about 13 minutes. Already over 10 minutes, with nothing to spare for retries.
- 50 changes a day is 50 TB a day out of one server.

And it has no safety at all: every machine gets the bad config at the same time.

</details>

### Stage 2: better and feasible

<details>
<summary>Answer: tiered distribution and deltas</summary>

```mermaid
flowchart TD
    A["Author + review"] --> V["Validate<br>schema, policy, dry run"]
    V --> S[("Config store<br>consensus-backed:<br>version pointer per stage")]
    S --> G["Global distributors (3)"]
    G --> C1["Cluster cache 1"]
    G --> C2["Cluster cache ..."]
    G --> C20["Cluster cache 20"]
    C1 --> M1["10,000 agents"]
    C20 --> M20["10,000 agents"]
```

- **Tiers.** The global tier sends each change to 20 cluster caches: 20 × 5 MB = 100 MB. Each cluster cache serves 10,000 machines: 50 GB at 1.25 GB/s = 40 seconds. Two caches per cluster halves that and gives redundancy.
- **Deltas.** Most changes touch a few keys. Send a diff against the version the agent has, with the full bundle as a fallback. A 50 KB diff to 10,000 machines is 500 MB per cluster, under a second.
- **Pull with a watch.** Agents keep a long poll open to their cluster cache and fetch when the version pointer moves. 10,000 idle connections per cache is cheap. Pull means a machine that was down catches up by itself when it comes back.
- **The version pointer is the critical state.** "Which version should stage N run" is small and must be consistent, so it lives in a consensus-backed store. The bundles themselves are immutable and content-addressed (named by their hash), so caches can't serve a half-written one.

</details>

### Stage 3: safe

This is where the round is won. How do you stop a bad config taking down 200,000 machines?

<details>
<summary>Answer: staged rollout with automatic stop</summary>

- **Validate before rollout:** schema, policy checks, and load the config in a sandboxed copy of the service.
- **Stages, with bake time:** one canary cluster's 1% (100 machines) → that whole cluster → 5 clusters → all 20. With a 2-minute bake per stage plus about 40 seconds of distribution, four stages take about 11 minutes. That's over the 10-minute target. Say so, and offer the trade: shorter bakes, or fewer stages, or a 15-minute target. Don't hide it.
- **Health gate:** each stage advances only if error rate, crash count and the service's own SLIs on the changed machines are no worse than on unchanged ones. Compare to a control group, not to a fixed threshold.
- **Rollback is moving the pointer back.** Machines already have the previous bundle cached locally, so rollback doesn't depend on distribution being healthy.
- **Agents fail safe:** if a new config doesn't parse or the service fails its health check after loading it, the agent reverts to the last good config by itself and reports.
- **Never all at once:** the system shouldn't allow a push to all 20 clusters in one step, even by an admin, except through a separate, audited emergency path.

Why this matters: a fast global config push with no staging is one of the most common causes of big outages. See the [outage index](../outage-index.md) for public examples.

</details>

### Twist

"We need a kill switch that turns a feature off everywhere in under 60 seconds."

<details>
<summary>Answer: a fast path for small changes</summary>

A separate, tiny channel: a flag that's a few bytes, already watched by every agent. Distribution is the version pointer change plus a few bytes per machine, which takes seconds. Because it can only turn things off (a constrained, tested direction), skipping the bake time is an acceptable risk. Ask: what stops someone using the kill switch path for normal changes? Answer: it only accepts boolean flags from a pre-registered list.

</details>

---

## 4. Log storage and search, 5 TB a day

**Prompt.** Store application logs from all services, 5 TB a day, for 30 days. Engineers search them during incidents: "all lines from service X containing request ID Y in the last hour" must come back in under 10 seconds.

Assumptions to state: peak ingest 3× average; logs compress about 8× (typical for text logs; measure yours); storage machines with 12 × 8 TB HDDs and 10 Gbps.

### Stage 1: numbers

<details>
<summary>Answer: ingest and storage</summary>

| What | Arithmetic | Result |
|---|---|---|
| Average ingest | 5 TB / 86,400 | ≈ 58 MB/s ≈ 460 Mbit/s |
| Peak ingest | × 3 | ≈ 175 MB/s |
| Raw, 30 days | 5 TB × 30 | 150 TB |
| Compressed, 30 days | 150 / 8 | ≈ 19 TB |
| With 3 replicas | × 3 | ≈ 56 TB |
| One hour, all services | 5 TB / 24 | ≈ 210 GB raw |

Ingest is modest. Storage is modest once compressed. The question is how much to index.

</details>

### Stage 2: index everything, or scan?

<details>
<summary>Answer: the trade-off</summary>

Two designs:

1. **Full-text index** (the Elasticsearch approach). Every word is searchable fast. The index is often as big as the compressed data, or bigger, and indexing at ingest costs a lot of CPU. You pay all the time, for searches you mostly never run.
2. **Index only labels, scan the rest** (the Loki approach). Index service, host, level and time. A query picks the chunks for service X in the last hour, then scans them.

Check design 2 against the 10-second SLO. If service X is 1% of traffic, its last hour is 2.1 GB raw, about 260 MB compressed. Assume decompress-and-grep runs at 500 MB/s of raw data per core (an assumption; measure it). 2.1 GB ÷ 500 MB/s ≈ 4.2 core-seconds. Spread over 8 cores, about half a second. Comfortably inside 10 seconds.

The query that breaks it: "this request ID, any service, last 24 hours" is 5 TB raw, 10,000 core-seconds. On 100 cores that's 100 seconds. Options: a small extra index just for request IDs and trace IDs (a few bytes per line), or tell users to scope by service first. A bloom filter per chunk for request IDs is a neat middle ground: it lets you skip chunks that definitely don't contain the ID.

Pick design 2 plus a request-ID bloom filter, and say why: cheaper ingest and storage, fast enough for the queries incidents actually need.

</details>

### Stage 3: feasible and resilient

<details>
<summary>Answer: machines and failure</summary>

- **Ingest:** receivers batch lines into chunks per service (say 1 MB compressed or 1 minute, whichever comes first), then write them out. 175 MB/s at peak; assume each receiver handles 50 MB/s of compression (an assumption). 4 receivers, 6 with headroom, in at least two zones.
- **Storage:** 56 TB on 96 TB machines is less than one machine, which is the wrong way to think about it. You need at least three machines in three failure domains for three replicas, plus enough spindles to scan. HDDs give about 200 MB/s each, so a 12-disk machine reads about 2.4 GB/s compressed, about 19 GB/s of raw log. Six storage machines, two per zone, is enough for both space and scan speed. Better still, put chunks in object storage and keep only the label index on your own machines.
- **Queriers:** stateless, scale with query load. 10 machines handles several incident queries at once.
- **Failure:** losing a receiver loses its unflushed buffer (up to a minute of logs) unless clients retry. Have agents on each host buffer to local disk and retry, so a receiver crash means delay, not loss. Losing a zone: the other two have replicas.

Ask about the hard requirement hiding in this problem: are logs used for audit or billing? If yes, "up to a minute lost" isn't acceptable and the agents need to keep data until it's acknowledged as durably written.

</details>

---

## 5. Move a live service from a NoSQL store to SQL

**Prompt.** A user-profile service reads from a key-value store at 20,000 reads a second and 2,000 writes a second. 2 TB of data. Move it to a SQL database with no downtime and no visible latency change.

This prompt appears in a 2026 summary of reported Google SRE questions. I could only read it through search results, because the subreddit it was posted in has since been banned, so treat it as unverified.

### Stage 1: the plan

<details>
<summary>Answer: phases</summary>

```mermaid
flowchart LR
    A["1. Dual write<br>old is source of truth"] --> B["2. Backfill<br>old to new, rate-limited"]
    B --> C["3. Verify<br>shadow reads + checksums"]
    C --> D["4. Shift reads<br>1% → 10% → 50% → 100%"]
    D --> E["5. New is source of truth<br>stop dual writes"]
    E --> F["6. Keep old for a<br>rollback window, then delete"]
```

1. **Dual write.** Every write goes to the old store (authoritative) and the new one. A failed write to the new store is logged and retried, never shown to the user.
2. **Backfill** existing data, rate-limited. At 50 MB/s, 2 TB takes 2 TB ÷ 50 MB/s = 40,000 seconds, about 11 hours. Run it below what the old store can take on top of live load.
3. **Verify.** Shadow-read: serve from the old store, also read the new store, and compare off the request path. Count mismatches by type. Run a checksum job per key range.
4. **Shift reads** in steps, with the old store as fallback and automatic rollback on error rate or p99 latency.
5. **Switch the source of truth**, then stop writing to the old store.
6. **Keep the old store** read-only for a rollback window (a couple of weeks), then delete it.

</details>

### Stage 2: what goes wrong

<details>
<summary>Answer: races, capacity and rollback</summary>

- **Backfill races live writes.** The backfill reads key K at version 5; a live write sets version 6 in both stores; then the backfill writes version 5 to the new store and overwrites it. Fix: the backfill only inserts if the key isn't there, or writes conditionally on a version or timestamp column.
- **SQL capacity.** 2,000 writes a second on one primary is fine for most SQL databases with good indexes (measure it). 20,000 reads a second: read replicas, or a cache in front. Replicas lag, so reads that must see the user's own last write go to the primary or use the cache.
- **Latency.** The key-value store answered in about 1 ms. A SQL query with a join could be 5-10 ms. Load-test the new read path at full rate before shifting any reads, and keep the queries to single-row lookups by primary key.
- **Schema.** NoSQL documents have fields nobody wrote down. Find them by scanning a sample before you design tables, and decide what to do with records that don't fit.
- **Rollback at each phase.** Before step 5, rollback is "stop reading the new store". After step 5, the old store is stale unless you reverse the dual write (new to old) until the rollback window ends. Say this; candidates often forget it.

</details>

### Grading notes

The interviewer is checking that you think in reversible steps, size the backfill, find the race, and keep latency visible at every stage. A design that ends with "and then we switch over" fails.

---

## 6. A unique-ID and lock service across three regions

**Prompt.** Many services need globally unique, increasing IDs (up to 1 million a second in total) and short-lived locks. Design a service that keeps working if one region is lost.

Assumptions: three regions; round trips (check them) of 0.5 ms within a datacenter (from the [latency sheet](https://static.googleusercontent.com/media/sre.google/en//static/pdf/rule-of-thumb-latency-numbers-letter.pdf)), about 30 ms between the two closest regions and about 80 ms between the farthest.

### Stage 1: consensus cost

<details>
<summary>Answer: what a consensus write costs</summary>

Unique, increasing IDs and locks are critical state: if two clients get the same ID or both hold the lock, correctness is gone. That needs consensus. The Classroom [NALSD workbook](https://static.googleusercontent.com/media/sre.google/en//static/pdf/nalsd-workbook-letter.pdf) gives the cost for a leader-based Paxos: a commit is one round trip between the leader and the nearest quorum, plus the client's round trip to the leader.

Placement: 5 replicas, 2 in region A, 2 in region B, 1 in region C. The leader is in A. A quorum is 3: the leader, its neighbour in A (0.5 ms), and one replica in the nearest other region (30 ms). So **a commit is about 30 ms** plus the client's trip to the leader. A client in region C pays 80 ms more on top.

Throughput: each commit takes about 30 ms, but the leader can pipeline and batch. Without batching, a leader doing one commit at a time does 1 ÷ 0.03 ≈ 33 commits a second. With batching, it's limited by CPU and disk, not latency.

</details>

### Stage 2: 1 million IDs a second

<details>
<summary>Answer: hand out blocks</summary>

Don't run consensus per ID. Give each client a block of IDs per consensus write.

- Block of 10,000 IDs per request: 1,000,000 / 10,000 = 100 commits a second. Easy with batching.
- IDs are then unique and increasing per block, not strictly increasing globally across clients. Ask whether that's acceptable. Most "increasing" requirements mean "roughly time-ordered", which blocks satisfy.
- If a client crashes, the rest of its block is lost. Gaps are fine unless someone needs gap-free IDs (invoice numbers, for example). Ask.

An alternative with no consensus on the hot path: Snowflake-style IDs (timestamp + machine ID + counter). Then only machine-ID assignment needs consensus. The cost is dependence on clocks: a clock that jumps backwards can produce duplicates unless the generator refuses to issue IDs until its clock passes the last timestamp it used.

</details>

### Stage 3: locks and failure

<details>
<summary>Answer: leases and fencing</summary>

- **Locks are leases** with a timeout, renewed by the holder. If the holder dies, the lease expires and someone else gets it.
- **Fencing tokens.** Each grant returns an increasing number. The protected resource rejects writes carrying a lower number than the last it saw. Without this, a holder that paused for a long GC and woke up after its lease expired can still write.
- **Region loss.** Losing region C (1 replica) changes nothing. Losing A (the leader's region, 2 replicas) leaves 3 of 5: B's two and C's one, still a quorum. A new leader is elected in B; commits now cost the B-C round trip. Losing A and B at once leaves 1 of 5: no quorum, no writes. That's the price of consistency; say it plainly.
- **Reads.** "Who holds lock X" can be served stale from the nearest replica for monitoring, but anything that acts on the answer must read from the leader.

This is the design behind Google's [Chubby](https://research.google/pubs/the-chubby-lock-service-for-loosely-coupled-distributed-systems/) lock service, and it's worth reading the paper before the interview.

</details>

---

## Self-check

Answer out loud before opening.

<details>
<summary>1. A dependency promises 100 ms at the 95th percentile. You need 200 ms at the 99.9th. What do you do first?</summary>

Ask for its 99th and 99.9th percentile latency. If it can't tell you, plan for hedged or parallel requests (and check the dependency can take the extra load) or a cache, and say the SLO is at risk until you know.

</details>

<details>
<summary>2. Average load is 580 requests a second. Why might the design still need 15 machines?</summary>

Because the machine count can come from failure tolerance, not throughput: replicas in several failure domains, room to lose a datacenter, a machine down and one being drained for a deploy. Say which constraint set the number.

</details>

<details>
<summary>3. Why acknowledge a push only after a second datacenter has it?</summary>

So that losing the first datacenter, including everything in its memory and on its disks, loses no message the producer was told was saved. The cost is one cross-datacenter round trip on every push.

</details>

<details>
<summary>4. What's the commit latency for 5 Paxos replicas placed 2-2-1 across regions, with the leader in a 2-replica region?</summary>

About one round trip from the leader to the nearest other region, because the quorum of 3 is the leader, its local neighbour and one replica in the nearest region. Clients pay their own round trip to the leader on top.

</details>

<details>
<summary>5. A full-text index or a label index with scans: how do you decide?</summary>

Work out what the common queries cost under each. If incident queries are scoped by service and time, scanning a few GB is fast and saves indexing everything at ingest. If people search arbitrary text across everything, you need an index, or a cheap filter such as a bloom filter for the few fields they search on.

</details>

<details>
<summary>6. The design meets the SLO only if the cross-region link runs at 74% at peak. Is that OK?</summary>

No. Say it's a risk: one link degrading or a traffic spike means replication falls behind. Options: fewer replicas of the large objects, replicating only derived data, compression, or more capacity. Pick one and name what it costs.

</details>

## Sources

- [Hiring Site Reliability Engineers, ;login: June 2015](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers)
- [SRE Workbook, chapter 12: Introducing Non-Abstract Large System Design](https://sre.google/workbook/non-abstract-design/)
- [SRE Classroom](https://sre.google/classroom/): [Distributed ImageServer](https://sre.google/classroom/imageserver/) and [Distributed PubSub](https://sre.google/classroom/distributed-pubsub/), with handouts, the [NALSD workbook](https://static.googleusercontent.com/media/sre.google/en//static/pdf/nalsd-workbook-letter.pdf) and the [latency numbers sheet](https://static.googleusercontent.com/media/sre.google/en//static/pdf/rule-of-thumb-latency-numbers-letter.pdf)
- [The Chubby lock service for loosely-coupled distributed systems](https://research.google/pubs/the-chubby-lock-service-for-loosely-coupled-distributed-systems/) (Burrows, OSDI 2006)
