# Coinbase

**Evidence:** moderate (official guide is for all engineering roles, not SRE) · **Last checked:** 5 Dec 2026 · **Titles:** SRE/DevOps Engineer, Site Reliability Engineer (Compute Platform and others)

> **Confirm the loop with your recruiter.** Coinbase publishes how it interviews engineers in general. SRE-specific first-hand detail is still sparse.

## Round by round

**Coinbase's own guide ([How Coinbase interviews for engineering roles](https://www.coinbase.com/blog/how-coinbase-interviews-for-engineering-roles), Sep 2021).** It covers engineering roles in general. The stages are "typically but not always":

1. A chat with HR about the role.
2. One 60-minute pair programming problem.
3. One or two 60-minute engineering manager interviews.
4. One or two 60- or 90-minute pair programming interviews.
5. One or two 60-minute system design interviews.

The post says most unsuccessful candidates fail on pair programming, and that it isn't looking for "a minimal Leetcode-style optimal solution" but for production-grade code: readable, idiomatic, maintainable, and debugged with a method rather than by changing random lines. Problems are designed to run longer than the time you have, so not finishing isn't automatically a fail. Everything is assessed against Coinbase's cultural tenets, which the post lists.

**SRE, IC4, May 2026 ([fortyrows](https://fortyrows.com/p/451/coinbase-sre-loop-withdrew-before-the-final)):** a candidate with 3 years of SRE experience lists a coding phone screen, a system design round and a domain knowledge round, then withdrew before the final round. There's no detail beyond the round names, but the shape matches the official guide with an SRE domain round added.

**First-hand (SRE/DevOps, US, Apr 2025, [Jointaro](https://www.jointaro.com/interviews/companies/coinbase/experiences/sredevops-engineer-united-states-april-1-2025-no-offer-negative-685a4fb0/)):**

1. Recruiter call.
2. A 15-minute **CCAT** cognitive and personality test. The candidate felt unprepared for the format and was rejected after it.

**Reconstructed, not first-hand:** [DevOps Network](https://devopsnetwork.in/interview-experiences/coinbase/coinbase-site-reliability-engineer-apr-2026-mt9sbcz6-0oex) has an "Apr 2026" SRE write-up (recruiter → 60-minute per-tenant token-bucket rate limiter → design noisy-neighbour isolation on a shared Kubernetes platform → behavioural). The page itself says it's a reconstruction from job descriptions and public guides. Use it for topic ideas only.

## What's unknown

What the SRE domain knowledge round covers, whether there's a live troubleshooting round, and how often the CCAT test is used. The official guide is from 2021.

## Prep tips

- Practise pair programming out loud, in your own editor and tooling. That's where the official guide says most people fail.
- Practise a CCAT-style timed aptitude test before the screen in case you get one; for one candidate it was a gate.
- Kubernetes multi-tenancy (quotas, limits, priority, isolation) and a [rate limiter](../interview/nalsd-walkthroughs.md#4-rate-limiter-one-host-then-distributed) are reasonable bets given the platform job descriptions, but they're guesses.

## Sources

- [Coinbase: How Coinbase interviews for engineering roles](https://www.coinbase.com/blog/how-coinbase-interviews-for-engineering-roles) (official, Sep 2021, all engineering roles)
- [fortyrows: Coinbase SRE process](https://fortyrows.com/p/451/coinbase-sre-loop-withdrew-before-the-final) (IC4, May 2026, round names only)
- [Jointaro: SRE/DevOps, US](https://www.jointaro.com/interviews/companies/coinbase/experiences/sredevops-engineer-united-states-april-1-2025-no-offer-negative-685a4fb0/) (Apr 2025)
- [DevOps Network: Coinbase SRE](https://devopsnetwork.in/interview-experiences/coinbase/coinbase-site-reliability-engineer-apr-2026-mt9sbcz6-0oex) (reconstruction)

If you've interviewed here, a [PR](../CONTRIBUTING.md) would help a lot.
