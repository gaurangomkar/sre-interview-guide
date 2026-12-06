# Infrastructure as code and config management track: zero to staff

From "what is Terraform?" to designing state layout, pipelines and guardrails for many teams. Terraform (or OpenTofu) for provisioning, Ansible for configuring hosts, and CI to run both.

**Total time:** roughly 6-8 weeks part-time from zero; 2-3 weeks for steps 6-8 if you already use Terraform at work.
**You need:** Docker, Terraform or OpenTofu, and a free-tier cloud account with a billing alert for step 3 onwards.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Shell scripting](../path/1-beginner/shell.md) and [Git](../path/1-beginner/git.md) | 1 | 10-15 h |
| 2 | [Cloud basics](../path/1-beginner/cloud-basics.md) | 1 | 10-15 h |
| 3 | [Infrastructure as code: Terraform from zero](../path/2-intermediate/iac.md) | 2 | 6-8 h |
| 4 | [Configuration management with Ansible](../path/2-intermediate/config-management.md) | 2 | 6-8 h |
| 5 | [Lab 14: Ansible idempotency](../labs/14-ansible-idempotency/README.md) | 2 | 1 h |
| 6 | [CI/CD](../path/2-intermediate/cicd.md): plan on pull request, apply on merge | 2 | 4-6 h |
| 7 | [IaC at scale](../path/4-staff/iac-at-scale.md) | 4 | 12-15 h |
| 8 | [Security and supply chain](../path/4-staff/security-and-supply-chain.md): pipeline identity and policy, and [Kubernetes internals](../path/4-staff/kubernetes-internals.md): reconciliation | 4 | 8-10 h |

## Step by step

### 1. Shell and Git

- **Prerequisites:** the [Linux track](linux.md) steps 1-3.
- **You'll learn:** scripts, exit codes, branches, pull requests and reverts. IaC is code, reviewed like code.
- **Checkpoint:** you can open a pull request, respond to review and revert a merged change.

### 2. Cloud basics

- **Prerequisites:** step 1 and [networking](../path/1-beginner/networking.md).
- **You'll learn:** VPCs, subnets, security groups, IAM, managed databases.
- **Checkpoint:** you've built a VPC, a VM and a database by hand in the console, so you know what the code is going to create.

### 3. Terraform from zero

- **Prerequisites:** steps 1-2.
- **You'll learn:** providers, resources, variables, outputs; init, plan, apply, destroy; reading a plan; state and locking; drift; `for_each`, `moved`, `prevent_destroy`.
- **Checkpoint:** step 2's stack rebuilt from code with remote state and locking, destroyed and rebuilt with no manual steps.

### 4. Configuration management with Ansible

- **Prerequisites:** step 1 and SSH keys.
- **You'll learn:** inventory, ad hoc commands, facts, playbooks, modules, handlers, templates, roles, variable precedence, Vault, check and diff, rolling with `serial`; how Puppet, Chef and Salt differ.
- **Checkpoint:** the page's six exercises against lab 14's containers.

### 5. Lab 14

- **Prerequisites:** step 4 and Docker.
- **You'll practise:** turning a `shell`-based playbook that restarts nginx every run into an idempotent one with a reload handler.
- **Checkpoint:** `check.sh` passes: `changed=0` on the second run and the nginx PID unchanged.

### 6. CI/CD for infrastructure

- **Prerequisites:** steps 3-5.
- **You'll learn:** pipelines in GitHub Actions, GitLab CI and Jenkins; OIDC to the cloud; approvals.
- **Checkpoint:** a pipeline that runs `fmt -check`, `validate` and `plan` on every pull request, posts the plan, and applies on merge after approval, with no stored cloud keys.

### 7. IaC at scale

- **Prerequisites:** step 6.
- **You'll learn:** what plan and apply do underneath, splitting state for blast radius, module versioning, policy as code, testing, plan-and-apply versus continuous reconciliation, adopting existing resources, drift at scale.
- **Checkpoint:** the page's failure scenarios and interview questions, including recovering from a corrupted or lost state file.

### 8. Guardrails and reconciliation

- **Prerequisites:** step 7.
- **You'll learn:** pipeline identity, policy enforcement, and how controllers reconcile desired state continuously.
- **Checkpoint:** you can design the repository, state and permission layout for 50 teams sharing one cloud organisation, and say what stops one team from deleting another's database.

## You've finished the track when

- You can build a stack from Terraform and configure its hosts with an idempotent Ansible role, both from CI.
- You can read a plan and spot the dangerous line.
- You can explain state, locking, drift and idempotency precisely.
- You can design state layout and guardrails for an organisation.
