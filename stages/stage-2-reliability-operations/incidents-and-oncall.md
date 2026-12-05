# Incidents and on-call

The r/sre FAQ has a line I like: you become an SRE when you start to champion production health, and "being oncall and flailing during some major outages can be a fast track" ([r/sre FAQ](https://www.reddit.com/r/sre/comments/1kqlh9u/faq_how_does_one_become_an_sre/)). If you've never been on call, the game days in this stage are the closest substitute.

## What to understand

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
2. Why mitigate before you know the root cause?
3. What makes a postmortem blameless? What makes it useless?
4. Your team gets 30 pages a week. What do you do?

## Links

- [SRE book: managing incidents](https://sre.google/sre-book/managing-incidents/) and [postmortem culture](https://sre.google/sre-book/postmortem-culture/).
- [SRE Workbook: incident response](https://sre.google/workbook/incident-response/) and [postmortem culture](https://sre.google/workbook/postmortem-culture/).
- [SRE book: being on-call](https://sre.google/sre-book/being-on-call/).
- [PagerDuty incident response docs](https://response.pagerduty.com/) (open, good templates).
