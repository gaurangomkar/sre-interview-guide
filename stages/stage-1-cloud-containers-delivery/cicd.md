# CI/CD

Most outages start with a change. A good pipeline makes changes small, tested and easy to undo.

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
2. Why is rolling back a database migration hard, and how do you design around it?
3. How do you catch a bad release in the first five minutes?
4. Where should CI get cloud credentials from?

## Links

- [GitHub Actions docs](https://docs.github.com/en/actions).
- [Argo CD](https://argo-cd.readthedocs.io/en/stable/), [Flux](https://fluxcd.io/).
- [SRE Workbook: canarying releases](https://sre.google/workbook/canarying-releases/).
