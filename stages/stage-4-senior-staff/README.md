# Stage 4: Senior and staff topics

At senior and staff level the questions shift from "fix this" to "what should we do about this, and how do we get other teams to do it". This stage is mostly writing and judgement.

**Time:** about 6 weeks part-time, but you'll keep coming back to it.

## Goals

- Set a reliability strategy: what to measure, what target, what happens when the budget is spent.
- Plan capacity over a business cycle.
- Run chaos experiments or game days with clear rules.
- Measure and cut toil.
- Explain how SRE engages with product teams.
- Talk about AI in operations with guardrails, not hype.

## Topics

| Topic | What's in it |
|---|---|
| [Reliability strategy](reliability-strategy.md) | error-budget policy, composite availability, risk |
| [Capacity planning](capacity-planning.md) | forecasting, headroom, peaks, load testing |
| [Chaos and game days](chaos-and-gamedays.md) | experiments with a hypothesis and a rollback |
| [Toil and automation](toil-and-automation.md) | what toil is, measuring it, what to automate first |
| [Team practices](team-practices.md) | engagement models, production meetings, platform vs embedded |
| [AI in operations](ai-ops.md) | autonomy levels, guardrails, observing LLM systems |

## Stage labs

1. Write an error-budget policy for your sample service.
2. Write a one-page capacity plan for it, with a forecast and headroom.
3. Design a chaos experiment with a hypothesis, blast radius and abort condition. Run it locally.
4. Automate one toilsome task you found during Stage 2 on-call.
5. Write a one-page "safe autonomy" note for an auto-rollback bot.

## Self-check

Review a system the way a staff SRE would: SLO health, top three risks, capacity, toil, and a 90-day reliability plan, on two pages. If you have a real system at work, use that.

## Reading

The rest of the [SRE Workbook](https://sre.google/workbook/table-of-contents/), and [Building Secure and Reliable Systems](https://sre.google/books/) (free from sre.google).
