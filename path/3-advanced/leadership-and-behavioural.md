# Leadership and behavioural

At senior and staff level, the behavioural rounds carry real weight. Interviewers want to know how you behave when you're the most experienced person in the incident channel, how you get other teams to change course, and how you decide what not to do. This page covers the leadership side. The [behavioural round](../../interview/rounds/behavioural.md) page covers formats by company, and the [STAR bank](../../interview/star-bank.md) helps you write the stories.

## What to understand

### Leading an incident

- The incident commander coordinates and doesn't debug. They assign an operations lead and a comms lead, keep a running log, and decide when to escalate. The SRE book's [managing incidents](https://sre.google/sre-book/managing-incidents/) chapter describes the roles; PagerDuty's [incident response docs](https://response.pagerduty.com/) are a practical, public version.
- Mitigate first. Rolling back while you still don't know the cause is normal and often right.
- Hand over cleanly when you're tired. Say out loud who has command now.
- Afterwards, run a blameless postmortem and make sure the action items have owners and dates ([postmortem culture](https://sre.google/sre-book/postmortem-culture/)).

### Influence without authority

- Most of what an SRE wants done lives in someone else's backlog. Data moves people: SLO burn, page counts, hours of toil, cost.
- Error budgets turn "reliability vs features" into an agreed rule, decided before anyone is angry. See [reliability strategy](reliability-strategy.md).
- Write things down. A two-page proposal with the problem, the options and a recommendation gets further than a meeting.
- Know when to escalate, and do it openly, not around people.

### Saying no

- Saying no to a launch, to an automation project, or to taking on a service's pager is part of the job. Say why, offer what would turn it into a yes, and agree a date to look again.
- The SRE book's [communication and collaboration](https://sre.google/sre-book/communication-and-collaboration/) chapter has examples of SRE teams working across org boundaries.

### Growing other people

- Mentoring, reviewing designs and postmortems, running game days and making on-call bearable for new people.
- Staff-level work is often less code and more leverage. Will Larson's [staff archetypes](https://staffeng.com/guides/staff-archetypes/) (tech lead, architect, solver, right hand) are a useful way to say which kind of staff engineer you are.

### Team health

- Watch on-call load: pages per shift, after-hours pages, time spent on toil. The SRE book's [being on call](https://sre.google/sre-book/being-on-call/) chapter sets out the limits Google aims for.
- Know how SRE teams start, grow and split. The Workbook's [team lifecycles](https://sre.google/workbook/team-lifecycles/) chapter covers it.

## What interviewers listen for

- **Scope:** did your work change one service, one team, or the whole org?
- **"I" versus "we":** they need to know what you did.
- **Trade-offs:** what you chose not to do, and why.
- **Follow-through:** did the action items ship? What changed six months later?
- **Self-awareness:** what you'd do differently. Have this ready; it's almost always asked.

## Labs

1. Write the eight stories in the [STAR bank](../../interview/star-bank.md). For each, write down the two follow-up questions you least want to hear, and answer them.
2. Act as incident commander in a game day using one of the [labs](../../labs/README.md). Someone else breaks it, a third person debugs, you coordinate and post updates every ten minutes.
3. Write a one-page proposal asking a (real or imaginary) product team to adopt an SLO and an error-budget policy. Get someone to argue against it.
4. Review a public postmortem from [postmortems to study](postmortems-to-study.md) as if you were the senior reviewer. Which action items would you push back on?

## Self-check questions

1. You're the most senior person in a Sev1 and two engineers are arguing about the cause. What do you do? `hard`

   <details>
   <summary>Answer</summary>

   Make sure someone is incident commander. If it's you, stop the debate turning into the whole incident: ask what mitigation is available now (roll back, fail over, shed load) and do that while the cause is still unknown. Give each theory a small, time-boxed check with an owner. Keep comms going on a fixed schedule. The cause can wait for the postmortem; users can't.

   </details>

2. A product team keeps missing its SLO and won't prioritise the fixes. How do you handle it? `hard`

   <details>
   <summary>Answer</summary>

   Start with the data: budget burned, incidents, pages, user impact. Check there's an agreed error-budget policy. If there is, apply it (for example, a feature freeze until the budget recovers) with leadership support agreed in advance. If there isn't, getting one agreed is the real work. Offer help with the fixes rather than only blocking. The last resort, which only works if it was agreed up front, is handing the pager back to the product team.

   </details>

3. Tell me about a time you were wrong. What makes a good answer at senior level? `hard`

   <details>
   <summary>Answer</summary>

   A real mistake with real impact, owned without excuses, plus what you changed afterwards so the same mistake is harder for anyone to make again: a check, a guardrail, a process change. Weak answers pick a fake weakness or blame the system without saying what part was yours. Strong ones are specific and show you went past fixing it for yourself to fixing it for the team.

   </details>

4. How do you know a staff-level project was worth it? `hard`

   <details>
   <summary>Answer</summary>

   You set a measurable goal before starting (pages per week, deploy lead time, hours of toil, cost, an SLO) and checked it after. You can also point to adoption: other teams use what you built without being made to. If you can't name either, the honest answer is that you don't know yet, and what you'd measure.

   </details>

## Links

- [Behavioural round by company](../../interview/rounds/behavioural.md)
- [Team practices](team-practices.md)
- [StaffEng](https://staffeng.com/book), Will Larson's guide to staff-plus roles
