# Design round (NALSD and infrastructure design)

## Three kinds of design round

| Kind | Who asks it | What good looks like |
|---|---|---|
| **NALSD** (numbered) | Google; similar prompts at Meta PE and LinkedIn | real numbers for QPS, storage, bandwidth, machines; failure domains |
| **Infrastructure / reliability design** | most SRE loops | queues, retries, idempotency, failover, observability, rollout |
| **Product-style system design** | SWE-leaning loops, some DevOps loops | APIs, data model, scaling; less about operations |

Prepare the first two by default. Prepare the third if the recruiter says so.

## Prompts from candidate reports

- Join logs written in several datacenters (Google, [Prepfully](https://prepfully.com/interview-guides/google-site-reliability-engineer)).
- Distribute a file to a very large number of nodes at minimal cost (Meta PE, [r/leetcode](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/)); move a file to 10,000 servers (LinkedIn).
- Monitor a three-tier application (LinkedIn).
- Webhook delivery with retries, backoff, dedupe and signatures (Stripe SWE, [r/InterviewCoderHQ](https://www.reddit.com/r/InterviewCoderHQ/comments/1r0hr05/stripe_swe_interview_experience_fulltime_onsite/)).
- Surge pricing, consistency vs latency (Uber, [Primly](https://primly.io/c/uber/thread/primly-human-uber-sre-loop-breakdown-0); provenance unclear, see the [Uber page](../../companies/uber.md)).
- A GitHub clone with load balancing and observability (Apple, [Blind](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp), [Jointaro](https://www.jointaro.com/interviews/companies/apple/experiences/sre-engineer-cupertino-ca-october-1-2024-no-offer-neutral-684cc021/)).
- A monitoring and alerting system, self-hosted vs managed (Spotify, [Blind](https://www.teamblind.com/post/how-did-i-do-on-my-spotify-interview-rd4youtk)).
- Deploy a web app to 50 servers (Visa, [Glassdoor](https://www.glassdoor.ie/Interview/Visa-Inc-Site-Reliability-Engineer-Interview-Questions-EI_IE3035.0,8_KO9,34.htm)).
- A distributed logging system; a notification system (Goldman Sachs DevOps, [report](https://experiences.toptechtransition.com/e/goldman-sachs-devops-interview-c7acbc)).

## Structure for 45-60 minutes

| Minutes | Do |
|---|---|
| 0-5 | Requirements and numbers. Write them down. |
| 5-15 | Simple design that works. |
| 15-30 | Scale it and size it. Show the arithmetic. |
| 30-40 | Failures: host, zone, region, dependency slow. |
| 40-50 | Operations: SLIs, alerts, rollout, capacity. |
| 50-60 | Their follow-ups, usually "now 10x the load" or "now a region is gone". |

Worked examples: [nalsd-walkthroughs.md](../nalsd-walkthroughs.md). Theory: [Stage 3 NALSD](../../stages/stage-3-distributed-systems/nalsd.md).
