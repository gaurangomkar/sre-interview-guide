# Incidents and on-call

The r/sre FAQ has a line I like: you become an SRE when you start to champion production health, and "being oncall and flailing during some major outages can be a fast track" ([r/sre FAQ](https://www.reddit.com/r/sre/comments/1kqlh9u/faq_how_does_one_become_an_sre/)). If you've never been on call, the game days in this stage are the closest substitute.

## What to understand

### The lifecycle at a glance

```mermaid
flowchart LR
    A[Alert or user report] --> B{Real user impact?}
    B -- no --> T[Tune or delete the alert]
    B -- yes --> C[Declare incident<br>set severity, assign IC]
    C --> D[Mitigate<br>rollback, failover, shed load]
    D --> E{Impact stopped?}
    E -- no --> F[Escalate, try the next mitigation]
    F --> D
    E -- yes --> G[Monitor and resolve]
    G --> H[Blameless postmortem]
    H --> I[Action items with owners]
    I -. guardrails, alerts, tests .-> A
```

Comms run alongside every box from "declare" to "resolve". The dotted line back is the point of the whole thing: each incident should change something so the next one is caught earlier or doesn't happen.

### During an incident

- **Mitigate first, root-cause later.** Roll back, fail over, drain the bad zone, shed load, turn off the feature flag. Users care that it stops, not why yet.
- **Roles** (scale them to the incident):
  - *Incident commander:* runs the response, decides, keeps people on track. Doesn't debug.
  - *Operations/tech lead:* hands on keyboards.
  - *Communications:* updates stakeholders and status page on a fixed cadence.
  - *Scribe:* timeline as it happens.
- **Severity levels** decide who gets pulled in and how often you update. Define them in terms of user impact, not technical cause.
- **Comms:** what's affected, what we're doing, when the next update is. Even "no news, next update in 30 minutes" is an update.
- **Declare early.** It's cheaper to downgrade an incident than to realise an hour in that you should have called one.

### First five minutes of a Sev1

1. Acknowledge. Say you're on it in the incident channel.
2. Scope: who is affected, how many, since when? What changed (deploys, config, traffic, dependencies)?
3. Decide if you need help. If yes, page now, not later.
4. Pick the fastest safe mitigation and do it. If the last deploy lines up with the start, roll it back.
5. Post the first update.

### After the incident

- **Blameless postmortem:** what happened, impact (with numbers), timeline, contributing factors, what went well, what was lucky, action items with owners and dates.
- "Human error" is never the root cause. Ask why the system let the error through.
- Track action items to completion. A postmortem with no shipped follow-ups is theatre.

### Sustainable on-call

- Page budget: if people are paged more than a couple of times a shift, alerts need fixing.
- Every page should have a runbook link.
- Handover notes between shifts.
- Review every page weekly: was it actionable? Should it have been a ticket?

## Labs

1. Write a severity matrix and an incident template for your app.
2. Game day: a friend breaks something (bad deploy, killed database, filled disk, network policy). You get the page, run the incident alone or with them as IC, mitigate, and post updates in a chat channel on a 10-minute cadence.
3. Write the postmortem. Include a real timeline and at least three action items.
4. Write runbooks for your two paging alerts.

## Self-check questions

1. What do you do in the first five minutes of a Sev1?

   <details>
   <summary>Answer</summary>

   Acknowledge, and declare the incident out loud: open the channel, name an incident commander (you, until someone takes it). Establish impact from user-facing signals: what's broken, for whom, since when. Check for an obvious recent change (deploy, config, flag, traffic). Start a timeline. Pull in the people you need. Post a first status update with a time for the next one. If a recent change lines up, roll it back now and keep investigating.

   </details>

2. Why mitigate before you know the root cause?

   <details>
   <summary>Answer</summary>

   Every minute of impact costs users and error budget, and root-causing can take hours. Rolling back, failing over, shedding load or disabling a feature usually stops the damage in minutes and is reversible. You also investigate better once the pressure is off. Preserve evidence before you mitigate if you can (a heap dump, a log snapshot, a quarantined host), but don't let it delay the mitigation much.

   </details>

3. What makes a postmortem blameless? What makes it useless?

   <details>
   <summary>Answer</summary>

   Blameless: it assumes people acted reasonably with the information they had, asks how the system let the mistake happen and what made the wrong action easy, and leaves out names as causes. Useless: no timeline, vague action items ("be more careful", "improve monitoring") with no owner or date, actions nobody tracks to completion, or a document written only to close a ticket. The test is whether the same failure is less likely or less damaging afterwards.

   </details>

4. Your team gets 30 pages a week. What do you do?

   <details>
   <summary>Answer</summary>

   That's about four pages a day, which is too many to handle well (the [Google SRE book](https://sre.google/sre-book/being-on-call/) puts the upper bound at two incidents per 12-hour shift). Get the data: list every page from the last month by alert, and mark each one actionable or not, and urgent or not. Delete or downgrade alerts nobody acts on, turn cause-based alerts into symptom- or SLO-based ones, fix the top recurring causes, and make it a standing review item. Track pages per shift as a metric and agree a target with the team and their manager.

   </details>

## Links

- [SRE book: managing incidents](https://sre.google/sre-book/managing-incidents/) and [postmortem culture](https://sre.google/sre-book/postmortem-culture/).
- [SRE Workbook: incident response](https://sre.google/workbook/incident-response/) and [postmortem culture](https://sre.google/workbook/postmortem-culture/).
- [SRE book: being on-call](https://sre.google/sre-book/being-on-call/).
- [PagerDuty incident response docs](https://response.pagerduty.com/) (open, good templates).
