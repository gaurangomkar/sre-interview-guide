# Uber

**Evidence:** thin · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer, Senior/Staff SRE

> **Confirm the loop with your recruiter.**

## Round by round

**Virtual loop, L5 offer, 2026 ([Primly](https://primly.io/c/uber/thread/primly-human-uber-sre-loop-breakdown-0)).** Treat this one with care: the post and every reply on that page are attributed to "Primly Research Team" with the same timestamp, so I can't tell who wrote it or whether it's a real candidate. It's detailed and plausible, which is why it's here, but it's the main reason this page is graded thin.

1. **Coding:** a rate limiter, then distributed follow-ups.
2. **System design:** surge pricing; consistency vs latency.
3. **Coding:** a sliding-window problem.
4. **Ops / on-call:** three regions returning 500s while dashboards lag; incident command and comms.
5. **Behavioural:** two interviewers, ownership questions followed several layers deep.

**Staff SRE, Chicago, Jul 2024 ([Jointaro](https://www.jointaro.com/interviews/companies/uber/experiences/staff-site-reliability-engineer-chicago-il-july-24-2024-no-offer-positive-e121dccb/)):** "multiple coding challenges as well as people interviews", coding in Python. No more detail.

**SRE, San Francisco, May 2017, no offer ([Jointaro](https://www.jointaro.com/interviews/companies/uber/experiences/site-reliability-engineer-san-francisco-ca-may-1-2017-no-offer-neutral-9d1c86c7/)).** Old, but first-hand and detailed, and the questions are still good practice. A one-hour phone screen with an SRE (short coding, then web architecture), a 90-question online personality test, then five onsite interviews:

1. Whiteboard a "moving target" architecture problem.
2. Linux systems and troubleshooting.
3. Reliably monitoring large data migrations.
4. Whiteboard coding plus an interactive coding exercise on your own laptop.
5. Monitoring.

Questions listed: design a system for 100 TB of data a day worldwide; investigate a VM you can't SSH into; one in 20 requests fail through an LB, frontend, backend and database, find out why; an LRU cache; the greatest difference in an array.

Other write-ups mention CodeSignal, a harder "machine coding" round and a bar-raiser; at least one of those is a reconstruction.

## What's tested

Coding plus real incident command, design opinions with reasons, ownership stories that survive follow-ups.

## Prep tips

- [Rate limiter walkthrough](../interview/nalsd-walkthroughs.md#4-rate-limiter-one-host-then-distributed) and sliding-window problems.
- "One in 20 requests fail" is a good drill: work out which layer could fail only some of the time (often one bad backend out of many). [Scenario 8](../interview/troubleshooting-scenarios.md#8-intermittent-timeouts-and-tls-handshake-failures) is close, and [scenario 7](../interview/troubleshooting-scenarios.md#7-ssh-refused-or-hanging-you-have-console-access-only) covers the VM you can't SSH into.
- [Scenario 17](../interview/troubleshooting-scenarios.md#17-three-regions-returning-500s-and-dashboards-are-lagging).
- Ownership stories with at least three layers of "why" and "what then".

## Sources

- [Primly: Uber SRE loop breakdown](https://primly.io/c/uber/thread/primly-human-uber-sre-loop-breakdown-0) (Jul 2026; author not identifiable)
- [Jointaro: SRE, San Francisco](https://www.jointaro.com/interviews/companies/uber/experiences/site-reliability-engineer-san-francisco-ca-may-1-2017-no-offer-neutral-9d1c86c7/) (May 2017)
- [Jointaro: Staff SRE, Chicago](https://www.jointaro.com/interviews/companies/uber/experiences/staff-site-reliability-engineer-chicago-il-july-24-2024-no-offer-positive-e121dccb/) (Jul 2024)
