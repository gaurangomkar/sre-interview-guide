# Team practices

## What to understand

- **Engagement models:** embedded SREs in product teams, a central SRE team that onboards services meeting a bar, a platform team that builds paved roads, consulting. Each trades depth for reach.
- **Production readiness reviews:** what a service needs before SRE takes the pager (SLOs, dashboards, runbooks, capacity plan, rollback).
- **Handing back the pager:** if a service blows its budget repeatedly and the product team won't fix it, SRE can hand operational responsibility back. That's the leverage behind error budgets.
- **Production meetings:** a weekly review of pages, incidents, SLO status and upcoming changes.
- **Platform vs embedded SRE:** platform teams build shared infrastructure as products with internal customers; embedded SREs go deep on one product. Many orgs mix both.
- **Culture:** blameless postmortems, writing things down, saying no with data, making the reliable path the easy path.

## Lab

Write a one-page production readiness checklist for your app, and a one-paragraph proposal for how an SRE team should engage with the team that owns it.

## Self-check questions

1. Embedded vs central SRE. What are the trade-offs? `hard`

   <details>
   <summary>Answer</summary>

   Embedded SREs sit with a product team, so they have deep context, fast feedback and influence over design, but they can get pulled into general feature work, practices drift between teams, and they can be isolated from other SREs. A central team gets consistent tooling, shared on-call expertise and leverage across the organisation, but it's further from each product and risks becoming a ticket queue. Many organisations mix the two: a central platform plus embedded or "partner" SREs.

   </details>

2. A product team keeps ignoring reliability work. What levers do you have? `hard`

   <details>
   <summary>Answer</summary>

   SLOs and an agreed error budget policy that automatically shifts priorities when it's breached; making reliability costs visible in business terms (pages, incident hours, lost revenue); production readiness reviews before taking on support; sharing on-call so the product team feels the pain; tying recurring postmortem actions to planning; and as a last resort, handing operational responsibility back (or refusing to take it on) for a service that doesn't meet the bar.

   </details>

3. What goes in a production readiness review? `hard`

   <details>
   <summary>Answer</summary>

   Architecture and dependencies (and what happens when each one fails); SLOs, SLIs and dashboards; alerting and runbooks for each alert; on-call ownership; capacity plan and load test results; deploy and rollback process; data backups and a tested restore; security and access; known risks and their mitigations; and any launch-specific concerns. The output is a list of must-fix items before launch or before SRE takes the pager.

   </details>

## Links

- [SRE Workbook: SRE engagement model](https://sre.google/workbook/engagement-model/).
- [SRE Workbook: SRE team lifecycles](https://sre.google/workbook/team-lifecycles/).
- [SRE book: communication and collaboration](https://sre.google/sre-book/communication-and-collaboration/).
