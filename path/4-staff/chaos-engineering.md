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

### How faults are actually injected

Knowing the mechanism tells you what a tool can break by accident and what it can't simulate.

- **Network faults** in Kubernetes tools are applied inside the target pod's network namespace by a privileged per-node daemon (Chaos Mesh's `chaos-daemon`), using `tc` with the kernel's netem qdisc for delay, loss and corruption, and iptables or ipsets for partitions ([Chaos Mesh network chaos](https://chaos-mesh.org/docs/simulate-network-chaos-on-kubernetes/)). Netem needs the `sch_netem` kernel module. The fault applies to everything leaving that interface, so a "delay to the database" experiment needs a target filter, or it slows health checks and DNS too.
- **Pod and process faults** are API calls (delete a pod) or signals (`SIGKILL` to the container's process). Deleting a pod goes through graceful termination; killing the process doesn't. They test different things.
- **Resource stress** runs a stressor (CPU spinners, memory allocators) inside the target's cgroup, so it competes for the same limits; it tests throttling and eviction, not the app's own bugs.
- **I/O faults** either sit in the file path (a FUSE layer that delays or fails calls) or work at the block device; the former can't simulate a slow disk underneath the page cache, the latter can.
- **Zone faults** in the cloud are a bundle of symptoms. AWS FIS's "AZ Availability: Power Interruption" scenario combines loss of zonal compute (EC2, EKS, ECS), no rescaling in that zone, subnet connectivity loss, RDS and ElastiCache failover and unresponsive EBS volumes; by default it injects for 30 minutes, then injects recovery symptoms for another 30 ([FIS AZ scenario](https://docs.aws.amazon.com/fis/latest/userguide/az-availability-scenario.html)).
- **Region evacuation** is usually simulated, not injected. Netflix's Chaos Kong exercises shift customer traffic out of a region and watch the aggregate business metric (stream starts per second), rather than turning a region off; the InfoQ article by Netflix's chaos team describes this trade-off between realism and risk ([InfoQ: chaos engineering](https://www.infoq.com/articles/chaos-engineering/)). Their later Project Nimble work cut region evacuation from about 50 minutes to 8 by keeping pre-provisioned "dark" capacity ([Netflix: Project Nimble](https://netflixtechblog.com/project-nimble-region-evacuation-reimagined-d0d0568254d4)).

### Static stability: what you're usually testing for

AWS describes a **statically stable** system as one that keeps working when a dependency is impaired: it may not see updates the dependency would have delivered, but everything it was doing before keeps working ([static stability using AZs](https://aws.amazon.com/builders-library/static-stability-using-availability-zones/)). In practice:

- Capacity is pre-provisioned so losing a zone doesn't require launching instances (the control plane you'd need to launch them may be the thing that's broken).
- Data planes cache config and credentials and keep using the last good version when the control plane is down.
- Good experiments test exactly these: block the control plane (Kubernetes API, the cloud's provisioning API, the config service, the identity provider) and check that serving traffic continues.

### Gray failure: the experiments most programmes skip

Microsoft's paper on gray failure argues that the hard failures in cloud systems aren't clean crashes but partial ones, and that their key feature is **differential observability**: the system's failure detectors don't notice a problem that applications are suffering from ([Gray failure, HotOS 2017](https://www.microsoft.com/en-us/research/publication/gray-failure-achilles-heel-cloud-scale-systems/)). A node whose health check passes while its disk is slow, a switch dropping 2% of packets, one replica answering in 2 seconds.

- Kill-based experiments never test this, because a dead thing is easy to detect. Latency, partial packet loss, one slow replica and one bad host in a pool are the experiments that find gray-failure gaps.
- The usual finding is that health checks measure "the process responds" rather than "the dependency path works", and that load balancers keep sending traffic to a slow-but-alive backend. Outlier detection (eject hosts whose error or latency is much worse than their peers) is the common fix.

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

An experiment brief, kept short enough that people actually write it (example):

```text
Hypothesis: with 300 ms added latency to the recommendations service for 10% of checkout pods,
            checkout success rate stays above 99.5% and p99 stays under 800 ms.
Scope:      namespace checkout, label canary-chaos=true (10% of pods), production, 15 minutes.
Stop:       checkout success < 99.3% for 2 minutes, or any page. Auto-abort in the tool; manual
            abort = `kubectl delete networkchaos reco-latency -n checkout`.
Before:     on-call informed, no deploys in flight, dashboards open, abort tested in staging.
Expected:   the client times out at 200 ms and serves the cached fallback.
Learned:    (filled in after) what happened, what surprised us, actions with owners.
```

## Failure scenarios

1. **The experiment becomes the incident.** A latency experiment scoped to "one service" hits a shared sidecar, and every service on those nodes slows down. No stop condition was set. Fix: scope by label and verify scope before injecting, stop conditions on the SLI, and a single kill switch.
2. **Failover works, fail-back doesn't.** The team tests region failover every quarter but never fails back. The real event needs a fail-back under load and replication runs the wrong way. Fix: test the full cycle.
3. **Fallback path is broken.** The design says the recommendation service is optional. Experiments kill it and the page times out because the client waits 30 seconds before using the fallback. Fix: fail fast, timeouts based on the latency budget, test with latency, not just errors.
4. **Retry storm found the hard way.** Killing one database replica causes every client to reconnect at once and overload the others. Fix: jittered reconnects, connection limits, and the experiment repeated until it's boring.
5. **Findings ignored.** A game day finds that runbooks are wrong and the DR region lacks capacity. Six months later the same findings appear. Fix: findings tracked with owners and reviewed by leadership like postmortem actions.

6. **The control plane experiment that wasn't.** A team tests "Kubernetes API down" by scaling the API server deployment in staging, but their staging uses a managed control plane, so nothing changed and the experiment passed. In a real control-plane outage, their operator crash-looped because it exited when it couldn't reach the API, and took webhooks down with it. Fix: verify the fault actually happened (watch the API become unreachable from a pod) before trusting a pass.
7. **Zone test passes, real zone loss doesn't.** The game day drained one zone's nodes, which tested pod rescheduling. The real event was a partial zone failure: nodes up, network to one zone's database replica slow. Health checks passed, so nothing failed over. Fix: test gray failures (latency, partial loss) as well as clean losses, and make health checks reflect dependencies' latency.

## Interview questions

1. You're asked to start a chaos engineering programme at a company that has never done it. What are your first 90 days? `hard`

   <details>
   <summary>Answer</summary>

   First, make it safe and useful, not impressive. Pick steady-state metrics (the SLIs) and make sure they're reliable. Choose two or three services with strong owners and known risks from past incidents. Run tabletop exercises and staging experiments first. Then a small production game day on one service with stop conditions and everyone watching. Fix what's found and publicise the results, including the fixes. By 90 days: a repeatable experiment template, a kill switch, a schedule, and a findings tracker. Expand to failure domains (zone, dependency latency) only after that.

   </details>

2. How do you limit blast radius when experimenting in production? `hard`

   <details>
   <summary>Answer</summary>

   Start small and grow: one instance, then a percentage of traffic or one cell, then a zone. Automatic stop conditions on the SLI that abort and roll back the fault. A tested kill switch for all experiments. Scope faults precisely and verify the scope before injecting. Avoid busy periods and coordinate with on-call. Respect PDBs and quorum. And have a hypothesis: if you expect it to fail badly, fix it first rather than proving it in production.

   </details>

3. Which experiments give the most value per hour spent? `hard`

   <details>
   <summary>Answer</summary>

   Latency injection on dependencies, because slow dependencies cause most cascading failures and are rarely tested. Zone loss, because most architectures claim to survive it and many haven't verified capacity and failover. Control-plane loss (Kubernetes API, DNS, identity, config service) while the data plane should keep running. And recovery tests: cold start, cache flush, fail-back. Killing random pods is a good start but stops finding much once services are stateless.

   </details>

4. A team says their service is too critical for chaos experiments. How do you respond? `hard`

   <details>
   <summary>Answer</summary>

   That's the strongest reason to do it, but on their terms. The failures will happen anyway, at a time nobody chose. Start with a tabletop: walk through what happens when each dependency is slow or down. Then staging. Then production experiments with very small scope, during business hours, with the team present and a stop condition. Share results from other teams that found real problems. Leadership support helps, but forcing it on an unwilling team usually produces a bad game day and a programme that gets cancelled.

   </details>

5. How do you measure whether a chaos programme is working? `hard`

   <details>
   <summary>Answer</summary>

   Outcomes, not experiment counts: weaknesses found and fixed, incidents where a tested failure mode was handled automatically, reduced time to recover in failovers, and the share of critical failure domains verified in the last quarter. Also track finding closure rate and time. If findings aren't fixed, the programme is just producing reports.

   </details>

6. Design a game day for a region failover of a payments service. `hard`

   <details>
   <summary>Answer</summary>

   Define the goal and steady state: payment success rate and latency, no double charges, no lost transactions. Hypothesis: we can move all traffic to the secondary region within the RTO with no data loss beyond the RPO. Prep: capacity check in the secondary, runbook review, rollback plan, comms to support and partners, stop conditions on success rate. Run: start with a small share of traffic, then all, while measuring. Include fail-back. Watch for reconciliation issues, idempotency of retried payments, third-party allowlists that only include primary region IPs, and DNS TTLs. Afterwards: findings with owners, and update the runbook with what actually happened.

   </details>

7. What's the difference between chaos engineering and testing? `hard`

   <details>
   <summary>Answer</summary>

   Tests check known behaviour against expected results, usually before release. Chaos experiments explore how the whole system, including people and processes, behaves under real-world conditions in production-like environments, to find unknown weaknesses. They complement each other: once a chaos experiment finds a weakness and it's fixed, the check should become a regular automated test or continuous experiment so it stays fixed.

   </details>

8. An experiment caused a customer-facing incident. What now? `hard`

   <details>
   <summary>Answer</summary>

   Treat it as an incident: stop the experiment, mitigate, communicate, then write a blameless postmortem. Two sets of findings: the system weakness the experiment found (which was real and would have happened eventually), and the experiment's safety failures (scope, stop conditions, timing). Fix both. Don't cancel the programme; tighten its safety rails and share what was learned. Hiding it would destroy trust in the programme faster than the incident did.

   </details>

9. What's the difference between killing a pod and killing its process, as a chaos experiment? `hard`

    <details>
    <summary>Answer</summary>

    Deleting a pod goes through the API: the pod is removed from endpoints, `preStop` runs, the app gets `SIGTERM` and a grace period. It tests graceful shutdown, rescheduling and the endpoint-removal race. Killing the process with `SIGKILL` (or a node losing power) gives no warning: in-flight requests are cut, connections reset, nothing is flushed, and the container restarts in place under the same pod. It tests crash recovery, client retries and idempotency, and whether anything relied on a clean shutdown (buffers flushed on exit, leases released). Real failures include both, so a programme should run both, and the hypothesis should say which one it's testing.

    </details>

10. Design an experiment to check that your services survive the Kubernetes API server being unavailable for 30 minutes. `hard`

    <details>
    <summary>Answer</summary>

    Hypothesis: running workloads keep serving with SLIs in range for 30 minutes without API server access; no new deploys or scaling happen, which is accepted. Scope: a staging cluster with production-like add-ons first, because blocking the API is cluster-wide. Inject by blocking traffic to the API endpoint from nodes and pods (a network policy or security group change), not by scaling something that may not be the real control plane, and verify from a pod that the API is unreachable. Watch: SLIs, pod restarts, and specifically components that talk to the API: operators, ingress controllers, service mesh control planes, admission webhooks, anything reading secrets or ConfigMaps at runtime. Common findings: controllers that exit and crash-loop, sidecars that need the API to start, readiness that depends on it. Then repeat in a production cell with a short duration and a tested abort.

    </details>

11. Your chaos programme keeps finding problems, but they don't get fixed. What do you change? `hard`

    <details>
    <summary>Answer</summary>

    Treat findings exactly like postmortem action items: an owner, a priority based on likely impact, a due date, and a review at the same forum that reviews incident actions, with leadership looking at the overdue list. Re-run the experiment as the acceptance test for the fix, so "done" means the hypothesis now holds. Make the cost visible: a finding is a future incident whose date you don't know, so estimate impact in the same terms as incidents (minutes of SLO budget). Run fewer, better-chosen experiments if the backlog is growing faster than it's being fixed, and prioritise experiments that verify fixes from real incidents, since those have the most organisational support.

    </details>

12. What's static stability, and how would you test for it? `hard`

    <details>
    <summary>Answer</summary>

    A statically stable system keeps doing what it was doing when a dependency is impaired, especially a control plane: it may not pick up new configuration, but it keeps serving. Designs that achieve it pre-provision capacity across zones instead of relying on launching instances during a failure, and cache config and credentials in the data plane. To test it, impair the control planes one at a time while measuring serving SLIs: the cloud provisioning API (deny the instance-launch permission in a test account), the Kubernetes API, the config and feature-flag service, the secrets manager, the identity provider. Anything that stops serving, or that would need to launch capacity to survive a zone loss, is a finding.

    </details>

13. One host in a pool of 50 is slow but passes health checks. How would you design an experiment around that, and what would you expect to find? `hard`

    <details>
    <summary>Answer</summary>

    That's a gray failure: the failure detector (health check) and the clients disagree. Experiment: add 500 ms latency with netem on one production host (or 2% packet loss), scoped by host, for 15 minutes, with a stop condition on the service's p99 and error SLI. Hypothesis: the load balancer or client-side balancing detects the outlier and shifts traffic away within a minute, and p99 for the service stays within SLO. Typical findings: round-robin balancing keeps sending 2% of traffic to the slow host, so p99 is ruined while averages look fine; retries land on the same host; the health check hits a static endpoint that doesn't touch the slow path. Fixes: least-outstanding-requests balancing, outlier ejection in the proxy or mesh, health checks that exercise the real dependency path, and alerting on per-host latency outliers.

    </details>

## Links

- [Principles of Chaos Engineering](https://principlesofchaos.org/)
- Tools: [Chaos Monkey](https://github.com/Netflix/chaosmonkey), [Chaos Mesh](https://chaos-mesh.org/), [LitmusChaos](https://litmuschaos.io/), [AWS Fault Injection Service](https://docs.aws.amazon.com/fis/latest/userguide/what-is.html), [Toxiproxy](https://github.com/Shopify/toxiproxy), [tc-netem](https://man7.org/linux/man-pages/man8/tc-netem.8.html)
- [Kubernetes PodDisruptionBudgets](https://kubernetes.io/docs/tasks/run-application/configure-pdb/)
