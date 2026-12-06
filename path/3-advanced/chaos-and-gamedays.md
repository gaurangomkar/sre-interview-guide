# Chaos engineering and game days

> **Staff depth:** for what happens underneath and staff-level interview questions, see [chaos engineering at scale](../4-staff/chaos-engineering.md).

## What to understand

- Chaos engineering is running **experiments**, not breaking things for fun. Each experiment has:
  - a steady-state hypothesis ("checkout SLI stays above 99.9% if one zone loses its database replica"),
  - a small blast radius to start with,
  - an abort condition and a tested rollback,
  - someone watching.
- **Game days** are rehearsed incidents with people: practise the response, the comms, the runbooks.
- Start in staging, move to production only when the system and the team are ready, and get agreement from the teams affected.
- Common experiments: kill an instance, kill a zone's worth of instances, add latency to a dependency, fill a disk, expire a certificate, fail over the database.
- Some teams use STPA (system-theoretic process analysis) to find hazards in control loops before they become incidents; worth knowing exists if you're going for staff roles.

## Lab

Design and run one experiment against your local setup: inject 500 ms of latency on the database calls (with `tc netem` or a proxy like Toxiproxy). Write the hypothesis, the abort condition, what you saw, and what you changed.

## Self-check questions

1. What makes a chaos experiment safe to run in production? `hard`

   <details>
   <summary>Answer</summary>

   A clear hypothesis about steady state and what should happen; a small blast radius you can widen gradually; abort conditions tied to SLO metrics, plus a tested way to stop the experiment instantly; good observability so you can see the effect; people watching and on-call aware; running it during business hours; and having done it in staging first. Don't run it during an incident or while the error budget is exhausted.

   </details>

2. Game day vs chaos experiment? `hard`

   <details>
   <summary>Answer</summary>

   A chaos experiment is a specific, controlled test of a hypothesis about the system ("if one AZ's instances die, latency stays under SLO"), often automated and repeatable. A game day is a planned exercise for people as well as systems: a team works through a simulated incident to practise detection, response, communication and runbooks. Game days often include chaos experiments.

   </details>

3. What would you test first on a new service, and why? `hard`

   <details>
   <summary>Answer</summary>

   The failures most likely to happen, with the biggest impact: losing one instance or pod (does traffic shift and does it recover?), a dependency getting slow rather than down (do timeouts and circuit breakers work?), and a restart under load. These test basic assumptions cheaply. If they fail, there's no point testing region failover yet.

   </details>

## Links

- [Principles of Chaos Engineering](https://principlesofchaos.org/).
- [SRE book: testing for reliability](https://sre.google/sre-book/testing-reliability/).
