# Incidents and on-call

Part of the [incidents track](../../tracks/incidents.md). **Prerequisites:** [monitoring basics](../1-beginner/monitoring-basics.md) and [SLOs](slos.md). **Time:** 6-8 hours, plus a game day.

The r/sre FAQ has a line I like: you become an SRE when you start to champion production health, and "being oncall and flailing during some major outages can be a fast track" ([r/sre FAQ](https://www.reddit.com/r/sre/comments/1kqlh9u/faq_how_does_one_become_an_sre/)). If you've never been on call, the game days in this tier are the closest substitute.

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

### A worked example: one incident, start to finish

A made-up but typical Sev2, to show how the pieces fit. Times are UTC.

- **14:02** A deploy of `checkout` v412 finishes rolling out.
- **14:11** The 14.4x burn-rate page fires for checkout availability. The on-call engineer, Priya, acknowledges.
- **14:13** Priya opens the checkout dashboard: error ratio 9%, up from 0.05%, starting at 14:03. Latency is normal. Only `POST /checkout` is affected. The deploy marker sits right at the start of the climb.
- **14:14** She declares a Sev2 in the incident channel ("checkout errors at ~9% since 14:03, likely v412, rolling back, IC me, next update 14:30") and pages the checkout team's secondary as a second pair of hands.
- **14:16** Rollback to v411 starts. She doesn't look for the bug first: the deploy lines up with the start, and rolling back is fast and safe.
- **14:21** Rollback complete. Error ratio falls to 0.06% by 14:24.
- **14:30** Update: "Mitigated at 14:21 by rolling back v412. About 4,900 checkout attempts failed between 14:03 and 14:21; customers saw an error page and could retry. Monitoring for 30 minutes before resolving. Postmortem to follow."
- **14:55** Resolved. The secondary has found the cause in the meantime: v412 reads a new config key that was only set in staging.

The postmortem's contributing factors aren't "engineer forgot the config". They're: production config isn't validated at deploy time; the canary stage was skipped for this service because it was "low risk"; the readiness probe passed because it didn't touch the code path. Action items, each with an owner and a date: fail the deploy if required config keys are missing; make the canary stage mandatory; add a synthetic checkout to the canary analysis.

Notice what happened in the first ten minutes: acknowledge, look at the user-facing signal, check what changed, declare, mitigate with the least risky option, communicate with a time for the next update. That sequence is what interviewers listen for in "walk me through an incident".

### Writing updates

A status update has four parts, whoever the audience is:

```text
Impact:   what users are experiencing, in their terms, and since when
Status:   what we know and what we're doing now
Next:     what happens next (and any workaround for users)
Update:   when the next update will be
```

Keep internal updates frequent (every 15-30 minutes for a Sev1) and specific. Keep external status page updates plain and free of speculation about the cause.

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

## Exercises

1. Write a severity matrix with three levels for an online shop, defined by user impact.

   <details>
   <summary>Example answer</summary>

   | Severity | Definition | Response |
   |---|---|---|
   | Sev1 | Checkout, login or payment unavailable or failing for more than 5% of users; data loss or security breach | page IC and on-call immediately, updates every 15 minutes, status page |
   | Sev2 | A major feature degraded (search slow, recommendations missing) or a small share of users can't check out | page on-call, updates every 30 minutes |
   | Sev3 | Minor feature broken, a workaround exists, no revenue impact | ticket, fix in working hours |

   The definitions talk about users and money, not CPU or which component broke.

   </details>

2. It's 03:00 and you're paged: "API p99 latency above 2 s". The dashboard shows p99 at 2.4 s, errors normal, traffic normal, no deploys since yesterday. What do you do?

   <details>
   <summary>Example answer</summary>

   Check whether users are affected (is the latency SLO burning, or is this a cause-based alert that should be a ticket?). Narrow it down: which endpoints, which instances or zones, since when exactly. Look at dependencies' latency (database, cache, downstream APIs) and saturation on the hosts. Check for non-deploy changes: config pushes, feature flags, a cron job or batch run, a dependency's own change or incident. If one zone or instance is bad, drain it. If it's a dependency, follow its runbook or page its owner. If impact is minor and stable, it may be right to mitigate partially, write notes, and hand over in the morning rather than debug alone at 03:00.

   </details>

3. Rewrite this update so it's useful: "We're looking into some issues with the site. More soon."

   <details>
   <summary>Solution</summary>

   "Since 14:03 UTC, about 9% of checkout attempts are failing with an error page. Browsing and search are unaffected. We've identified a recent change as the likely cause and are rolling it back now. Retrying the checkout usually works. Next update at 14:30 UTC or sooner if this changes."

   </details>

4. Find the contributing factors in this postmortem summary: "An engineer ran a cleanup script against production instead of staging and deleted 40 customer records. Root cause: human error."

   <details>
   <summary>Example answer</summary>

   Why could a script built for staging reach production at all (shared credentials, same tool, no environment confirmation)? Why was there no dry run or confirmation for a destructive operation? Why did deleting 40 records need a restore from backup instead of a soft delete? How long did detection take, and why? How long did restore take, and was it tested? "Human error" is where the investigation should start, not end.

   </details>

5. Your rotation has six engineers. Each gets about 12 pages per week on call, half of them at night, and 70% need no action. What do you change, in order?

   <details>
   <summary>Example answer</summary>

   Delete or downgrade the non-actionable pages first (they're 70%): turn cause-based alerts into tickets or dashboards, raise thresholds that fire on normal variation, add `for:` durations so blips don't page, and move to SLO burn-rate alerts for user-facing symptoms. Then fix the top recurring causes of the actionable ones. Review every page weekly with the team. Track pages per shift and night pages as metrics with a target (the SRE book suggests at most two incidents per 12-hour shift). Make sure the rotation pays people back with time off after bad nights.

   </details>

## Self-check questions

1. What do you do in the first five minutes of a Sev1? `easy`

   <details>
   <summary>Answer</summary>

   Acknowledge, and declare the incident out loud: open the channel, name an incident commander (you, until someone takes it). Establish impact from user-facing signals: what's broken, for whom, since when. Check for an obvious recent change (deploy, config, flag, traffic). Start a timeline. Pull in the people you need. Post a first status update with a time for the next one. If a recent change lines up, roll it back now and keep investigating.

   </details>

2. Why mitigate before you know the root cause? `easy`

   <details>
   <summary>Answer</summary>

   Every minute of impact costs users and error budget, and root-causing can take hours. Rolling back, failing over, shedding load or disabling a feature usually stops the damage in minutes and is reversible. You also investigate better once the pressure is off. Preserve evidence before you mitigate if you can (a heap dump, a log snapshot, a quarantined host), but don't let it delay the mitigation much.

   </details>

3. What makes a postmortem blameless? What makes it useless? `medium`

   <details>
   <summary>Answer</summary>

   Blameless: it assumes people acted reasonably with the information they had, asks how the system let the mistake happen and what made the wrong action easy, and leaves out names as causes. Useless: no timeline, vague action items ("be more careful", "improve monitoring") with no owner or date, actions nobody tracks to completion, or a document written only to close a ticket. The test is whether the same failure is less likely or less damaging afterwards.

   </details>

4. Your team gets 30 pages a week. What do you do? `medium`

   <details>
   <summary>Answer</summary>

   That's about four pages a day, which is too many to handle well (the [Google SRE book](https://sre.google/sre-book/being-on-call/) puts the upper bound at two incidents per 12-hour shift). Get the data: list every page from the last month by alert, and mark each one actionable or not, and urgent or not. Delete or downgrade alerts nobody acts on, turn cause-based alerts into symptom- or SLO-based ones, fix the top recurring causes, and make it a standing review item. Track pages per shift as a metric and agree a target with the team and their manager.

   </details>

## Checkpoint: you can now

- Run the first ten minutes of an incident: acknowledge, scope, check changes, declare, mitigate, communicate.
- Write a severity matrix and status updates people can act on.
- Write a blameless postmortem with contributing factors and owned action items.
- Fix a noisy rotation with a plan, not heroics.

**Next:** play every role in a game day, then [incident leadership](../4-staff/incident-leadership.md) for running large incidents at staff level.

## Links

- [SRE book: managing incidents](https://sre.google/sre-book/managing-incidents/) and [postmortem culture](https://sre.google/sre-book/postmortem-culture/).
- [SRE Workbook: incident response](https://sre.google/workbook/incident-response/) and [postmortem culture](https://sre.google/workbook/postmortem-culture/).
- [SRE book: being on-call](https://sre.google/sre-book/being-on-call/).
- [PagerDuty incident response docs](https://response.pagerduty.com/) (open, good templates).
