# Glossary

Short definitions for terms used across the guide. Where a stage page covers the term properly, the entry links to it.

| Term | Meaning |
|---|---|
| **Availability** | The share of time, or of requests, where a service did what users needed. Say which one you mean; they give different numbers. |
| **Backoff (exponential)** | Waiting longer after each failed retry (1 s, 2 s, 4 s...). Always pair it with jitter. See [distributed systems](stages/stage-3-distributed-systems/distributed-systems.md). |
| **Backpressure** | A slow consumer telling producers to slow down, instead of buffering until it runs out of memory. |
| **Blast radius** | How much breaks if one thing fails or one change goes wrong. Cells, canaries and staged rollouts exist to keep it small. |
| **Blameless postmortem** | A write-up of an incident that asks why the system allowed a mistake, not who made it. See [incidents and on-call](stages/stage-2-reliability-operations/incidents-and-oncall.md). |
| **Blue-green deploy** | Two full environments; switch traffic from the old (blue) to the new (green) in one step. Rollback is switching back. |
| **Burn rate** | How fast you're using the error budget compared with using it evenly over the SLO window. A burn rate of 1 spends exactly the whole budget by the end of the window. See [SLOs](stages/stage-2-reliability-operations/slos.md). |
| **Canary** | Releasing to a small slice of servers or traffic first and comparing it with the rest before going further. |
| **Capacity planning** | Forecasting demand and making sure there are enough resources, with headroom, before you need them. See [capacity planning](stages/stage-4-senior-staff/capacity-planning.md). |
| **Cardinality** | The number of distinct time series a metric produces. A label holding user IDs or request IDs can turn one metric into millions of series. |
| **Cascading failure** | One part failing pushes load onto others until they fail too. Retries without backoff are a common cause. |
| **cgroups** | The Linux kernel feature that limits and accounts CPU, memory and I/O for a group of processes. Container memory limits are cgroup limits. |
| **Chaos engineering** | Breaking things on purpose, with a hypothesis and an abort condition, to find weaknesses before users do. See [chaos and game days](stages/stage-4-senior-staff/chaos-and-gamedays.md). |
| **Circuit breaker** | Stops calling a dependency that keeps failing, and tries again later, so callers fail fast instead of piling up. |
| **CrashLoopBackOff** | A Kubernetes pod status: the container keeps exiting, and the kubelet waits longer between each restart. It's a symptom, not a cause. See [lab 04](labs/04-crashloopbackoff/). |
| **D state** | Uninterruptible sleep. A process waiting in the kernel, usually on I/O, that can't be killed until the wait ends. It counts towards load average. |
| **DORA metrics** | Deploy frequency, lead time for changes, change failure rate and time to restore service. From the [DORA research programme](https://dora.dev/). |
| **Drift** | The difference between what your infrastructure code says and what's actually running, usually from manual changes. |
| **Error budget** | 100% minus the SLO. The amount of unreliability you can spend on releases, experiments and bad luck in a window. |
| **Error-budget policy** | An agreed document saying what happens when the budget runs out, such as freezing risky launches. Without it, an SLO is just a number on a dashboard. |
| **Fail open / fail closed** | When a check (auth, rate limit) can't be done, either allow the request (open) or deny it (closed). Which one is right depends on what you're protecting. |
| **Game day** | A planned exercise where a team handles a simulated or real-but-controlled failure, to practise the response. |
| **Golden signals** | Latency, traffic, errors and saturation. From the [Google SRE book](https://sre.google/sre-book/monitoring-distributed-systems/). |
| **Idempotency** | Doing an operation twice has the same effect as doing it once. Needed for anything that's retried, especially payments. |
| **Incident commander (IC)** | The person running an incident response. They coordinate and decide; they don't debug. |
| **Inode** | The filesystem structure that holds a file's metadata and block pointers, but not its name. A filesystem can run out of inodes while it still has free space. See [lab 02](labs/02-disk-full-inodes/). |
| **Jitter** | Randomness added to retry delays so that clients that failed together don't retry together. |
| **Little's law** | Items in a system = arrival rate × time each spends in it. Used to size concurrency, queues and connection pools. |
| **Load average** | On Linux, the average number of tasks that are runnable or in D state, over 1, 5 and 15 minutes. |
| **MTTR / MTTD** | Mean time to restore (or repair) / mean time to detect. Useful for trends, misleading for single incidents. |
| **NALSD** | Non-abstract large system design: Google's name for designing a system with real numbers (machines, bandwidth, storage). See [NALSD](stages/stage-3-distributed-systems/nalsd.md). |
| **Namespaces (Linux)** | The kernel feature that gives a process its own view of PIDs, mounts, network, users and hostnames. Containers are processes with namespaces plus cgroups. |
| **OOMKill** | The kernel's out-of-memory killer ending a process, either because the whole machine is out of memory or a cgroup hit its limit. Kubernetes shows exit code 137 and reason `OOMKilled`. See [lab 03](labs/03-memory-leak-oomkill/). |
| **On-call** | Being the person paged when something breaks. Healthy rotations have enough people, few pages per shift, and time to fix causes. |
| **Production Engineer (PE)** | Meta's title for the role closest to SRE. Interviews weigh Linux internals and coding. See the [Meta page](companies/meta.md). |
| **Quorum** | The minimum number of replicas that must agree for a read or write. With N replicas, write quorum W and read quorum R, W + R > N means reads see the latest write. |
| **RED method** | Rate, errors, duration: the three things to measure for every service. |
| **Readiness / liveness probe** | Kubernetes health checks. Readiness decides if a pod gets traffic; liveness decides if it gets restarted. A liveness probe that checks a dependency can restart healthy pods during someone else's outage. |
| **Rollback** | Returning to the previous known-good version. Usually the fastest mitigation after a bad deploy. See [lab 06](labs/06-bad-deploy-rollback/). |
| **Runbook** | Written steps for handling a specific alert or task. The good ones say how to tell if the step worked. |
| **Saturation** | How full a resource is: CPU run queue, memory, disk, connection pool. Usually the first thing to go before errors appear. |
| **SLA** | Service level agreement: a contract with customers, usually with money attached when it's missed. Set it looser than the SLO. |
| **SLI** | Service level indicator: a measurement of what users experience, usually good events divided by valid events. |
| **SLO** | Service level objective: the target for an SLI over a window, such as 99.9% of requests succeed over 30 days. |
| **SRE-SE / SRE-SWE** | Google's two SRE hiring tracks: Systems Engineering and Software Engineering. They interview differently. See the [FAQ](faq.md#whats-the-difference-between-the-sre-se-and-sre-swe-tracks). |
| **Thundering herd** | Many clients doing the same thing at once, such as reconnecting or refilling a cache after an outage. |
| **Toil** | Manual, repetitive, automatable work that scales with the service and has no lasting value. From the [Google SRE book](https://sre.google/sre-book/eliminating-toil/). See [toil and automation](stages/stage-4-senior-staff/toil-and-automation.md). |
| **USE method** | For every resource, check utilisation, saturation and errors. From [Brendan Gregg](https://www.brendangregg.com/usemethod.html). |
