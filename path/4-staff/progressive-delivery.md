# CI/CD and progressive delivery at scale

The [intermediate CI/CD page](../2-intermediate/cicd.md) covers pipelines, deployment strategies and rollbacks. At staff level the question is: how do hundreds of teams ship many times a day without a bad change reaching everyone at once? Most large outages start with a change, and many of the worst were config or data changes that skipped the safety a code release would have had. This page covers how staged rollouts, canary analysis and feature flags work, and how they fail.

## How it works underneath

### Why changes cause outages

- Google's SRE workbook defines canarying as "a partial and time-limited deployment of a change in a service and its evaluation". The part that gets the change is the canary; the rest is the control ([canarying releases](https://sre.google/workbook/canarying-releases/)).
- The examples to know, all from primary postmortems:
  - **Cloudflare, 2 July 2019:** a WAF rule with a regular expression that backtracked enormously was deployed globally at once, exhausted CPU on HTTP serving across the network, and caused a 27-minute outage. Deploying WAF rules "quickly and globally" was a deliberate feature ([Cloudflare](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/)).
  - **CrowdStrike, 19 July 2024:** a Rapid Response Content update for the Windows sensor, released at 04:09 UTC, crashed Windows hosts. Among the fixes: "a staggered deployment strategy for Rapid Response Content ... starting with a canary deployment" ([CrowdStrike PIR](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/)).
  - **Google Cloud, 12 June 2025:** a Service Control code change went through a region-by-region rollout, but the failing path only ran when a particular policy change arrived. That policy data, with blank fields, replicated globally within seconds and hit a null pointer. The code "did not have appropriate error handling nor was it feature flag protected". During recovery, restarting tasks caused a herd effect on Spanner because there was no randomised exponential backoff ([Google Cloud incident report](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW)).
- The pattern: **code** had staged rollout; **config, data or content** didn't. At staff level you're expected to treat every change that can break production as a deploy, with the same staging, canarying and rollback.

### Staged rollouts

- Deploy in waves that grow: one canary instance or cell, then one zone, then one region, then the rest. Each wave waits long enough for problems to show (bake time) and has automatic checks before the next.
- Waves should follow **failure domains**, so a bad change is stopped while it's still inside one zone or cell. Don't deploy to every region's first zone at once.
- Rolling back must be faster and safer than rolling forward, and tested. For databases, that means schema changes in expand-and-contract steps, each one compatible with both the old and new code.
- In Kubernetes, a Deployment that stops making progress for `progressDeadlineSeconds` (default 600) gets a `ProgressDeadlineExceeded` condition, but **Kubernetes takes no other action**: nothing rolls back unless your tooling does it ([Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)).

### Canary analysis

- Compare the canary against a **control** running the old version at the same time, on the same kind of traffic, not against last week's baseline. Time-of-day effects and traffic mix changes will fool a before/after comparison.
- Because the canary is a small slice of traffic, its errors barely move the overall error rate. Look at metrics **split by version** ([canarying releases](https://sre.google/workbook/canarying-releases/)).
- Choose a few metrics that indicate user harm (error rate, latency for the main endpoints, crash rate) and set thresholds before the rollout. Too many metrics and you get false alarms that people learn to override.
- The canary needs enough traffic for the difference to be statistically meaningful. A canary that serves 50 requests in 10 minutes can't tell 0.1% errors from 1%.
- Tools: [Argo Rollouts](https://argo-rollouts.readthedocs.io/en/stable/features/canary/) uses `setWeight` and `pause` steps and runs `AnalysisTemplate`s (Prometheus queries with success conditions and a `failureLimit`) between steps ([analysis](https://argo-rollouts.readthedocs.io/en/stable/features/analysis/)). [Flagger](https://docs.flagger.app/usage/how-it-works) shifts traffic in `stepWeight` steps up to `maxWeight`, checking metrics each `interval` and rolling back after `threshold` failed checks.

### Feature flags

- A flag separates **deploy** (the code is on the servers) from **release** (users get the behaviour). You can turn a feature on for internal users, then 1% of customers, then one region, and turn it off in seconds without a deploy.
- Flags are themselves config, so a flag change can break production exactly like a deploy. Large flag changes deserve the same staging and monitoring.
- Flags create debt: every flag doubles the states your code can be in. Give each flag an owner and an expiry, and remove it after full rollout. [OpenFeature](https://openfeature.dev/) is a vendor-neutral API for flag evaluation.
- The flag system must fail safe: if it's unavailable, services should keep using the last known values, not default every flag to off (or on).

### Measuring delivery

- DORA uses five metrics: change lead time, deployment frequency and failed deployment recovery time (throughput), and change fail rate and deployment rework rate (instability) ([DORA metrics](https://dora.dev/guides/dora-metrics/)).
- Use them to see whether safety work is making delivery slower, and to argue for investment. Don't use them to rank teams.

### Pipelines at scale

- **Hermetic builds:** the same commit builds the same artifact on any machine ([SRE book, release engineering](https://sre.google/sre-book/release-engineering/)). Build once and promote the same artifact (by digest) through environments; never rebuild for production.
- **Supply chain:** sign artifacts and record provenance so you can prove what's running and where it came from ([SLSA](https://slsa.dev/)).
- **Flaky tests** are a reliability problem: if the pipeline is red half the time, people learn to bypass it. Track flake rates and quarantine flaky tests with an owner.
- **The deploy system is tier 0.** If it's down, you can't ship the fix. It needs its own SLOs, a break-glass path, and must not depend on the services it deploys.

## Debug commands and what to look for

| Question | Command | What to look for |
| -------- | ------- | ---------------- |
| Where is a Deployment rollout? | `kubectl rollout status deploy/<name> --timeout=10m`, `kubectl get deploy <name> -o jsonpath='{.status.conditions}'` | `ProgressDeadlineExceeded`, unavailable replicas |
| What changed? | `kubectl rollout history deploy/<name>`, `kubectl diff -f <manifest>` | The revision and image digest actually running |
| Roll back a Deployment | `kubectl rollout undo deploy/<name> --to-revision=<n>` | Confirm the old ReplicaSet scales back up and errors drop |
| Where is an Argo rollout? | `kubectl argo rollouts get rollout <name> --watch` | Current step, weight, analysis runs and their results |
| Stop or advance it | `kubectl argo rollouts abort <name>`, `kubectl argo rollouts promote <name>`, `kubectl argo rollouts undo <name>` | Abort sends traffic back to stable |
| Why did analysis fail? | `kubectl get analysisrun -o yaml` | Which metric failed, its measured values, and whether the query returned data at all |
| Is the canary different? | Error rate and latency **by version label**, e.g. `sum by (version) (rate(http_requests_total{code=~"5.."}[5m])) / sum by (version) (rate(http_requests_total[5m]))` | Canary worse than control; also zero canary traffic (routing broken) |
| Was it a config or flag change? | Audit log of the config and flag systems, correlated with the error start time | A change that went everywhere at once |

## Failure scenarios

1. **Global config push.** A config change skips the staged pipeline because "it's just config". It's invalid in a way the validator doesn't check, and every region crashes at once. Fix: config goes through the same waves, canaries and automated rollback as code; validators test the consuming binary, not just the schema.
2. **Canary passes, rollout fails.** The bug only triggers on a rare request type, or after a cache expires an hour later, or only under the full load of a region. Fix: bake times long enough for slow failures, canaries that get representative traffic, and per-wave checks, not just the first canary.
3. **Analysis that can't fail.** The Prometheus query in the analysis template returns no data because of a label change, and the tool treats "no data" as success. Fix: treat empty results as failure, and test the analysis by deploying a known-bad version in staging.
4. **Rollback doesn't work.** The new version ran a database migration that the old version can't read. Rolling back breaks things further. Fix: expand-and-contract migrations, and rollback tests in the pipeline.
5. **Deploy system outage during an incident.** The deploy pipeline depends on the artifact registry and the identity provider, both of which are down. You can't ship the fix. Fix: break-glass deploy path, cached artifacts, and dependency review of the deploy system itself.
6. **Herd on restart after a bad rollout.** Thousands of tasks restart at once after the fix and overload a shared dependency, as in Google Cloud's June 2025 incident. Fix: randomised exponential backoff on startup, and throttled restarts.

## Interview questions

1. Design the deployment system for a company with 300 services in 8 regions.

   <details>
   <summary>Answer</summary>

   Clarify: how often teams ship, what counts as a change (code, config, flags, data), and the availability target. Then: build once, promote the same signed artifact by digest. Waves follow failure domains: canary in one cell or zone, one zone, one region, then regions in batches, never all at once. Each wave has a bake time and automated analysis comparing canary to control on a few user-facing metrics split by version, with automatic rollback. The same system handles config and flag changes. Global freeze and break-glass controls. The deploy system has its own SLO and doesn't depend on the services it deploys. Measure with DORA metrics so we can see whether safety is slowing teams down.

   </details>

2. What made the Cloudflare 2019, CrowdStrike 2024 and Google Cloud 2025 outages so large, and what's the common fix?

   <details>
   <summary>Answer</summary>

   Each change reached everything at once. Cloudflare deployed a WAF rule globally by design; CrowdStrike pushed content to its whole Windows sensor base; Google's code had been rolled out region by region, but the triggering policy data replicated globally in seconds, and the new code path had no feature flag and no error handling. The common fix is to treat config, content and data changes as deploys: staged by failure domain, canaried, with automated checks and fast rollback, and to put new code paths behind flags so they can be enabled gradually.

   </details>

3. How do you decide whether a canary is healthy?

   <details>
   <summary>Answer</summary>

   Compare it with a control running the old version at the same time, on similar traffic, split by version. Pick a small set of metrics that reflect user harm (error rate, latency on key endpoints, crashes) and decide thresholds ahead of time. Make sure the canary gets enough traffic for a difference to be meaningful; with too little, you'll pass bad builds or flag good ones at random. Treat missing data as a failure. And give it enough time for slow failures (memory leaks, cache expiry, daily jobs).

   </details>

4. Your canary analysis has a 20% false-positive rate and engineers routinely override it. What do you do?

   <details>
   <summary>Answer</summary>

   Overridden checks are worse than none, because they teach people to ignore real failures. I'd look at the failed analyses: usually too many metrics, thresholds set without looking at normal variance, before/after comparisons instead of canary vs control, or too little canary traffic. Cut to a few metrics, compare against a concurrent control, set thresholds from historical noise, and increase canary traffic or duration. Track override rate as a metric and review each override like a near-miss.

   </details>

5. How do you make database schema changes safe in a continuous delivery world?

   <details>
   <summary>Answer</summary>

   Expand and contract. Add the new column or table first, in a deploy that changes no code paths (expand). Deploy code that writes both old and new and reads old. Backfill. Switch reads to new. Stop writing old. Finally remove the old column (contract), much later. Every step is backward compatible with the previous code version, so any single deploy can be rolled back. Large backfills are throttled jobs with their own monitoring. Never combine a destructive migration with a code change in one deploy.

   </details>

6. What are the risks of feature flags at scale and how do you manage them?

   <details>
   <summary>Answer</summary>

   Flag changes are production changes but often bypass review and staging. Old flags pile up and multiply code paths nobody tests. The flag service becomes a dependency of every request. And combinations of flags create states no one tested. Manage them by treating flag changes like deploys (audit log, staged rollout by percentage and region, monitoring), giving each flag an owner and expiry with automated reminders, caching last-known values so the flag service failing doesn't change behaviour, and using a standard API such as OpenFeature so you can change providers.

   </details>

7. A team wants to skip the canary stage for an urgent security fix. What do you say?

   <details>
   <summary>Answer</summary>

   Speed and safety aren't a binary. I'd offer a faster path, not no path: a shorter bake time per wave, more waves in parallel, but still a canary first and automated rollback on. A broken security fix deployed everywhere at once is its own outage. If the vulnerability is being actively exploited and the risk of waiting is higher, the incident commander can approve a faster rollout, with people watching, and we write down the decision. Afterwards, check whether the normal pipeline is too slow for urgent fixes and fix that.

   </details>

8. How would you measure whether your deploy safety investment is working?

   <details>
   <summary>Answer</summary>

   Track change fail rate and failed deployment recovery time (did fewer changes cause incidents, and did we recover faster?), alongside lead time and deployment frequency to make sure we didn't buy safety by slowing everyone down. Add the share of incidents caused by changes, and of those, how many were caught at the canary or first wave versus reaching everyone. Track automated rollbacks and overrides. The goal is fewer large-blast-radius incidents, not zero incidents.

   </details>

9. After a bad rollout is fixed, the restart of thousands of tasks overloads a shared database. How do you prevent that?

   <details>
   <summary>Answer</summary>

   Startup is a load event. Tasks should use randomised exponential backoff when their dependencies fail at startup, and the rollout or restart should be rate-limited so not every task restarts at once. Dependencies should have admission control so they shed excess load instead of falling over. Caches that need warming should warm gradually. Google's June 2025 report describes exactly this herd effect on Spanner during recovery, made worse by missing backoff.

   </details>

## Links

- Google SRE: [canarying releases](https://sre.google/workbook/canarying-releases/), [release engineering](https://sre.google/sre-book/release-engineering/)
- Tools: [Argo Rollouts canary](https://argo-rollouts.readthedocs.io/en/stable/features/canary/), [Argo Rollouts analysis](https://argo-rollouts.readthedocs.io/en/stable/features/analysis/), [Flagger](https://docs.flagger.app/usage/how-it-works), [OpenFeature](https://openfeature.dev/), [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)
- [DORA metrics](https://dora.dev/guides/dora-metrics/), [SLSA](https://slsa.dev/)
- Postmortems: [Cloudflare, July 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/), [CrowdStrike, July 2024](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/), [Google Cloud, June 2025](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW)
