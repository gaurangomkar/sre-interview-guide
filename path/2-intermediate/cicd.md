# CI/CD

Most outages start with a change. A good pipeline makes changes small, tested and easy to undo.

> **Staff depth:** for what happens underneath and staff-level interview questions, see [CI/CD and progressive delivery at scale](../4-staff/progressive-delivery.md).

## What to understand

- **CI:** every push runs lint, tests and a build. Fast feedback beats exhaustive tests that take an hour.
- **Artifacts:** build once, promote the same image through environments. Tag with the commit SHA, not `latest`.
- **Deployment strategies:**
  - *Rolling:* replace instances a few at a time. Default in Kubernetes.
  - *Blue-green:* run the new version alongside the old, switch traffic at once, switch back if it's bad. Costs double capacity during the switch.
  - *Canary:* send a small share of traffic to the new version, compare its error rate and latency with the old one, then widen. Needs good metrics.
- **Rollback** should be one command or one click, and practised. Database migrations make rollback hard: use expand/contract (add the new column, deploy code that writes both, backfill, then remove the old) so every step can be reversed.
- **Feature flags** separate deploy from release.
- **Secrets in CI:** use the platform's secret store or OIDC to the cloud, not long-lived keys in variables.
- **GitOps** (Argo CD, Flux): the cluster pulls desired state from Git; rollback is a revert.

## Labs

1. GitHub Actions workflow: lint, test, build image, push to a registry tagged with the SHA.
2. Deploy step to your kind/k3s cluster (or a cloud cluster). Use `kubectl rollout status` to fail the job if the rollout fails.
3. Ship a release that fails its readiness probe. Watch the rollout stall. Roll back.
4. Add a manual approval before production.
5. Optional: switch to Argo CD or Flux and roll back with a Git revert.
6. Optional: a simple canary with two Deployments behind one Service, weighted by replica count.

## Self-check questions

1. Rolling vs blue-green vs canary. When would you pick each?

   <details>
   <summary>Answer</summary>

   Rolling: replace instances a few at a time. Cheap and the default; old and new run side by side for a while, so they must be compatible. Blue-green: bring up a full new copy, switch traffic at once, keep the old one for instant rollback. Costs double capacity during the switch; good when you can't mix versions. Canary: send a small slice of traffic to the new version, compare metrics, then widen. The safest for risky changes at scale, but you need good metrics and enough traffic to make the comparison meaningful.

   </details>

2. Why is rolling back a database migration hard, and how do you design around it?

   <details>
   <summary>Answer</summary>

   Code rollback is a redeploy, but data can't be un-written: a migration that drops or renames a column destroys information the old code needs. Design around it with expand and contract. Add new columns or tables first (backwards compatible), deploy code that writes both and reads new, backfill, switch reads, and only drop the old column in a later release once you'll never roll back past that point. Every step is safe to roll back by itself.

   </details>

3. How do you catch a bad release in the first five minutes?

   <details>
   <summary>Answer</summary>

   Compare the new version against the old one on the metrics users feel: error rate, latency percentiles, saturation, and a key business metric (checkouts per minute). Do it on a canary so the comparison is like-for-like, alert or halt automatically on regression, and make the deploy marker visible on dashboards so humans can see the correlation too.

   </details>

4. Where should CI get cloud credentials from?

   <details>
   <summary>Answer</summary>

   From short-lived credentials the CI provider can mint without stored secrets: OIDC federation (GitHub Actions or GitLab CI trusting your cloud's identity provider, scoped by repo and branch) or a secrets manager. Avoid long-lived access keys stored as CI secrets: they leak, they're rarely rotated, and anyone who can edit the pipeline can read them.

   </details>

## Links

- [GitHub Actions docs](https://docs.github.com/en/actions).
- [Argo CD](https://argo-cd.readthedocs.io/en/stable/), [Flux](https://fluxcd.io/).
- [SRE Workbook: canarying releases](https://sre.google/workbook/canarying-releases/).
