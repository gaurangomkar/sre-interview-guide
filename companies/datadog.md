# Datadog

**Evidence:** moderate · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer, Software Engineer (infrastructure)

> **Confirm the loop with your recruiter.**

## Round by round

**Senior/mid engineer loop, US, Aug 2024 ([LeetCode discuss](https://leetcode.com/discuss/post/6376092/datadog-interview-full-loop-seniormid-le-x8uq/)).** This is an engineering loop, not titled SRE, but it shows the coding style:

1. Two coding rounds (60 min each). Interviewers mostly watched and ran test cases at the end. Problems: a buffered file writer that flushes when full or on demand (follow-up: circular buffer); a stream of queries and log lines where you print which queries match each line.
2. System design (60 min): a budgeting app with card transactions, analytics and threshold notifications.
3. Values (45 min).
4. Technical deep dive on past projects (45 min).

[devopsinterviewprep.com](https://devopsinterviewprep.com/company/datadog) describes the SRE side as practical Go/Python coding (logs, aggregation, rate limits, buffers), design around telemetry ingest, backpressure, storage, cardinality and retention, and Linux debugging (CPU, I/O, DNS, cgroups, `strace`/`tcpdump`/`perf`). Treat that as secondary.

## What's tested

Practical code that passes tests, comfort with high-volume data paths and observability trade-offs, production debugging.

## Prep tips

- Read the problem statement slowly; the LeetCode poster missed a case-sensitivity detail.
- Practise the buffered writer and log matcher from the [coding problem set](../interview/rounds/coding.md).
- Observability-pipeline design: ingest, cardinality limits, backpressure, retention.

## Sources

- [LeetCode discuss: Datadog full loop](https://leetcode.com/discuss/post/6376092/datadog-interview-full-loop-seniormid-le-x8uq/) (Feb 2025 post, Aug 2024 loop)
- [devopsinterviewprep.com: Datadog](https://devopsinterviewprep.com/company/datadog) (secondary)
