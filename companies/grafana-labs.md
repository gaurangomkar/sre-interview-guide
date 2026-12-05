# Grafana Labs

**Evidence:** thin · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer

> **Confirm the loop with your recruiter.**

## What's known

**SRE, 2023, via referral ([Jointaro](https://www.jointaro.com/interviews/companies/grafana-labs/experiences/sre-june-5-2023-no-offer-negative-e8324f19/)):**

1. HR call.
2. Hiring manager.
3. Take-home: develop a small app.
4. Technical interview with the team.

The candidate said you need Kubernetes and Prometheus experience. They passed, but the role closed and they were asked to start again for another team.

[Dataford](https://dataford.io/interview-guides/grafana-labs/site-reliability-engineer) (updated Nov 2026) describes the same four stages and lists Kubernetes troubleshooting and Prometheus-at-scale questions, but it also leans on software engineer reports for the same company.

**Official guide for backend engineers ([Grafana Labs blog](https://grafana.com/blog/inside-grafana-labs-hiring-process-for-backend-engineers/), Aug 2023).** Written by a Grafana Labs tech recruiter, for backend and distributed systems engineers, not SRE. After a recruiter call:

1. **Hiring manager interview** (45 minutes).
2. **Coding exercise** (60 minutes) with two engineers. It's collaborative; the post says the code itself "isn't the pass criteria", the way you think and communicate is. The exercise is based on a real problem the team has had.
3. **Non-abstract system design** (60 minutes) with two engineers. The post names Google's NALSD directly: a deliberately vague system, and you reason about how it might be built. It says they care more about the process than the answer.
4. **Reflection and offer.**

That's a different shape from the 2023 SRE report, which had a take-home instead of a live coding exercise. It may differ by team, or have changed. Ask.

## What's unknown

What the take-home involves in detail now, how the deep dive is scored, and whether there's a separate Linux or design round. One first-hand report from 2023 isn't enough to call this a verified loop.

## Prep tips

- Prometheus internals and PromQL ([observability](../stages/stage-2-reliability-operations/observability.md)), Kubernetes, IaC.
- For the take-home: clean, tested code with a README explaining your choices. Expect to defend it.
- If you get the NALSD round instead, the [walkthroughs](../interview/nalsd-walkthroughs.md) are the right practice. Number 6 is a metrics pipeline, which is close to Grafana's own products.

## Sources

- [Jointaro: Grafana Labs SRE](https://www.jointaro.com/interviews/companies/grafana-labs/experiences/sre-june-5-2023-no-offer-negative-e8324f19/) (2023)
- [Grafana Labs: hiring process for backend engineers](https://grafana.com/blog/inside-grafana-labs-hiring-process-for-backend-engineers/) (official, Aug 2023, backend roles)
- [Dataford: Grafana Labs SRE](https://dataford.io/interview-guides/grafana-labs/site-reliability-engineer) (secondary)
