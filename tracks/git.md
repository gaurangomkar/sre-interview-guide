# Git track: zero to staff

From your first commit to running infrastructure and deploys through Git. Git is short as a subject, but everything after it (code review, CI/CD, infrastructure as code, GitOps, incident timelines) assumes you're fluent.

**Total time:** roughly 3-4 weeks part-time from zero.
**You need:** Git 2.30 or newer and a GitHub or GitLab account.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [The shell and the filesystem](../path/1-beginner/linux-command-line.md) | 1 | 6-10 h |
| 2 | [Git: from zero to pull requests, undoing and bisect](../path/1-beginner/git.md) | 1 | 6-8 h |
| 3 | [Shell scripting](../path/1-beginner/shell.md): hooks and scripts you'll commit | 1 | 4-6 h |
| 4 | [CI/CD](../path/2-intermediate/cicd.md): pipelines triggered by pushes and pull requests | 2 | 6-8 h |
| 5 | [Infrastructure as code](../path/2-intermediate/iac.md): plan on pull request, apply on merge | 2 | 6-8 h |
| 6 | [Kubernetes operations](../path/2-intermediate/kubernetes-ops.md): Helm, Kustomize and GitOps | 2 | 4-6 h |
| 7 | [Progressive delivery at scale](../path/4-staff/progressive-delivery.md) and [security and supply chain](../path/4-staff/security-and-supply-chain.md): signed commits and provenance | 4 | 6-8 h |

## Step by step

### 1. The shell

- **Prerequisites:** none.
- **You'll learn:** the command line Git runs in.
- **Checkpoint:** the checkpoint on that page.

### 2. Git

- **Prerequisites:** step 1.
- **You'll learn:** working tree, staging and commits; branches; merging and conflicts; revert, reset and reflog; bisect; blame; remotes and pull requests; rebase versus merge; never committing secrets.
- **Checkpoint:** the page's six exercises, including recovering commits after `reset --hard` and finding a bad commit with `bisect run`.

### 3. Hooks and scripts

- **Prerequisites:** step 2.
- **You'll learn:** pre-commit hooks that run ShellCheck and linters before a commit is made.
- **Checkpoint:** a pre-commit hook in one of your repos that blocks a script with a ShellCheck warning.

### 4. CI/CD

- **Prerequisites:** step 3.
- **You'll learn:** pipelines that run on every push and pull request, required checks, protected branches.
- **Checkpoint:** a repository where `main` can only change through a reviewed pull request with green CI.

### 5. Infrastructure through pull requests

- **Prerequisites:** step 4.
- **You'll learn:** Terraform plans posted on pull requests, applies on merge, state that never goes into Git.
- **Checkpoint:** an infrastructure change made only through a pull request, with the plan reviewed in it.

### 6. GitOps

- **Prerequisites:** step 5 and the [Kubernetes track](kubernetes.md) to step 3.
- **You'll learn:** a controller (Argo CD or Flux) syncing the cluster from Git; rollback as `git revert`.
- **Checkpoint:** roll back a bad deploy by reverting a commit, and watch the cluster follow.

### 7. Git at scale

- **Prerequisites:** step 6.
- **You'll learn:** trunk-based development and staged rollouts, signed commits, build provenance from commit to image.
- **Checkpoint:** you can trace a running container image back to the reviewed commit that produced it.

## You've finished the track when

- You can branch, merge, rebase, resolve conflicts and recover lost work without fear.
- You can find the commit that broke something, and undo it safely on a shared branch.
- Every change you make to infrastructure and deploys goes through a reviewed pull request.
