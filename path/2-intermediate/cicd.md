# CI/CD

Part of the [CI/CD track](../../tracks/cicd.md). **Prerequisites:** [Git](../1-beginner/git.md), [the shell](../1-beginner/shell.md) and [containers](containers.md). **Time:** 6-8 hours with the labs.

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

## The same pipeline in three CI tools

Interviewers usually ask about whichever tool their team uses, and the job ads name GitHub Actions, GitLab CI and Jenkins more than anything else. The ideas are the same in all three. Learn them once and the syntax is a lookup.

### Words that mean the same thing

| Idea | GitHub Actions | GitLab CI | Jenkins |
| --- | --- | --- | --- |
| Pipeline definition | `.github/workflows/*.yml` | `.gitlab-ci.yml` | `Jenkinsfile` (declarative or scripted Groovy) |
| Unit of work | job, made of steps | job, grouped into stages | stage, made of steps |
| Where it runs | runner (GitHub-hosted or self-hosted) | runner (GitLab-hosted or self-managed) | controller plus agents |
| Ordering | `needs:` | `stages:` order, or `needs:` for a graph | stage order; `parallel` blocks |
| Conditions | `if:` | `rules:` | `when { }` |
| Secrets | repository/environment secrets | CI/CD variables (masked, protected) | credentials store plus `withCredentials` |
| Cloud access without stored keys | OIDC: `permissions: id-token: write` | OIDC: `id_tokens:` | plugin-dependent; usually a cloud credentials plugin or an agent's instance role |
| Manual approval | environment with required reviewers | `when: manual` (plus protected environments) | `input` step |
| Reuse | reusable workflows, composite actions | `include:`, `extends:`, CI/CD components | shared libraries |
| Caching | `actions/cache`, or `cache:` on setup actions | `cache:` | plugin or workspace reuse on the same agent |
| Test reports and files | `actions/upload-artifact` | `artifacts:` (`reports: junit:`) | `junit`, `archiveArtifacts` |

### The pipeline

All three do the same thing for a small Python service: lint and test on every push and pull request, then on `main` only, build an image tagged with the commit SHA, push it, and deploy after a human approves.

**GitHub Actions** (`.github/workflows/ci.yml`, checked with [actionlint](https://github.com/rhysd/actionlint) 1.7.12):

```yaml
name: ci
on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: "3.13"
          cache: pip
      - run: pip install -r requirements.txt ruff pytest
      - run: ruff check .
      - run: pytest -q --junitxml=report.xml
      - uses: actions/upload-artifact@v7
        if: always()
        with:
          name: test-report
          path: report.xml

  image:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v7
      - uses: docker/login-action@v4
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - uses: docker/build-push-action@v7
        with:
          push: true
          tags: ghcr.io/${{ github.repository }}:${{ github.sha }}

  deploy:
    needs: image
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: echo "deploy ghcr.io/${{ github.repository }}:${{ github.sha }}"
```

The `production` environment is where you configure required reviewers in the repository settings; the deploy job waits until someone approves. `permissions:` at the top gives every job a read-only token by default, and only the `image` job gets `packages: write`.

**GitLab CI** (`.gitlab-ci.yml`, checked against GitLab's published [CI JSON schema](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/assets/javascripts/editor/schema/ci.json)):

```yaml
stages: [test, build, deploy]

test:
  stage: test
  image: python:3.13-slim
  cache:
    key:
      files: [requirements.txt]
    paths: [.cache/pip]
  variables:
    PIP_CACHE_DIR: "$CI_PROJECT_DIR/.cache/pip"
  script:
    - pip install -r requirements.txt ruff pytest
    - ruff check .
    - pytest -q --junitxml=report.xml
  artifacts:
    when: always
    reports:
      junit: report.xml

build-image:
  stage: build
  image: docker:27
  services: [docker:27-dind]
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
  script:
    - echo "$CI_REGISTRY_PASSWORD" | docker login -u "$CI_REGISTRY_USER" --password-stdin "$CI_REGISTRY"
    - docker build -t "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA" .
    - docker push "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"

deploy:
  stage: deploy
  image: alpine:3.22
  needs: [build-image]
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
  environment: production
  script:
    - echo "deploy $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
```

A trap the schema check caught while writing this: a job can't be called `image`, because `image` is a top-level keyword (the default image for all jobs). The same goes for `services`, `cache`, `variables` and the other [global keywords](https://docs.gitlab.com/ci/yaml/). `docker:27-dind` runs a Docker daemon as a sidecar; the runner must allow privileged containers for that.

**Jenkins** (`Jenkinsfile`, declarative syntax, checked with the declarative linter on Jenkins 2.580.3):

```groovy
pipeline {
    agent any
    options {
        timeout(time: 30, unit: 'MINUTES')
        disableConcurrentBuilds()
    }
    environment {
        IMAGE = "registry.example.com/shop/web:${env.GIT_COMMIT}"
    }
    stages {
        stage('Test') {
            agent {
                docker { image 'python:3.13-slim' }
            }
            steps {
                sh 'pip install -r requirements.txt ruff pytest'
                sh 'ruff check .'
                sh 'pytest -q --junitxml=report.xml'
            }
            post {
                always {
                    junit 'report.xml'
                }
            }
        }
        stage('Build image') {
            when { branch 'main' }
            steps {
                withCredentials([usernamePassword(credentialsId: 'registry',
                        usernameVariable: 'REG_USER', passwordVariable: 'REG_PASS')]) {
                    sh '''
                        echo "$REG_PASS" | docker login -u "$REG_USER" --password-stdin registry.example.com
                        docker build -t "$IMAGE" .
                        docker push "$IMAGE"
                    '''
                }
            }
        }
        stage('Deploy') {
            when { branch 'main' }
            steps {
                input message: 'Deploy to production?'
                sh 'echo "deploy $IMAGE"'
            }
        }
    }
}
```

`input` pauses the build until someone clicks Proceed. `when { branch 'main' }` only works in multibranch pipelines, where Jenkins knows the branch name. The `docker` agent needs the Docker Pipeline plugin and an agent that can run Docker.

### How they differ in practice

- **Who runs the CI system.** GitHub and GitLab host runners for you; you can add your own for private networks or GPUs. Jenkins is something you run: the controller, its plugins, its upgrades and its backups are your problem. That's the main reason teams move off it.
- **Plugins.** Jenkins does almost everything through plugins, which is flexible and also the main source of security advisories and upgrade pain. GitHub Actions does it through actions pulled from other repositories, which is a supply chain risk of its own: pin third-party actions to a full commit SHA, not a tag that someone can move.
- **Configuration as code.** All three keep the pipeline in the repository. Jenkins also has a lot of state in the controller (credentials, job config, plugin versions) unless you manage it with Configuration as Code.
- **Self-hosted runners are production.** They have network access and secrets. Don't run untrusted pull requests from forks on them.

## Labs

1. GitHub Actions workflow: lint, test, build image, push to a registry tagged with the SHA.
2. Deploy step to your kind/k3s cluster (or a cloud cluster). Use `kubectl rollout status` to fail the job if the rollout fails.
3. Ship a release that fails its readiness probe. Watch the rollout stall. Roll back.
4. Add a manual approval before production.
5. Optional: switch to Argo CD or Flux and roll back with a Git revert.
6. Optional: a simple canary with two Deployments behind one Service, weighted by replica count.

## Self-check questions

1. Rolling vs blue-green vs canary. When would you pick each? `easy`

   <details>
   <summary>Answer</summary>

   Rolling: replace instances a few at a time. Cheap and the default; old and new run side by side for a while, so they must be compatible. Blue-green: bring up a full new copy, switch traffic at once, keep the old one for instant rollback. Costs double capacity during the switch; good when you can't mix versions. Canary: send a small slice of traffic to the new version, compare metrics, then widen. The safest for risky changes at scale, but you need good metrics and enough traffic to make the comparison meaningful.

   </details>

2. Why is rolling back a database migration hard, and how do you design around it? `medium`

   <details>
   <summary>Answer</summary>

   Code rollback is a redeploy, but data can't be un-written: a migration that drops or renames a column destroys information the old code needs. Design around it with expand and contract. Add new columns or tables first (backwards compatible), deploy code that writes both and reads new, backfill, switch reads, and only drop the old column in a later release once you'll never roll back past that point. Every step is safe to roll back by itself.

   </details>

3. How do you catch a bad release in the first five minutes? `medium`

   <details>
   <summary>Answer</summary>

   Compare the new version against the old one on the metrics users feel: error rate, latency percentiles, saturation, and a key business metric (checkouts per minute). Do it on a canary so the comparison is like-for-like, alert or halt automatically on regression, and make the deploy marker visible on dashboards so humans can see the correlation too.

   </details>

4. Where should CI get cloud credentials from? `medium`

   <details>
   <summary>Answer</summary>

   From short-lived credentials the CI provider can mint without stored secrets: OIDC federation (GitHub Actions or GitLab CI trusting your cloud's identity provider, scoped by repo and branch) or a secrets manager. Avoid long-lived access keys stored as CI secrets: they leak, they're rarely rotated, and anyone who can edit the pipeline can read them.

   </details>

5. Your CI pipeline takes 40 minutes and developers have started batching changes to avoid it. What do you do? `medium`

   <details>
   <summary>Answer</summary>

   Measure first: which stages take the time, and how much is queueing for runners versus running. Then the usual fixes, roughly in order of payoff: cache dependencies and Docker layers, run independent jobs in parallel instead of in sequence, split the test suite across several runners, only run the expensive suites for the parts of the repo that changed, and move slow end-to-end tests to after merge with fast rollback. Add runners if jobs wait in a queue. The goal is fast feedback on every push, because batching changes makes each deploy bigger and riskier, which is the opposite of what CI is for.

   </details>

6. What makes a self-hosted CI runner a security risk, and how do you reduce it? `hard`

   <details>
   <summary>Answer</summary>

   A runner executes whatever code the pipeline tells it to, with whatever network access and credentials it has. A pull request from a fork can change the pipeline file or the tests to run arbitrary commands, read secrets in the environment, or leave something behind for the next job if the runner is reused. Reduce it with ephemeral runners (a fresh VM or container per job), no fork pull requests on self-hosted runners, secrets scoped to protected branches and environments, OIDC with short-lived, narrowly scoped cloud roles instead of stored keys, a network that only reaches what the jobs need, and third-party actions or plugins pinned to reviewed versions.

   </details>

## Checkpoint: you can now

- Describe CI, artifacts, rolling, blue-green and canary deploys, and expand/contract migrations.
- Read and write the same pipeline in GitHub Actions, GitLab CI and Jenkins.
- Explain how runners, secrets, OIDC and approvals work in each.
- Spot the security risks in a CI setup.

**Next:** [observability](observability.md) so you can tell whether a deploy worked, then [progressive delivery at scale](../4-staff/progressive-delivery.md).

## Links

- [GitHub Actions docs](https://docs.github.com/en/actions), [GitLab CI/CD YAML reference](https://docs.gitlab.com/ci/yaml/), [Jenkins pipeline syntax](https://www.jenkins.io/doc/book/pipeline/syntax/).
- [Argo CD](https://argo-cd.readthedocs.io/en/stable/), [Flux](https://fluxcd.io/).
- [SRE Workbook: canarying releases](https://sre.google/workbook/canarying-releases/).
