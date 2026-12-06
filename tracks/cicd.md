# CI/CD track: zero to staff

From your first pipeline to designing progressive delivery for hundreds of services. Most outages start with a change, so this is one of the most important tracks for an SRE.

**Total time:** roughly 6-8 weeks part-time from zero; 2-3 weeks for steps 6-8 if you already own a deploy pipeline.
**You need:** a GitHub or GitLab account, Docker, and kind for the Kubernetes steps.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Git](../path/1-beginner/git.md) and [shell scripting](../path/1-beginner/shell.md) | 1 | 10-15 h |
| 2 | [Containers](../path/2-intermediate/containers.md) | 2 | 6-8 h |
| 3 | [CI/CD: pipelines in GitHub Actions, GitLab CI and Jenkins](../path/2-intermediate/cicd.md) | 2 | 6-8 h |
| 4 | [Kubernetes operations](../path/2-intermediate/kubernetes-ops.md): rollouts, probes and rollbacks | 2 | 6-8 h |
| 5 | [Lab 06: bad deploy and rollback](../labs/06-bad-deploy-rollback/README.md) | 2 | 1 h |
| 6 | [Observability](../path/2-intermediate/observability.md) and [SLOs](../path/2-intermediate/slos.md): knowing whether a deploy worked | 2 | 8-10 h |
| 7 | [Progressive delivery at scale](../path/4-staff/progressive-delivery.md) | 4 | 12-15 h |
| 8 | [Security and supply chain](../path/4-staff/security-and-supply-chain.md): SBOMs, signing and provenance | 4 | 6-8 h |

## Step by step

### 1. Git and shell

- **Prerequisites:** the [Linux track](linux.md) steps 1-4.
- **You'll learn:** branches, pull requests, merges and reverts; scripts that fail loudly.
- **Checkpoint:** you can revert a bad merge on `main` and explain the difference between revert and reset.

### 2. Containers

- **Prerequisites:** step 1.
- **You'll learn:** images, layers, tags versus digests, multi-stage builds, signals and PID 1.
- **Checkpoint:** a small, non-root, multi-stage image that shuts down cleanly on `docker stop`.

### 3. CI/CD

- **Prerequisites:** steps 1-2.
- **You'll learn:** CI, artifacts, deployment strategies, rollback, expand and contract migrations, feature flags, secrets, GitOps; the same pipeline in GitHub Actions, GitLab CI and Jenkins.
- **Checkpoint:** the page's labs 1-4: lint, test, build and push an image tagged with the SHA, deploy, and gate production behind an approval.

### 4. Kubernetes rollouts

- **Prerequisites:** step 3 and the [Kubernetes track](kubernetes.md) to step 3.
- **You'll learn:** rolling update settings, readiness probes, `rollout status`, `rollout undo`.
- **Checkpoint:** a deploy job that fails when the rollout stalls.

### 5. Lab 06

- **Prerequisites:** step 4.
- **You'll practise:** correlating errors with a deploy, rolling back first, and fixing a probe that tested the wrong thing.
- **Checkpoint:** `check.sh` passes, and you can explain why you rolled back before debugging.

### 6. Knowing whether a deploy worked

- **Prerequisites:** step 5.
- **You'll learn:** RED metrics, deploy markers, SLOs and error budgets as a release gate.
- **Checkpoint:** a dashboard that shows error rate and latency by version, with deploys marked.

### 7. Progressive delivery at scale

- **Prerequisites:** step 6.
- **You'll learn:** staged rollouts, canary analysis and how much traffic a canary needs, how AWS structures pipelines, feature flags, rollback versus roll forward, DORA metrics, pipelines at scale.
- **Checkpoint:** the page's interview questions, including designing a rollout for a config change that reaches every region.

### 8. Supply chain

- **Prerequisites:** step 7.
- **You'll learn:** SBOMs, build provenance, signing images, verifying at admission.
- **Checkpoint:** you can explain how you'd prove which source commit produced the image running in production.

## You've finished the track when

- You can build a pipeline from scratch in any of the three common CI tools.
- You can deploy safely: small changes, automated checks, one-command rollback.
- You can design canary analysis and staged rollouts with numbers.
- You can secure the pipeline itself.
