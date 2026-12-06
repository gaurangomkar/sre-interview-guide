# Incident leadership at org scale

At senior levels you're judged less on whether you can find the bug and more on whether a large, messy incident goes well with you in it: the right people engaged fast, one person in charge, customers and executives told the truth at a steady rhythm, nobody making uncoordinated changes, and afterwards an organisation that actually learns. Staff SRE interviews probe this through "tell me about a major incident you led" and through designing the incident programme itself. This page covers both: running one incident, and running incident management for a whole engineering org.

## How it works underneath

### Why incident command exists

- Google's incident management is based on the Incident Command System used by emergency services, chosen "for its clarity and scalability" ([SRE book: Managing Incidents](https://sre.google/sre-book/managing-incidents/)). The failure it prevents is familiar: ten smart engineers each trying a fix, nobody knowing what's changed, and nobody telling the customer anything.
- The SRE workbook names three goals, the "three Cs": **coordinate** the response, **communicate** between responders, the organisation and the outside world, and keep **control** of the response. "When something goes wrong with incident response, the culprit is likely in one of these areas" ([SRE workbook: Incident Response](https://sre.google/workbook/incident-response/)).
- A key rule from the SRE book: the operations team "should be the only group modifying the system during an incident". Uncoordinated changes destroy the evidence and can make things worse.

### Roles

- **Incident Commander (IC):** holds the overall state, assigns roles, makes decisions, and holds every role nobody else has been given. PagerDuty's IC training is blunt: "You should not be performing any actions or remediations, checking graphs, or investigating logs. Those tasks should be delegated" ([PagerDuty: Incident Commander](https://response.pagerduty.com/training/incident_commander/)). An IC debugging is an IC not commanding.
- **Operations / Ops Lead (OL):** leads the hands-on work and the people doing it. The only one changing production, through people they direct.
- **Communications Lead (CL):** the public face of the response, giving periodic updates to responders and stakeholders and fielding questions so they don't land on the IC or the engineers ([SRE workbook](https://sre.google/workbook/incident-response/)). Large orgs split this into internal and customer-facing liaisons, as PagerDuty does ([PagerDuty roles](https://response.pagerduty.com/before/different_roles/)).
- **Planning / Scribe / Deputy:** the SRE book's planning role handles longer-term needs, "filing bugs, ordering dinner, arranging handoffs, and tracking how the system has diverged from the norm so it can be reverted" ([SRE book](https://sre.google/sre-book/managing-incidents/)). A scribe keeps the timeline; a deputy backs up the IC and watches the clock.
- **Subject matter experts** join for their system, report to the OL, and leave when they're done. Unneeded people on the call should drop to the chat or leave; a 60-person bridge is a symptom.
- Roles scale **recursively**: on a big incident the OL runs several workstreams, each with its own lead, and the CL may have people drafting the status page and the executive summary.

### Declaring and severity

- Declare early. The SRE book: "It is better to declare an incident early and then find a simple fix and close out the incident than to have to spin up the incident management framework hours into a burgeoning problem". One team's rule of thumb from the same chapter: it's an incident if you need a second team, if customers can see it, or if it's unsolved after an hour of focused analysis.
- **Severity** decides who gets pulled in and how loudly you communicate. PagerDuty's public scale, as an example of the shape: SEV-1 is critical, public notification and executive liaison; SEV-2 is a critical issue affecting many customers; both are "major incidents" with a full response; SEV-3 and below are owned by service teams ([PagerDuty severity levels](https://response.pagerduty.com/before/severity_levels/)).
- Their rule for doubt is a good one to quote: if unsure, "treat it as the higher one. During an incident is not the time to discuss or litigate severities". Downgrade later; argue in the postmortem.
- Good severity definitions are written in **customer impact**, not in technical symptoms: share of users or revenue affected, data loss or exposure, security, contractual SLA breach. They should be checkable by a new on-call engineer at 3 AM in under a minute.

### The incident document and the rhythm of an incident

- The SRE book calls the "living incident document" the IC's most important responsibility: current state, who holds which role, what's been tried, what's next. It notes Google SRE keep theirs on a system other than the one they might be fixing: "depending on the software you are trying to fix as part of your incident management system is unlikely to end well".
- **Mitigate before you diagnose.** Rollback, drain, failover, shed load, turn off the feature. Root cause can wait for the postmortem; impact can't.
- **Cadence:** the IC runs short check-ins at a fixed interval (every 15-30 minutes on a SEV-1 is common practice, not a standard), each ending with the current hypothesis, who's doing what, and the time of the next update. The CL publishes on a fixed cadence even when nothing has changed; "no new information, next update at 14:30" is an update.
- **Handoffs** happen for long incidents. A handoff is explicit: "you are now IC", said and acknowledged, with the incident doc up to date. Fatigue is a safety issue; the planning role should schedule shifts after the first few hours.
- **Ending:** the IC declares the incident mitigated, then resolved, assigns the postmortem owner, and records anything left in a non-standard state that needs reverting.

### Communication

- Three audiences, three messages: **responders** need facts and assignments; **internal stakeholders and executives** need impact, customer exposure, what you need from them, and when they'll hear next; **customers** need what's affected, what they can do, and when the next update is.
- PagerDuty's customer liaison guidance: never promise resolution times ("Never say something like 'We expect this incident to be resolved in 10 minutes'"), and keep detail relevant to the customer ([PagerDuty: Customer Liaison](https://response.pagerduty.com/training/customer_liaison/)).
- The communication path must not share fate with production. AWS couldn't update its Service Health Dashboard in 2017 because the admin console depended on S3 ([AWS](https://aws.amazon.com/message/41926/)), or in 2020 because the posting tool used Cognito ([AWS](https://aws.amazon.com/message/11201/)). Facebook's October 2021 outage took down its internal tools along with the products, and engineers had to be sent onsite, where secure-access procedures slowed them down ([Meta engineering](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/)). Have out-of-band chat, paging, phone bridges and runbooks, and practise using them.
- Executives: give them a channel and a summary at a cadence, and keep them off the responder bridge. An executive asking for an ETA on the bridge is an IC problem to solve politely, usually by routing them to the CL.

Example executive update (an example, not a template from any company):

```text
SEV-1 payments, 14:10 UTC. Impact: ~30% of card payments in EU failing since 13:42.
Cause: under investigation; started with the 13:35 config change, rollback in progress.
Customer comms: status page updated 13:55, next 14:25. Support has a macro.
Need from you: nothing yet. Next update 14:30 or sooner if impact changes.
```

### Postmortems as a programme

- Write the triggers down in advance. The SRE book lists common ones: user-visible downtime or degradation beyond a threshold, data loss of any kind, on-call intervention such as a rollback or traffic reroute, resolution time above a threshold, and monitoring failure; any stakeholder can ask for one ([SRE book: Postmortem Culture](https://sre.google/sre-book/postmortem-culture/)).
- **Blameless** means focusing on the contributing causes "without indicting any individual or team" for bad or inappropriate behaviour. The practical test: would the engineer who typed the command be comfortable presenting the postmortem? If not, people will stop telling you what happened.
- Deadlines keep momentum. PagerDuty schedules the postmortem meeting within 3 calendar days for a SEV-1 and 5 business days for a SEV-2 ([PagerDuty postmortem process](https://response.pagerduty.com/after/post_mortem_process/)).
- "An unreviewed postmortem might as well never have existed" (SRE book). Review sessions, a shared repository, postmortem reading clubs, and Wheel of Misfortune exercises that replay old incidents for training are all described in the same chapter.
- **Action items are the product.** Each one has an owner, a priority and a due date, and is tracked like any other engineering work. Prefer actions that change the system (guardrails, automation, removing a dependency) over "be more careful" or "add a runbook step".
- **Patterns over incidents.** At org scale, the value is in aggregation: tag incidents by contributing factor (config change, dependency, capacity, deploy, expired certificate), by detection method and by service, and report trends. "Config pushes caused 40% of SEV-1/2 minutes this half" is the sentence that gets a roadmap changed.

### Reliability reviews

- **Weekly operational review:** a short meeting where service owners look at last week's incidents, SLO burn, pages per on-call shift and overdue action items. The goal is attention, not blame: what got worse and who's on it.
- **Production readiness reviews (PRRs):** Google describes PRRs as the way SRE assesses a service before taking on operational responsibility for it ([SRE book: The Evolving SRE Engagement Model](https://sre.google/sre-book/evolving-sre-engagement-model/)). A lighter version works for any org: a checklist (SLOs, alerts, dashboards, runbooks, capacity plan, dependencies, rollback, data backups) reviewed before launch and once a year after.
- **Quarterly reliability reviews** with engineering leadership: SLO attainment per service, error budget policy decisions, the top contributing-factor themes, and the investments proposed to address them. This is where a staff engineer turns a pile of postmortems into a funded project.

### Metrics that help and metrics that hurt

- Useful: time to detect, time to engage, time to mitigate (per severity, as distributions), percentage of incidents detected by monitoring rather than customers, action item completion rate and age, repeat incidents with the same contributing factor.
- Dangerous as targets: incident count (people stop declaring), MTTR as a single average (one long incident dominates, and it pushes teams to close incidents early). Use them to ask questions, not to rank teams.

## Practical tools and what to look for

There aren't many shell commands for leadership, but there are artefacts to check:

```text
# at incident start (IC checklist, example)
- Declared in the incident tool, severity set (when in doubt, higher)
- Roles named in the channel: IC, OL, CL, scribe
- Incident doc created from template; link pinned
- Recent changes listed: deploys, config, flags, infra, vendor status pages
- Next update time announced

# at incident end
- Mitigated vs resolved recorded with times
- Things left in a non-standard state listed with owners (flags off, traffic drained, scaled up)
- Postmortem owner and due date assigned
```

What to look for when auditing an incident programme:

- Incidents with no IC named in the first 15 minutes, or an IC who was also the main debugger.
- Status page updates with gaps longer than the promised cadence.
- Postmortems with "human error" as the root cause and "retrain the engineer" as the action.
- Action items older than a quarter with no owner response.
- The same contributing factor appearing across teams with no cross-team owner.

## Failure scenarios

1. **The IC debugs.** The most senior engineer on the call takes command and then disappears into logs. Nobody updates the status page for 50 minutes; two people apply conflicting fixes. Fix: IC training that makes "hand off IC or stop debugging" a rule, and a deputy who calls it out.
2. **Severity debate during the incident.** Fifteen minutes spent arguing SEV-1 vs SEV-2 while customers are failing. Fix: definitions in customer-impact terms and the rule "if unsure, pick the higher one; review later".
3. **Uncoordinated changes.** A well-meaning engineer restarts a fleet "to see if it helps"; it destroys the evidence and causes a thundering herd. Fix: only the OL's people change production; everyone else proposes in the channel.
4. **Communication tool shares fate.** The status page and incident chat use the same identity provider that's down. Fix: out-of-band tools, break-glass accounts, and a drill where you post from the backup path.
5. **Silent hours.** The team is working hard but the last customer update was two hours ago; support and sales invent their own explanations. Fix: a fixed cadence owned by the CL, with "no change, next update at X" as an acceptable update.
6. **Hero culture.** The same three people are on every major incident, exhausted, and nobody else learns. Fix: an IC rotation with training and shadowing, handoffs scheduled for long incidents, and postmortems that record who was paged out of hours.
7. **Postmortem theatre.** Every incident gets a document, nobody reads them, and action items die. Fix: review meetings, action items in the normal backlog with due dates, a monthly report of overdue items to leadership, and theme analysis across incidents.
8. **Blame leaks in.** An executive asks "who pushed the change?" in the review. The next incident's timeline is vague. Fix: leadership sponsorship of blameless reviews, coaching for the executive, and focusing questions on why the system allowed the change.

## Interview questions

Answers below are examples of strong answers, written by this guide, not reports from real interviews.

1. Tell me about the biggest incident you've led. (How to structure the answer.) `hard`

   <details>
   <summary>Answer</summary>

   Structure it so the interviewer hears leadership, not just debugging. Context in two sentences (what system, what impact, how it was detected). Your role and when you took it: "I took IC 10 minutes in and handed the debugging to X". The decisions that mattered: what you mitigated first and why, what you chose not to do, when you escalated or pulled in another team. Communication: cadence, who you kept informed, how you handled pressure from executives. The outcome with numbers (duration, customers affected). And the aftermath: the postmortem's main contributing factors and one systemic change that came from it, with evidence it worked. Be honest about what went badly; interviewers trust a story with a mistake in it more than a perfect one.

   </details>

2. You join a major incident call with 40 people, no clear IC and several people trying fixes. What do you do in the first five minutes? `hard`

   <details>
   <summary>Answer</summary>

   Take command explicitly or get someone to: "I'm IC unless someone already is." Freeze changes: "Nobody changes production unless the ops lead asks you to." Name an ops lead (the person closest to the problem) and a communications lead, and a scribe. Get a quick state summary: impact, when it started, recent changes, what's been tried. Ask people not actively needed to move to the chat channel. Set the next check-in time out loud. Make sure customer and internal communication has started, even if it only says "we're investigating". Then step back from the technical detail and keep asking the OL for the current hypothesis and mitigation options.

   </details>

3. How would you design severity levels for a company of 1,000 engineers? `hard`

   <details>
   <summary>Answer</summary>

   Few levels (four or five), defined by customer and business impact with concrete thresholds: percentage of users or revenue affected, data loss or exposure, security, regulatory or SLA impact, and duration. Each level maps to a response: who gets paged (IC rotation for the top two), communication requirements (status page, executive notification), and postmortem requirement. Add the rules: if unsure, choose higher; severity can change during the incident; and a security or data exposure is high severity by default. Examples per level from real past incidents help new on-call engineers. Review the definitions yearly against how incidents actually got classified.

   </details>

4. What makes a good incident commander, and how do you build an IC rotation? `hard`

   <details>
   <summary>Answer</summary>

   A good IC stays calm, communicates clearly, delegates instead of doing, keeps asking "what's next and what's our backup plan", makes decisions with incomplete information, and isn't afraid to escalate. Technical depth helps them ask good questions, but they don't need to be the expert in the broken system. To build the rotation: volunteers from across teams, training (incident simulations, shadowing a real IC, then reverse-shadowing), a short IC checklist and incident doc template, a primary and backup per week with clear paging, and a debrief after each major incident on how command went. Keep it sustainable: limit how often someone is on, and recognise the work in performance reviews.

   </details>

5. An executive keeps joining the incident bridge and asking for an ETA. How do you handle it? `hard`

   <details>
   <summary>Answer</summary>

   Politely and quickly, because they're anxious and they have legitimate needs: they're fielding questions from customers or the board. As IC, I'd acknowledge them, give a one-line status and the time of the next executive update, and hand them to the communications lead, who'll keep them informed in a separate channel. I wouldn't give an ETA I don't have; I'd give the current mitigation plan and when we'll know if it worked. Afterwards, I'd fix the system: an executive update channel with a set cadence, so they don't need to join the bridge. If they're actually helpful (they can approve a risky mitigation or talk to a key customer), I'd use them for that.

   </details>

6. How do you run a blameless postmortem when a person clearly made a mistake? `hard`

   <details>
   <summary>Answer</summary>

   Treat the mistake as the start of the investigation, not the end. Ask why the action made sense to them at the time: what information they had, what the tool showed, what the normal practice was, what pressures they were under. Then ask why the system let one action cause that much damage: no confirmation, no rate limit, no staging, no fast rollback. GitLab's 2017 database incident and the AWS S3 2017 incident both involved a command run in the wrong place or with the wrong input, and both write-ups focus on the tooling and safeguards. The actions should change the system. Blameless isn't consequence-free for reckless or malicious acts, but those are rare and handled separately by management, not in the postmortem.

   </details>

7. Your org has hundreds of postmortems a year. How do you make the organisation learn from them? `hard`

   <details>
   <summary>Answer</summary>

   Tag every incident with consistent fields (contributing factors, detection method, services, trigger type, duration, severity) so they can be aggregated. Review the themes quarterly with leadership: which factors cost the most customer-impact minutes, which teams have repeat incidents, how many incidents were found by customers. Turn the top themes into funded projects with owners (for example, "config changes get the same staged rollout as code"). Track action items with due dates and report overdue ones. Share widely: a monthly digest of interesting postmortems, reading clubs, and using old incidents for training exercises. Measure success by repeat-incident rate and customer-impact minutes per theme over time.

   </details>

8. How do you communicate with customers during a long, unclear outage? `hard`

   <details>
   <summary>Answer</summary>

   Early and on a schedule. First update within minutes of declaring, even if it only confirms you're aware and investigating. After that, a fixed cadence (say every 30 minutes) with what's affected, what customers can do (workarounds), and when the next update will be, even if nothing has changed. No resolution time promises, no internal jargon, no speculation about cause. Be specific about scope so unaffected customers aren't alarmed. For the largest customers, account teams get a direct briefing. Afterwards, publish a customer-facing summary with the cause and what's changing; the AWS summaries quoted elsewhere in this guide are good models of tone and detail.

   </details>

9. What would you put in an incident response programme for a company that has none? `hard`

   <details>
   <summary>Answer</summary>

   Start small and practical. One way to declare an incident (a chat command or a form) that creates a channel, a doc from a template and a page to the on-call. Severity definitions in customer terms. Three roles (IC, ops lead, comms lead) with a one-page guide each. A status page hosted away from production. Postmortem triggers, a template and a weekly review meeting. Then grow: an IC rotation with training, game days and incident simulations, a tagging scheme and quarterly theme reviews, and integration with the error budget policy. Get an executive sponsor early, because postmortem action items compete with features for time.

   </details>

10. When is it right to fail over, roll back or take an outage deliberately, and who decides? `hard`

    <details>
    <summary>Answer</summary>

    The IC decides, with input from the ops lead and anyone with a veto defined in advance (for example a data owner for anything risking data loss). Rollback of a recent change is almost always the first mitigation, because it's reversible and fast. Failover is right when it's been practised and the cost (possible data loss within the replication lag, cold caches) is smaller than the ongoing impact. A deliberate outage, such as taking a service down to stop data corruption or a security breach, is right when continuing would cause irreversible harm. These calls should be pre-authorised in runbooks so the IC doesn't need to find an executive at 3 AM, with the decision and reasoning recorded in the incident doc.

    </details>

11. How do you keep a multi-day incident from burning people out? `hard`

    <details>
    <summary>Answer</summary>

    Treat staffing as an incident workstream owned by the planning role. After the first few hours, set shifts with explicit handoffs (written state in the doc, verbal "you have command" and acknowledgement), and send people home. Bring in people from other time zones. Keep the IC rotating too. Make sure food, breaks and expenses are handled. Reduce scope where possible: separate the stabilised parts from the ongoing work so fewer people are needed on the critical path. Afterwards, give people time off and include the human cost in the postmortem. Exhausted engineers make the mistakes that turn a long incident into a worse one.

    </details>

12. What metrics would you report to leadership about incidents and reliability? `hard`

    <details>
    <summary>Answer</summary>

    SLO attainment and error budget burn per critical service, because that's what customers feel. Customer-impact minutes by severity and by contributing-factor theme, as trends. Time to detect and time to mitigate as distributions (median and p90), not a single MTTR. Share of incidents detected by monitoring vs customers. Action item completion and the age of open ones. Repeat incidents. On-call load (pages per shift, out-of-hours pages). I'd avoid incident counts as a target, because they discourage declaring, and I'd always pair numbers with a short narrative of what's changing and what investment is needed.

    </details>

13. Two teams disagree about the root cause of an incident and each blames the other's system. How do you resolve it? `hard`

    <details>
    <summary>Answer</summary>

    Drop "root cause" as a single answer; complex incidents usually have several contributing factors, and both teams may be right. Build the timeline together from evidence (logs, metrics, deploy records) before discussing causes, with a neutral facilitator, often a staff engineer from a third team. Ask, for each system, what would have prevented or limited the impact, which usually gives both teams actions. Escalate only the decisions that need it, such as who owns a contract between the systems (timeouts, retry budgets, API limits). The goal is a postmortem both teams sign off, with actions that make the boundary between the systems safer.

    </details>

14. How do you run game days or incident simulations that people take seriously? `hard`

    <details>
    <summary>Answer</summary>

    Make them realistic and useful. Base scenarios on past incidents or known risks; run them with the actual on-call people and tools, including the incident process, roles and status page drafting. Start with tabletop exercises, move to injecting real faults in staging, then carefully in production (see [chaos engineering](chaos-engineering.md)). Give clear objectives (test the failover runbook, test the out-of-band comms path) and debrief like a real incident, with action items tracked the same way. Facebook credited years of "storm" drills, which take services, data centres or regions offline, for recovering carefully from its October 2021 outage. Leadership showing up and acting on the findings is what makes people take them seriously.

    </details>

## Links

- Google SRE: [Managing Incidents](https://sre.google/sre-book/managing-incidents/), [Postmortem Culture](https://sre.google/sre-book/postmortem-culture/), [workbook: Incident Response](https://sre.google/workbook/incident-response/), [workbook: Postmortem Culture](https://sre.google/workbook/postmortem-culture/), [The Evolving SRE Engagement Model](https://sre.google/sre-book/evolving-sre-engagement-model/)
- PagerDuty incident response docs: [severity levels](https://response.pagerduty.com/before/severity_levels/), [roles](https://response.pagerduty.com/before/different_roles/), [Incident Commander](https://response.pagerduty.com/training/incident_commander/), [Customer Liaison](https://response.pagerduty.com/training/customer_liaison/), [postmortem process](https://response.pagerduty.com/after/post_mortem_process/); [postmortem guide](https://postmortems.pagerduty.com/)
- Incident write-ups referenced: [AWS S3 2017](https://aws.amazon.com/message/41926/), [AWS Kinesis 2020](https://aws.amazon.com/message/11201/), [Meta, October 2021](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/)
