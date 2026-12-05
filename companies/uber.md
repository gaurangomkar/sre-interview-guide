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

Other write-ups mention CodeSignal, a harder "machine coding" round and a bar-raiser; at least one of those is a reconstruction.

## What's tested

Coding plus real incident command, design opinions with reasons, ownership stories that survive follow-ups.

## Prep tips

- [Rate limiter walkthrough](../interview/nalsd-walkthroughs.md#4-rate-limiter-one-host-then-distributed) and sliding-window problems.
- [Scenario 17](../interview/troubleshooting-scenarios.md#17-three-regions-returning-500s-and-dashboards-are-lagging).
- Ownership stories with at least three layers of "why" and "what then".

## Sources

- [Primly: Uber SRE loop breakdown](https://primly.io/c/uber/thread/primly-human-uber-sre-loop-breakdown-0) (Jul 2026; author not identifiable)
- [Jointaro: Staff SRE, Chicago](https://www.jointaro.com/interviews/companies/uber/experiences/staff-site-reliability-engineer-chicago-il-july-24-2024-no-offer-positive-e121dccb/) (Jul 2024)
