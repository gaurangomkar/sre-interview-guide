# Chaos engineering at scale

The [advanced chaos page](../3-advanced/chaos-and-gamedays.md) covers what chaos engineering is and how to run a game day. At staff level you're asked how to build a programme: which failures to test first, how to run experiments in production without hurting customers, how to make it continuous instead of a yearly event, and how to turn findings into engineering work that actually gets done.

## How it works underneath

### The method

The [Principles of Chaos Engineering](https://principlesofchaos.org/) describe four steps:

1. Define **steady state** as a measurable output that shows normal behaviour (orders per minute, successful logins, SLI values), not internal metrics like CPU.
2. **Hypothesise** that steady state will hold in both a control group and an experimental group.
3. Introduce variables that reflect **real-world events**: servers dying, disks filling, network latency, malformed responses, traffic spikes.
4. Try to **disprove** the hypothesis by looking for a difference between control and experiment.

The advanced principles add: run experiments in production (because only real traffic shows real behaviour), automate them to run continuously, and **minimise the blast radius**.

### Choosing experiments

- Start from **incidents and dependencies**, not from a tool's menu of faults. Good sources: last year's postmortems (did the fixes work?), the dependency map (what happens if each dependency is slow, not just down?), and assumptions written in design docs ("the cache is optional").
- **Slow is worse than down.** A dead dependency fails fast; a dependency answering in 5 seconds ties up threads and connection pools (see [capacity math](capacity-planning-math.md)). Latency injection finds more problems than killing pods.
- Test the **failure domains** you claim to survive: a zone, a region, the control plane (Kubernetes API unavailable while workloads keep running), DNS, the identity provider, the secrets store, the deploy system.
- Test **recovery**, not just failure: cold start of a service with empty caches, a full region coming back, a database failover and fail-back, restoring from backup.

### Blast radius and safety

- Start in staging, then one host or pod in production, then a percentage of traffic or one cell, then a zone. Expand only when the previous step was clean.
- Every experiment has **stop conditions**: an SLI threshold that aborts it automatically. AWS Fault Injection Service builds this in as stop conditions on an experiment template ([AWS FIS](https://docs.aws.amazon.com/fis/latest/userguide/what-is.html)).
- Know how to **halt** everything in one action, and test the halt.
- Don't run experiments during incidents, big launches or freezes; check with the on-call first.
- Respect protection mechanisms: Kubernetes PodDisruptionBudgets limit voluntary evictions ([PDBs](https://kubernetes.io/docs/tasks/run-application/configure-pdb/)), and a chaos tool that ignores them can take a service below its quorum.

### Tools

| Level | Examples | Good for |
| ----- | -------- | -------- |
| Instance | [Chaos Monkey](https://github.com/Netflix/chaosmonkey) (randomly terminates instances and containers in production) | Making instance loss boring |
| Kubernetes | [Chaos Mesh](https://chaos-mesh.org/), [LitmusChaos](https://litmuschaos.io/) | Pod kill, network delay and partition, I/O faults, stress, scheduled experiments |
| Cloud | [AWS FIS](https://docs.aws.amazon.com/fis/latest/userguide/what-is.html) | AZ-level and managed-service faults with stop conditions |
| Network on a host | `tc qdisc ... netem` ([netem](https://man7.org/linux/man-pages/man8/tc-netem.8.html)) | Latency, loss, reordering, rate limits |
| Application dependencies | [Toxiproxy](https://github.com/Shopify/toxiproxy) | Slow or broken dependencies in tests and staging |

### Running it as a programme

- **Game days** practise people and process (paging, escalation, runbooks, communication) as well as the system. Rotate who leads them.
- **Continuous experiments** check that fixed things stay fixed. A zone-failure test that passed a year ago says little about today.
- **Findings must become work.** Each experiment produces findings with owners and priorities, tracked like postmortem action items. A programme that finds the same problem twice is reporting, not improving.
- Measure the programme by outcomes: incidents prevented or shortened, failure domains verified per quarter, time since each critical failover was last tested.

## Debug commands and what to look for

| Experiment | Command | What to watch |
| ---------- | ------- | ------------- |
| Add 200 ms latency on a host interface | `tc qdisc add dev eth0 root netem delay 200ms 50ms`; remove with `tc qdisc del dev eth0 root` | Client timeouts, retries, thread pool use, SLI |
| 5% packet loss | `tc qdisc add dev eth0 root netem loss 5%` | TCP retransmits (`nstat -az TcpRetransSegs`), tail latency |
| Kill a pod | `kubectl delete pod <pod>` (respects graceful shutdown) | Errors during shutdown, readiness gaps, reconnection storms |
| Drain a node | `kubectl drain <node> --ignore-daemonsets --delete-emptydir-data` | PDBs blocking or protecting, time to reschedule |
| Fill a disk | `fallocate -l 20G /var/tmp/fill` on a test node | Log write failures, eviction, alerts firing in time |
| Break DNS for one app | Point the pod at a bad resolver in staging, or block port 53 with a NetworkPolicy | Caching behaviour, error messages, timeouts (5 s per attempt by default) |
| Zone failure | AWS FIS AZ experiment, or cordon and drain all nodes in a zone in staging | Capacity in remaining zones, failover time, stateful services |

Always check before and after: the steady-state SLI, the experiment's stop condition, and that the fault was actually removed (`tc qdisc show dev eth0`).

## Failure scenarios

1. **The experiment becomes the incident.** A latency experiment scoped to "one service" hits a shared sidecar, and every service on those nodes slows down. No stop condition was set. Fix: scope by label and verify scope before injecting, stop conditions on the SLI, and a single kill switch.
2. **Failover works, fail-back doesn't.** The team tests region failover every quarter but never fails back. The real event needs a fail-back under load and replication runs the wrong way. Fix: test the full cycle.
3. **Fallback path is broken.** The design says the recommendation service is optional. Experiments kill it and the page times out because the client waits 30 seconds before using the fallback. Fix: fail fast, timeouts based on the latency budget, test with latency, not just errors.
4. **Retry storm found the hard way.** Killing one database replica causes every client to reconnect at once and overload the others. Fix: jittered reconnects, connection limits, and the experiment repeated until it's boring.
5. **Findings ignored.** A game day finds that runbooks are wrong and the DR region lacks capacity. Six months later the same findings appear. Fix: findings tracked with owners and reviewed by leadership like postmortem actions.

## Interview questions

1. You're asked to start a chaos engineering programme at a company that has never done it. What are your first 90 days?

   <details>
   <summary>Answer</summary>

   First, make it safe and useful, not impressive. Pick steady-state metrics (the SLIs) and make sure they're reliable. Choose two or three services with strong owners and known risks from past incidents. Run tabletop exercises and staging experiments first. Then a small production game day on one service with stop conditions and everyone watching. Fix what's found and publicise the results, including the fixes. By 90 days: a repeatable experiment template, a kill switch, a schedule, and a findings tracker. Expand to failure domains (zone, dependency latency) only after that.

   </details>

2. How do you limit blast radius when experimenting in production?

   <details>
   <summary>Answer</summary>

   Start small and grow: one instance, then a percentage of traffic or one cell, then a zone. Automatic stop conditions on the SLI that abort and roll back the fault. A tested kill switch for all experiments. Scope faults precisely and verify the scope before injecting. Avoid busy periods and coordinate with on-call. Respect PDBs and quorum. And have a hypothesis: if you expect it to fail badly, fix it first rather than proving it in production.

   </details>

3. Which experiments give the most value per hour spent?

   <details>
   <summary>Answer</summary>

   Latency injection on dependencies, because slow dependencies cause most cascading failures and are rarely tested. Zone loss, because most architectures claim to survive it and many haven't verified capacity and failover. Control-plane loss (Kubernetes API, DNS, identity, config service) while the data plane should keep running. And recovery tests: cold start, cache flush, fail-back. Killing random pods is a good start but stops finding much once services are stateless.

   </details>

4. A team says their service is too critical for chaos experiments. How do you respond?

   <details>
   <summary>Answer</summary>

   That's the strongest reason to do it, but on their terms. The failures will happen anyway, at a time nobody chose. Start with a tabletop: walk through what happens when each dependency is slow or down. Then staging. Then production experiments with very small scope, during business hours, with the team present and a stop condition. Share results from other teams that found real problems. Leadership support helps, but forcing it on an unwilling team usually produces a bad game day and a programme that gets cancelled.

   </details>

5. How do you measure whether a chaos programme is working?

   <details>
   <summary>Answer</summary>

   Outcomes, not experiment counts: weaknesses found and fixed, incidents where a tested failure mode was handled automatically, reduced time to recover in failovers, and the share of critical failure domains verified in the last quarter. Also track finding closure rate and time. If findings aren't fixed, the programme is just producing reports.

   </details>

6. Design a game day for a region failover of a payments service.

   <details>
   <summary>Answer</summary>

   Define the goal and steady state: payment success rate and latency, no double charges, no lost transactions. Hypothesis: we can move all traffic to the secondary region within the RTO with no data loss beyond the RPO. Prep: capacity check in the secondary, runbook review, rollback plan, comms to support and partners, stop conditions on success rate. Run: start with a small share of traffic, then all, while measuring. Include fail-back. Watch for reconciliation issues, idempotency of retried payments, third-party allowlists that only include primary region IPs, and DNS TTLs. Afterwards: findings with owners, and update the runbook with what actually happened.

   </details>

7. What's the difference between chaos engineering and testing?

   <details>
   <summary>Answer</summary>

   Tests check known behaviour against expected results, usually before release. Chaos experiments explore how the whole system, including people and processes, behaves under real-world conditions in production-like environments, to find unknown weaknesses. They complement each other: once a chaos experiment finds a weakness and it's fixed, the check should become a regular automated test or continuous experiment so it stays fixed.

   </details>

8. An experiment caused a customer-facing incident. What now?

   <details>
   <summary>Answer</summary>

   Treat it as an incident: stop the experiment, mitigate, communicate, then write a blameless postmortem. Two sets of findings: the system weakness the experiment found (which was real and would have happened eventually), and the experiment's safety failures (scope, stop conditions, timing). Fix both. Don't cancel the programme; tighten its safety rails and share what was learned. Hiding it would destroy trust in the programme faster than the incident did.

   </details>

## Links

- [Principles of Chaos Engineering](https://principlesofchaos.org/)
- Tools: [Chaos Monkey](https://github.com/Netflix/chaosmonkey), [Chaos Mesh](https://chaos-mesh.org/), [LitmusChaos](https://litmuschaos.io/), [AWS Fault Injection Service](https://docs.aws.amazon.com/fis/latest/userguide/what-is.html), [Toxiproxy](https://github.com/Shopify/toxiproxy), [tc-netem](https://man7.org/linux/man-pages/man8/tc-netem.8.html)
- [Kubernetes PodDisruptionBudgets](https://kubernetes.io/docs/tasks/run-application/configure-pdb/)
