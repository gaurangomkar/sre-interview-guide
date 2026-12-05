# NALSD: non-abstract large system design

Google's SRE design round is **non-abstract large system design**. You design a system and then size it with real numbers (QPS, disk, bandwidth, machine counts, failure domains) instead of stopping at boxes and arrows. The canonical source is [SRE Workbook chapter 12](https://sre.google/workbook/non-abstract-design/).

Other companies ask the same kind of thing without the name. Meta PE has asked "distribute a file to a very large number of nodes, with minimal cost", verbally, no diagrams, and a candidate who prepped product-style design felt they bombed it ([r/leetcode](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/)). LinkedIn has asked how to move a file to 10,000 servers ([Jointaro, 2025](https://www.jointaro.com/interviews/companies/linkedin/experiences/senior-sre-india-march-11-2025-no-offer-positive-9680fd85/)). This is not "design Twitter".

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

1. Size storage and bandwidth for 3 TB/day of logs, 30-day retention, three replicas.
2. Design file distribution to 10,000 nodes. What's the bottleneck with one source? What changes with a tree or peer-to-peer?
3. Design webhook delivery with retries and dedupe. What does the receiver need to do?
4. Your design has to survive one region going down. What does that cost?

## Links

- [SRE Workbook: non-abstract large system design](https://sre.google/workbook/non-abstract-design/).
- [Prepfully: Google SRE guide](https://prepfully.com/interview-guides/google-site-reliability-engineer) describes the two-phase approach and a multi-datacenter log-join prompt.
- [system-design-primer](https://github.com/donnemartin/system-design-primer): useful for building blocks, but it's product-style design. Add the numbers and failure domains yourself.
