# Tier 3: Advanced and staff

Two things happen here. First, design: how systems fail when there's more than one machine, and how to design them with numbers instead of boxes and arrows (Google calls this NALSD, non-abstract large system design). Second, the questions shift from "fix this" to "what should we do about this, and how do we get other teams to do it". A lot of this tier is writing and judgement.

Not every loop has a design round, so check the [company pages](../../companies/README.md). One r/sre commenter who interviewed at eight companies in 2026 said only three of them did system design and the rest were mostly LeetCode ([r/sre, Apr 2026](https://www.reddit.com/r/sre/comments/1shvm3a/lc_grind_or_advanced_k8s_to_cry_alone/)). At senior and staff level, though, design and behavioural rounds tend to decide the level you're offered.

**Time:** about 12 weeks part-time, and you'll keep coming back to it.

Next, if you're aiming for staff roles: the [staff depth tier](../4-staff/README.md) covers the internals behind these pages, and [the staff SRE loop](../../interview/staff-loop.md) covers what staff interviews test.

## Learning goals

- Reason about retries, timeouts, backpressure, idempotency, replication, consistency, load balancing and cascading failure.
- Size a design with real numbers: QPS, storage, bandwidth, machine counts.
- Adapt a design when the load goes up 10-100x or a region goes away.
- Set a reliability strategy: what to measure, what target, what happens when the budget is spent.
- Plan capacity over a business cycle.
- Run chaos experiments or game days with clear rules.
- Measure and cut toil.
- Explain how SRE engages with product teams, lead an incident, and influence without authority.
- Talk about AI in operations with guardrails, not hype.

## Reading list

Design:

| Page | What's in it |
|---|---|
| [Distributed systems](distributed-systems.md) | timeouts, retries, idempotency, queues, consistency, overload |
| [NALSD](nalsd.md) | Google's non-abstract design method, back-of-envelope numbers |
| [Postmortems to study](postmortems-to-study.md) | public incident write-ups as case studies |
| [Outage index](../../interview/outage-index.md) | the same outages and more, grouped by what went wrong |

Strategy and leadership:

| Page | What's in it |
|---|---|
| [Reliability strategy](reliability-strategy.md) | error-budget policy, composite availability, risk |
| [Capacity planning](capacity-planning.md) | forecasting, headroom, peaks, load testing |
| [Chaos and game days](chaos-and-gamedays.md) | experiments with a hypothesis and a rollback |
| [Toil and automation](toil-and-automation.md) | what toil is, measuring it, what to automate first |
| [Service mesh and platform engineering](service-mesh-and-platform-engineering.md) | mTLS, sidecar vs ambient vs eBPF meshes, Envoy response flags; golden paths, platform as a product |
| [Team practices](team-practices.md) | engagement models, production meetings, platform vs embedded |
| [Leadership and behavioural](leadership-and-behavioural.md) | leading incidents, influence, saying no, what senior behavioural rounds listen for |
| [AI in operations](ai-ops.md) | autonomy levels, guardrails, observing LLM systems |

Interview practice for this tier: [NALSD walkthroughs](../../interview/nalsd-walkthroughs.md), the [design round](../../interview/rounds/design.md), the [behavioural round](../../interview/rounds/behavioural.md) and the [STAR bank](../../interview/star-bank.md).

Outside reading: the rest of the [SRE Workbook](https://sre.google/workbook/table-of-contents/) (chapter 12 is NALSD), [Building Secure and Reliable Systems](https://sre.google/books/) (free from sre.google), the [System Design Primer](https://github.com/donnemartin/system-design-primer), and [danluu/post-mortems](https://github.com/danluu/post-mortems).

## Labs

1. Add retries with exponential backoff and jitter to your app's calls to its database or a dependency. Then remove the jitter and the backoff, make the dependency slow, and watch a retry storm. Put them back.
2. Add an idempotency key to a "create" endpoint so a retried request doesn't create two records.
3. Work three NALSD problems on paper: log join across datacenters, distributing a file to many nodes cheaply, webhook delivery. Use the [walkthroughs](../../interview/nalsd-walkthroughs.md) to check yourself afterwards, not before.
4. Read and write a short review of two public postmortems.
5. Write an error-budget policy for your sample service.
6. Write a one-page capacity plan for it, with a forecast and headroom.
7. Design a chaos experiment with a hypothesis, blast radius and abort condition. Run it locally; [lab 06](../../labs/06-bad-deploy-rollback/) or [lab 03](../../labs/03-memory-leak-oomkill/) make good targets.
8. Automate one toilsome task you found during intermediate-tier on-call.
9. Write a one-page "safe autonomy" note for an auto-rollback bot.
10. Be incident commander for a game day while someone else debugs (see [leadership and behavioural](leadership-and-behavioural.md)).

## Self-checks

- One timed NALSD walkthrough (45-60 minutes) out loud, with machine counts, bottlenecks, and a story for what happens when a region fails.

  <details>
  <summary>What good looks like</summary>

  You clarify requirements and scale before drawing anything, write the numbers down (QPS, bytes per request, storage per day, bandwidth), and turn them into machine counts with headroom. You name the bottleneck, then improve the design and recount. You say how you'd monitor it (SLIs), how it degrades under overload, and what happens when a zone or region fails. The [walkthroughs](../../interview/nalsd-walkthroughs.md) show the shape.

  </details>

- Explain how a retry storm turns a small outage into a big one, and three things that stop it.

  <details>
  <summary>What good looks like</summary>

  When a dependency slows down, every client retries, so the load on it multiplies just when it has least capacity; retries at each layer of a deep call chain multiply again. Fixes: exponential backoff with jitter, a retry budget (for example, retries capped at 10% of requests), deadlines propagated down the call chain, circuit breakers, and load shedding on the server side. See [distributed systems](distributed-systems.md).

  </details>

- Review a system the way a staff SRE would: SLO health, top three risks, capacity, toil, and a 90-day reliability plan, on two pages. If you have a real system at work, use that.

  <details>
  <summary>What good looks like</summary>

  Two pages someone senior could act on. SLOs with current budget status and whether they match what users care about. Three risks ranked by likelihood and impact, each with an owner and a fix. A capacity forecast with the date you run out. Toil measured in hours. A 90-day plan where every item ties back to one of those, with a measure of success.

  </details>

- Tell a story about getting another team to change their plans for reliability reasons, and answer three follow-ups about it.

  <details>
  <summary>What good looks like</summary>

  Clear stakes, data you used, what you personally did, what the other team cared about and how you met them part way, and what changed afterwards. You can say what you'd do differently. See [leadership and behavioural](leadership-and-behavioural.md) and the [STAR bank](../../interview/star-bank.md).

  </details>

## You're ready for senior and staff loops when

- You can run a NALSD problem end to end in 45 minutes with numbers, and change the design when the interviewer changes the load.
- You can explain an error-budget policy and defend it to a sceptical product manager.
- You have eight STAR stories written down, including at least two about influence and one about being wrong, and you've practised them out loud with follow-ups.
- You've written a capacity plan, a chaos experiment and a reliability review for a real or sample system.
- You've done at least two full [mock interviews](../../interview/mocks.md).
