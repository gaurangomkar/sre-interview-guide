# Incidents and on-call track: zero to staff

From your first page to commanding large incidents and running a postmortem programme. Incident questions show up in every SRE loop, as scenarios, as behavioural questions and as "walk me through an outage".

**Total time:** roughly 4-6 weeks part-time, plus game days.
**You need:** a friend to break things for you, Docker and kind.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Monitoring basics](../path/1-beginner/monitoring-basics.md) | 1 | 4-6 h |
| 2 | [Incidents and on-call](../path/2-intermediate/incidents-and-oncall.md) | 2 | 6-8 h |
| 3 | [Lab 06: bad deploy and rollback](../labs/06-bad-deploy-rollback/README.md) and [lab 04: CrashLoopBackOff](../labs/04-crashloopbackoff/README.md) | 2 | 2 h |
| 4 | [The troubleshooting method](../interview/rounds/linux-troubleshooting.md) and [troubleshooting scenarios](../interview/troubleshooting-scenarios.md) | 2-3 | 10-15 h |
| 5 | [Postmortems to study](../path/3-advanced/postmortems-to-study.md) | 3 | 6-8 h |
| 6 | [Chaos and game days](../path/3-advanced/chaos-and-gamedays.md) | 3 | 4-6 h |
| 7 | [Incident leadership](../path/4-staff/incident-leadership.md) | 4 | 12-15 h |
| 8 | [Lab 11: retry storm](../labs/11-retry-storm/README.md) and [chaos engineering](../path/4-staff/chaos-engineering.md) | 4 | 8-10 h |
| Revision | [STAR bank](../interview/star-bank.md) and [behavioural round](../interview/rounds/behavioural.md) | all | ongoing |

## Step by step

### 1. Monitoring basics

- **Prerequisites:** the [Linux track](linux.md) to step 5.
- **You'll learn:** what tells you something is broken, and what deserves a page.
- **Checkpoint:** the page's self-check questions.

### 2. Incidents and on-call

- **Prerequisites:** step 1 and [SLOs](../path/2-intermediate/slos.md).
- **You'll learn:** the incident lifecycle, roles, severity, the first five minutes, a worked incident, status updates, blameless postmortems, sustainable on-call.
- **Checkpoint:** the page's five exercises, and a severity matrix for a service you know.

### 3. Labs 06 and 04

- **Prerequisites:** step 2 and the [Kubernetes track](kubernetes.md) to step 3.
- **You'll practise:** rolling back first, then debugging; reading `kubectl` output under pressure.
- **Checkpoint:** both `check.sh` scripts pass, and you've written a two-paragraph postmortem for each.

### 4. Troubleshooting method

- **Prerequisites:** step 3.
- **You'll practise:** a repeatable method for unknown failures, and talking through it out loud.
- **Checkpoint:** ten scenarios from the bank, each talked through in under ten minutes.

### 5. Real postmortems

- **Prerequisites:** step 4.
- **You'll learn:** how real outages at large providers unfolded, what made them worse and what changed afterwards.
- **Checkpoint:** you can retell three public postmortems with their contributing factors.

### 6. Game days

- **Prerequisites:** step 5.
- **You'll practise:** a planned failure with a hypothesis, roles and a rollback plan.
- **Checkpoint:** a game day where you were incident commander and someone else broke the system.

### 7. Incident leadership

- **Prerequisites:** step 6.
- **You'll learn:** incident command at scale, comms with executives and customers, postmortems as a programme, reliability reviews, metrics that help and hurt.
- **Checkpoint:** the page's interview questions out loud, including taking over a chaotic incident.

### 8. Metastable failures and chaos

- **Prerequisites:** step 7.
- **You'll practise:** an outage that doesn't end when its trigger does, and designing experiments that find such weaknesses first.
- **Checkpoint:** lab 11's `check.sh` passes, and you can design a chaos programme with safety limits.

## You've finished the track when

- You can run the first ten minutes of any incident calmly and in the right order.
- You can write postmortems that change systems, not blame people.
- You can command a large incident and build an on-call rotation people can sustain.
