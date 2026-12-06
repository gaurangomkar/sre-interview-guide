# The staff SRE loop

A staff SRE loop uses the same round names as a senior loop (coding, troubleshooting, design, behavioural), but it's measuring something different. A senior SRE solves the problem in front of them. A staff SRE decides which problems matter across several teams, gets people who don't report to them to fix them, and leaves systems and people better than they found them. This page covers what's actually been reported from staff loops, what the rounds are looking for, and worked example answers.

There are few public first-hand reports of staff SRE loops. Everything below is cited; where I'm giving advice rather than reporting, it says so.

## What's been reported

| Source | Role | What happened |
| ------ | ---- | ------------- |
| [Jointaro, Feb 2025](https://www.jointaro.com/interviews/companies/sumo-logic/experiences/staff-sre-bengaluru-karnataka-february-21-2025-accepted-offer-positive-d2c123b8/) | Sumo Logic Staff SRE, Bengaluru (offer) | Six interviews: screening, coding, troubleshooting, team fit, director, VP. Troubleshooting was "constant ... 'that didn't work what next'". Questions included "Why do I hire you?" and reversing a binary search tree. |
| [Jointaro, Oct 2025](https://www.jointaro.com/interviews/companies/deepl/experiences/staff-site-reliability-engineer-october-29-2025-no-offer-negative-6728d0c9/) | DeepL Staff SRE (no offer) | HR screen; a one-hour manager and senior IC round with deep Kubernetes and behavioural questions ("What happens when you create a Kubernetes deployment?"); a take-home presentation designing SLIs, SLOs and observability for a video translation service; then a whiteboard system design implementing that solution. The stated rejection reason was that "insufficient time was taken to clarify the requirements and scope of the task before diving into a solution". The candidate strongly disputes this and says they spent about a third of the whiteboard on requirements. |
| [Jointaro, Jul 2024](https://www.jointaro.com/interviews/companies/uber/experiences/staff-site-reliability-engineer-chicago-il-july-24-2024-no-offer-positive-e121dccb/) | Uber Staff SRE, Chicago (no offer) | "Multiple coding challenges as well as people interviews", in Python. No more detail. |
| [r/ExperiencedDevs 1jrbuvi](https://www.reddit.com/r/ExperiencedDevs/comments/1jrbuvi/), comment by u/maybe_madison (Apr 2025) | Senior/staff SRE roles at "big tech" type companies | Most loops had one or two LeetCode-style questions, never harder than medium and mostly easy, apparently to confirm the candidate can write basic code. System design and behavioural/experience rounds "seemed to have a lot more weight". (Read via search snippets.) |
| [r/ExperiencedDevs 1axr2hp](https://www.reddit.com/r/ExperiencedDevs/comments/1axr2hp/) (Feb 2024) | Staff engineers generally, not SRE-specific | Several staff candidates describe extra panels (another system design round, a leadership round) added to the standard loop, sometimes replacing a coding round; one describes practical rounds instead (build a chat server, review a PR, act as on-call after a page). (Read via search snippets.) |

What these have in common:

- **Coding doesn't go away**, but it's usually a bar to clear rather than the deciding round.
- **Troubleshooting goes deeper.** "That didn't work, what next?" is testing whether you have a method or a list of commands.
- **More senior interviewers:** director and VP rounds at Sumo Logic; a manager plus senior IC at DeepL.
- **Presentations and written work** appear. DeepL sent a problem in advance and asked for a presentation.
- **Scoping is judged explicitly.** Whatever you think of the DeepL feedback, it shows interviewers are watching how you handle requirements before you design.

## What staff loops are looking for

Will Larson's [guide to staff-plus interview processes](https://staffeng.com/guides/staff-plus-interview-process/) is written for people designing these loops, which makes it useful for candidates. The signals it recommends testing:

- **Self-awareness:** accountable for mistakes, grown in areas where they were weaker.
- **Judgment:** seeing around corners, handling broad ambiguous problems, mediating trade-off arguments, derisking difficult execution.
- **Collaboration:** working well with less experienced and more experienced people, managers, other functions and executives.
- **Communication:** listening, explaining clearly, writing in the formats the company uses.
- **Development:** growing others, and leaving systems and processes cleaner.

Formats it suggests: a 20–30 minute structured presentation, code review, architecture that evolves with changing requirements, subject-matter depth (for backend engineers, debugging a broken system), and a mentorship panel. The same author's [guide for candidates](https://staffeng.com/guides/interviewing-staff-plus-roles/) says to ask what each interview evaluates, whether any need preparation, and who the interviewers are, and notes that a loop with no deep-dive into past work and no presentation makes it hard to show staff-level expertise.

Staff roles also come in different shapes. Larson's [archetypes](https://staffeng.com/guides/staff-archetypes/) are Tech Lead, Architect, Solver and Right Hand. Many staff SREs are Solvers (going from hotspot to hotspot) or Architects (owning reliability direction for an area). Ask which one the role is, because it changes what the loop rewards.

## Round by round, at staff level

These are my recommendations, built on the reports and guides above, not reports themselves.

| Round | Senior answer | Staff answer adds |
| ----- | ------------- | ----------------- |
| Coding | Working, tested code | Clean structure, error handling and an explanation of how it runs in production (rate limits, retries, observability) |
| Troubleshooting | A method and the right commands | Hypotheses ranked by likelihood and cost to test, mitigation before root cause, knowing when to escalate and who to pull in, and the follow-up that prevents the class of problem |
| Design / NALSD | A design that works with numbers | Scoping and requirements, failure domains, overload behaviour, migration from today's system, cost, and what you'd *not* build. See [staff-level NALSD](../path/4-staff/distributed-systems-at-scale.md#staff-level-nalsd) |
| Deep dive on past work | What you built | Why that problem, how you got it prioritised, who disagreed, what you'd do differently, and what happened after you left the project |
| Behavioural / leadership | Ownership of your own work | Influence across teams without authority, handling disagreement with senior people, growing others, and saying no |
| Presentation | (rare at senior) | A clear story for a mixed audience: problem, options, recommendation, risks, and answering hard questions without getting defensive |

Depth matters too. Expect interviewers to keep asking "why?" until you reach the internals. The [staff tier](../path/4-staff/README.md) covers the Linux, networking and Kubernetes depth that "what happens when you create a Kubernetes deployment?" can lead to.

## Worked examples

These are example answers I've written to show the level of detail and the shape. They aren't from any interviewer's rubric. Use your own stories.

1. "Tell me about the most impactful reliability work you led across teams."

   <details>
   <summary>Example answer</summary>

   **Situation:** "Our 40 services each did their own retries. In 6 months we had three incidents where a dependency blip turned into a full outage because of retry storms. Each postmortem had a local fix, and the pattern kept coming back."

   **What I did:** "I pulled the three postmortems together and wrote a two-page doc: the common cause, the cost (hours of downtime, customer credits), and a proposal for a shared client library with retry budgets, jittered backoff and deadline propagation. The hardest part was the two teams with the highest traffic, who'd built their own. I met their leads separately, asked what their library did that ours didn't, and added those features. I got the VP to make it a quarterly goal, but only after the two teams agreed, so it didn't land as a mandate. I paired with one engineer per team for the first migration and wrote a migration guide from that."

   **Result:** "Thirty-five services migrated in two quarters. We had one dependency outage since, and it stayed contained to the one service. Two of the engineers I paired with now own the library."

   **What I'd do differently:** "I'd have started measuring retry amplification on a dashboard before the proposal. It would have made the argument in one chart."

   Why it works at staff level: it shows spotting a pattern across teams, writing to persuade, handling resistance, getting sponsorship, measurable results, and growing other people.

   </details>

2. "Your org has a 99.95% availability target and missed it three quarters in a row. You're the new staff SRE. What do you do in your first 90 days?"

   <details>
   <summary>Example answer</summary>

   "First, find out whether the target, the measurement or the system is the problem. In weeks 1–3 I'd read the last year of postmortems and categorise causes: changes, capacity, dependencies, and so on. I'd check how availability is measured (does it match what users feel?) and talk to the team leads and the product owner about what they think is going wrong. I'd expect a few causes to account for most of the missed budget.

   By week 6 I'd write a short strategy: the top two or three causes with evidence, what I propose for each, what we'll stop doing to make room, and how we'll know it's working. For example, if most incidents come from changes, that means staged rollouts and automatic rollback for the riskiest services. I'd review it with each lead before it goes wider, so nobody is surprised.

   By day 90: one fix shipped and measured, an error budget policy agreed with product (what happens when we burn it), and a monthly reliability review. And if the honest answer is that 99.95% isn't worth what it costs for some services, I'd make that case with numbers rather than keep missing it."

   </details>

3. "A principal engineer on another team insists on a design you think will cause outages. How do you handle it?"

   <details>
   <summary>Example answer</summary>

   "I'd make sure I understand their design and constraints first: ask them to walk me through it, and say back what I heard. Often there's a constraint I didn't know about. If I still think it's risky, I'd write down the specific failure scenario with numbers (for example, 'when the cache cluster restarts, the database gets 10x its tested load') and propose a test, like a load test or a game day, rather than arguing opinions. If we still disagree, I'd agree with them on who decides and escalate together, presenting both options fairly. Once it's decided, I support the decision and help make it work, and we agree in advance on the signal that would make us revisit it."

   </details>

4. "Walk me through a time you were wrong about something important."

   <details>
   <summary>Example answer</summary>

   "I pushed for moving our service discovery to a single shared consensus cluster to cut operational load. I was confident and got it approved. Six months later, a client bug in one team's service created a watch storm that slowed the cluster for everyone, and we had a two-hour multi-team outage. I'd underweighted blast radius against operational simplicity. I wrote the postmortem myself, named my decision as a contributing factor, and led the work to split the cluster by failure domain and add per-client limits. Since then I've written the failure-isolation section first in my design docs, and I ask reviewers specifically to attack it."

   Why it works: a real mistake with real impact, owned plainly, with a concrete change in behaviour. Interviewers look for self-awareness here, and a fake weakness reads badly.

   </details>

5. "Prepare a 20-minute presentation: design SLIs and SLOs for a service we'll describe." (This mirrors the format reported in the DeepL loop.)

   <details>
   <summary>Example structure</summary>

   1. **Users and journeys** (3 minutes): who uses it, the two or three journeys that matter most, and what "working" means to them.
   2. **SLIs** (5 minutes): for each journey, what you measure, where (client, load balancer, server) and why. Include what you deliberately left out.
   3. **SLO targets** (4 minutes): how you'd pick them (current performance, user expectations, cost of the next nine), with example numbers and their error budgets.
   4. **Alerting and reporting** (4 minutes): multi-window burn-rate alerts, who gets paged, and a weekly report.
   5. **Policy** (2 minutes): what happens when the budget runs out and who agreed to it.
   6. **Risks and open questions** (2 minutes): what you don't know and how you'd find out.

   Leave time for questions; the discussion is often worth more than the slides. The [observability at scale](../path/4-staff/observability-at-scale.md) page has a worked answer for a long-running pipeline.

   </details>

6. "How do you decide what *not* to work on?"

   <details>
   <summary>Example answer</summary>

   "I keep a short list of the org's top reliability risks, ranked by likely impact and how much it costs to fix. Requests get compared against that list. If something isn't on it and isn't an emergency, I say so and suggest who else might help, or what would need to change for it to matter. I also try to avoid work that's visible but low-impact; it's easy to fill a week with reviews and small fixes and make no difference to the top risk. And I check the list with my manager every month, because if we disagree on priorities, that's the conversation to have, not a fight over each request."

   </details>

## Preparing

- **Write your stories down.** Five to eight cross-team stories, each with numbers, the disagreement, what you'd change and what happened afterwards. Use the [STAR bank](star-bank.md) format.
- **Prepare a deep dive** on one system or programme you led, with a diagram you can draw from memory.
- **Practise a presentation** to a friend who interrupts you.
- **Do the depth:** pick the [staff tier](../path/4-staff/README.md) pages for your target role and work through the interview questions out loud.
- **Keep coding warm:** one or two medium problems a week and practical scripts. The reports say it's usually a bar, but it still has to be cleared.
- **Ask the recruiter** the three questions from the StaffEng guide: what each interview evaluates, whether any need preparation, and who the interviewers are.

## Links

- Reports: [Sumo Logic Staff SRE](https://www.jointaro.com/interviews/companies/sumo-logic/experiences/staff-sre-bengaluru-karnataka-february-21-2025-accepted-offer-positive-d2c123b8/), [DeepL Staff SRE](https://www.jointaro.com/interviews/companies/deepl/experiences/staff-site-reliability-engineer-october-29-2025-no-offer-negative-6728d0c9/), [Uber Staff SRE](https://www.jointaro.com/interviews/companies/uber/experiences/staff-site-reliability-engineer-chicago-il-july-24-2024-no-offer-positive-e121dccb/), [r/ExperiencedDevs 1jrbuvi](https://www.reddit.com/r/ExperiencedDevs/comments/1jrbuvi/), [r/ExperiencedDevs 1axr2hp](https://www.reddit.com/r/ExperiencedDevs/comments/1axr2hp/)
- StaffEng: [staff-plus interview processes](https://staffeng.com/guides/staff-plus-interview-process/), [interviewing for staff-plus roles](https://staffeng.com/guides/interviewing-staff-plus-roles/), [archetypes](https://staffeng.com/guides/staff-archetypes/), [work on what matters](https://staffeng.com/guides/work-on-what-matters/), [engineering strategy](https://staffeng.com/guides/engineering-strategy/)
