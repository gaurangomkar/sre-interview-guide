# Infrastructure as code at scale

The [intermediate IaC page](../2-intermediate/iac.md) covers Terraform basics, state, modules and plans. At staff level the problems are organisational as much as technical: hundreds of engineers changing shared infrastructure, a state file that takes 20 minutes to plan, a module update that touches every account, and drift nobody notices until a failover. The question interviewers are asking is how you let many teams change infrastructure quickly while keeping any one change from breaking everything.

## How it works underneath

### State and locking

- Terraform keeps a **state** file that maps resources in your config to real objects. Every plan reads it and refreshes the real objects; every apply writes it.
- Remote backends **lock** state for all operations that could write it, so two applies can't corrupt it. `terraform force-unlock` exists for stuck locks, and the docs warn that unlocking while someone else holds the lock can cause multiple writers ([state locking](https://developer.hashicorp.com/terraform/language/state/locking)).
- State contains secrets in **plain text** (any secret value the config handles), so it needs the same protection as a secrets store: encrypted storage, tight access, no local copies ([sensitive data](https://developer.hashicorp.com/terraform/language/state/sensitive-data)). OpenTofu can also encrypt state and plan files client-side ([OpenTofu state encryption](https://opentofu.org/docs/language/state/encryption/)).

### What happens during plan and apply

1. **Load and build the graph.** Terraform reads the configuration and builds a dependency graph from references between resources (and explicit `depends_on`).
2. **Refresh.** For each resource in state, the provider reads the real object from the cloud API. This is where most of a slow plan's time goes: thousands of resources means thousands of API reads, subject to the provider's rate limits.
3. **Diff.** The provider compares configuration with the refreshed state and decides per attribute whether it can update in place or must **replace** (destroy and create). Values the cloud only knows after creation show as "known after apply", which also means a plan can't always tell you what a downstream resource will become.
4. **Apply.** Terraform walks the graph, running up to 10 operations in parallel by default (`-parallelism`) ([apply command](https://developer.hashicorp.com/terraform/cli/commands/apply)). A replace is destroy-then-create by default; `create_before_destroy` reverses it, which is what you want for anything serving traffic, as long as names don't collide.
5. **Write state** after each resource, so a crashed apply leaves a state that reflects what finished. A partial apply is normal, not corruption; the next plan shows what's left.

Two consequences people miss: a plan is a prediction made at one point in time (apply the saved plan file, and re-plan if it's old), and the lifecycle rules except `create_before_destroy` aren't recorded in state, so removing a resource block with `prevent_destroy` still destroys it ([lifecycle](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle)).

### Splitting state: blast radius and speed

- One big state means slow plans (every resource is refreshed), one lock for everyone, and a blast radius of "everything" for each apply.
- Split by **lifecycle and ownership**: networking, shared platform, each service's resources, per environment and per region or account. A change to one service's queue should never be able to plan a change to the VPC.
- Pass values between states with explicit outputs or a lookup (data sources, a parameter store), not by reading another team's state directly, so each state has a small, stable interface.
- Order matters: base layers (network, identity) change rarely and with more review; app layers change often.
- `-target` exists to plan a subset, but the docs say to use it only in exceptional circumstances ([plan command](https://developer.hashicorp.com/terraform/cli/commands/plan)). If you need it routinely, the state is too big.

### Modules and versioning

- Shared modules are libraries. Version them, pin consumers to a range with `~>` (for example `~> 1.1` allows 1.2 and 1.10 but not 2.0) ([version constraints](https://developer.hashicorp.com/terraform/language/expressions/version-constraints)), and commit the provider lock file `.terraform.lock.hcl` so provider versions don't change underneath you ([dependency lock file](https://developer.hashicorp.com/terraform/language/files/dependency-lock)).
- A module change that renames resources looks to Terraform like destroy-and-create. Use `moved` blocks to rename without destroying ([refactoring](https://developer.hashicorp.com/terraform/language/modules/develop/refactoring)), `import` blocks to adopt existing resources ([import](https://developer.hashicorp.com/terraform/language/import)), and `removed` blocks with `destroy = false` to stop managing something without deleting it ([removed block](https://developer.hashicorp.com/terraform/language/block/removed)).
- Roll a module version out like a deploy: a few low-risk workspaces first, then the rest in waves. Never "update everyone to latest" in one change.

### Safety rails

- **Plan review in pull requests** with tools such as [Atlantis](https://www.runatlantis.io/): the plan is posted on the PR, reviewed, and applied from a controlled runner, not a laptop.
- **Policy as code** checks plans before apply: no public buckets, required tags, no deletion of stateful resources without approval. [Conftest](https://www.conftest.dev/) uses OPA's Rego against plan JSON (`terraform show -json plan.out`).
- **Deletion guards:** `prevent_destroy` stops a plan that would destroy the resource, but it doesn't protect you if the resource block is removed from config, because the rule isn't recorded in state ([lifecycle](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle)). Add cloud-side protections too (deletion protection flags, backups, resource locks).
- **Rate and size limits** on changes. AWS's February 2017 S3 outage began when a command meant to remove a small number of servers had an input entered incorrectly and removed a larger set. The fix included removing capacity more slowly and refusing to take any subsystem below its minimum capacity ([AWS S3 summary](https://aws.amazon.com/message/41926/)). Automation should have the same guards: refuse plans that destroy more than N resources or touch more than one region at once without an explicit override.

### Testing infrastructure code

- Fast checks on every PR: `terraform fmt -check`, `terraform validate`, a linter such as [TFLint](https://github.com/terraform-linters/tflint), and policy checks against the plan JSON.
- Module tests: `terraform test` (Terraform 1.6 and later) runs `.tftest.hcl` files that can plan or apply against short-lived test resources and assert on the results ([tests](https://developer.hashicorp.com/terraform/language/tests)). Use plan-only tests for logic (naming, conditionals, defaults) and apply tests for the things only the cloud can tell you (IAM actually allows the action, the load balancer actually passes health checks).
- An ephemeral environment per module release, built and destroyed in CI, catches what unit tests can't: API quotas, eventual consistency, ordering problems.
- The most valuable test for a shared module is upgrading a real consumer: apply version N, upgrade to N+1, and check the plan shows no destroys of stateful resources.

### Plan-and-apply versus continuous reconciliation

- Terraform runs when someone runs it. Between runs, drift accumulates silently.
- **GitOps controllers** (Argo CD, Flux) and **Crossplane** run a control loop instead: they compare the declared state with the live state continuously and can correct drift. In Argo CD, automated sync doesn't revert manual changes to the live cluster unless self-heal is turned on, and doesn't delete resources removed from Git unless pruning is turned on ([Argo CD automated sync](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/)). Those defaults are safety choices, and turning them on is a decision about blast radius.
- Trade-offs: reconciliation fixes drift without a human, but it also reverts an emergency manual fix during an incident, and a bad commit is applied everywhere the controller watches, immediately, unless you add stages. Plan-and-apply gives a reviewable diff per change but needs scheduled drift detection.
- Many organisations use both: Terraform for cloud foundations (accounts, networks, IAM), GitOps for what runs in clusters. The boundary should follow ownership and change rate.

### Secrets without state

- Anything a resource argument receives ends up in state and in saved plan files. Newer Terraform versions add **write-only arguments**, which pass a value to the provider during apply without persisting it to state or plan ([write-only arguments](https://developer.hashicorp.com/terraform/language/manage-sensitive-data/write-only)); check that your provider supports them for the resource in question.
- Better still, don't pass secrets through IaC: create the secret's container (the secrets manager entry, the IAM role allowed to read it) with Terraform, and let the secret value be generated and rotated by the secrets system itself.

### Identity for the pipeline

- The runner that applies Terraform has more power than almost anyone in the company. Treat its credentials as tier 0.
- Use short-lived credentials from OIDC federation (the CI system's identity token exchanged for a cloud role per run) instead of long-lived access keys stored in CI secrets ([GitHub Actions OIDC](https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/about-security-hardening-with-openid-connect)). Scope the trust policy to the repository and branch, so a fork's PR can't assume the apply role.
- Split roles: a read-only **plan** role that PRs can use, and an **apply** role that only runs from the main branch after approval. Each account gets its own roles, so a compromised workspace can't reach other accounts.
- Log every apply with who approved it and which commit, and alert on applies that didn't come through the pipeline (cloud audit logs for the apply role used from anywhere else).

### Adopting what already exists

- Most large estates have years of hand-built resources. `import` blocks bring them under management through normal review, and `terraform plan -generate-config-out=generated.tf` writes a first draft of the configuration for them ([generating configuration](https://developer.hashicorp.com/terraform/language/import/generating-configuration)). The draft needs cleaning: hard-coded IDs become references, defaults get removed.
- Import in small batches per state, and require a plan with **zero changes** after import. Any diff means the code doesn't yet describe reality, and applying it would change production.
- Prioritise by risk: things on the failover path, security groups and IAM first, because drift there causes the worst surprises.

### Drift

- **Drift** is when the real infrastructure no longer matches the code: console hotfixes, other tools, cloud-side defaults changing.
- Detect it with scheduled `terraform plan -detailed-exitcode` (exit code 2 means there are changes) for every workspace, and alert on unexpected diffs. `terraform plan -refresh-only` shows what changed outside Terraform without proposing changes to your resources ([plan command](https://developer.hashicorp.com/terraform/cli/commands/plan)).
- Fix the process, not just the drift: emergency console changes are allowed, but must be followed by a PR within a day.

## Debug commands and what to look for

| Question | Command | What to look for |
| -------- | ------- | ---------------- |
| What will this change do? | `terraform plan -out=plan.out`, then `terraform show -json plan.out \| jq '.resource_changes[] \| select(.change.actions != ["no-op"]) \| {address, actions: .change.actions}'` | Any `delete` or `["delete","create"]` (replace) on stateful resources |
| Why is it replacing? | `terraform plan` output lines marked `# forces replacement` | An attribute that can't be changed in place |
| Is there drift? | `terraform plan -detailed-exitcode -refresh-only` | Exit code 2 |
| Who holds the lock? | The error from plan or apply shows lock ID, who and when | A lock from a crashed CI job; check before `force-unlock` |
| What's in state? | `terraform state list`, `terraform state show <address>` | Resources you thought were managed elsewhere |
| Rename without destroy | Add a `moved { from = ..., to = ... }` block, then plan | Plan shows a move, not destroy and create |
| Policy check | `conftest test plan.json` | Violations before apply |
| How slow is plan? | `time terraform plan`, count of resources in `terraform state list` | Thousands of resources in one state: split it |

State surgery, carefully:

```bash
terraform state pull > backup-$(date +%Y%m%dT%H%M).tfstate   # always first
terraform state mv module.old.aws_db_instance.main module.new.aws_db_instance.main
terraform state rm aws_s3_bucket.legacy                       # stop managing; doesn't delete the bucket
terraform plan -lock-timeout=5m                               # wait for a lock instead of failing
terraform providers lock -platform=linux_amd64 -platform=darwin_arm64   # lock file covers CI and laptops
TF_LOG=DEBUG terraform plan 2> debug.log                     # see each API call; look for 429s and retries
```

Prefer `moved`, `import` and `removed` blocks over `state mv` and `state rm`: blocks go through review and plan; CLI surgery doesn't.

## Failure scenarios

1. **A rename destroys a database.** A module refactor changes a resource's address. The plan shows "1 to destroy, 1 to add" in a long output; it's approved and the database is recreated empty. Fix: policy that blocks destroy or replace of stateful resources without a specific approval, `moved` blocks, deletion protection in the cloud.
2. **One module release breaks 200 workspaces.** A shared VPC module bumps a provider version and changes a default. All consumers were on `latest`. Fix: pinned versions, lock files, staged module rollout, and a changelog that calls out behaviour changes.
3. **Stuck lock during an incident.** CI crashed mid-apply and holds the lock; the on-call engineer force-unlocks while another apply is running, and state is corrupted. Fix: check the lock holder, use versioned state storage so you can recover a previous version, and a runbook for lock recovery.
4. **Drift hides a broken failover.** Someone changed a security group in the console in the primary region during an incident. The secondary region, managed by code, doesn't have the rule. Failover breaks. Fix: drift detection on a schedule and the "PR within a day" rule.
5. **Secrets leak through state.** A state bucket is readable by every engineer and CI job. It contains database passwords. Fix: encrypt and restrict state, use references to a secrets manager rather than secret values in config where possible.
6. **Apply touches every region at once.** One workspace manages all regions, so one bad change applies everywhere in a single run. Fix: per-region workspaces, applied in waves like a deploy.

7. **Provider rate limits stall a plan during an incident.** A workspace with 4,000 resources refreshes everything on each plan. During a regional incident, the cloud API is throttling, plans take 50 minutes, and the fix can't be applied. Fix: smaller states, `-refresh=false` as a documented emergency option with its risks, and a break-glass runbook that doesn't need a full plan.
8. **GitOps reverts the incident fix.** On-call scales a deployment by hand to absorb load; the GitOps controller with self-heal on scales it back a minute later. Fix: an incident procedure that pauses sync for the app (or commits the change to Git first), and HPA-owned replica counts excluded from the diff.

9. **A fork's pull request applies to production.** The CI job that runs `plan` on pull requests uses the same long-lived credentials as `apply`, and a crafted PR runs a provider that executes arbitrary code during plan. Fix: OIDC roles scoped by branch, a read-only plan role, and no secrets exposed to workflows from forks.

## Interview questions

1. How would you structure Terraform for 50 teams with 3 cloud accounts per team and 4 regions? `hard`

   <details>
   <summary>Answer</summary>

   Layered, small states. A platform layer per account and region (network, identity, shared services) owned by the platform team, changed rarely with stricter review. A service layer per team per environment per region, using versioned shared modules. Interfaces between layers through outputs published to a parameter store, not cross-state reads. All plans and applies through a PR-driven runner with policy checks; nobody applies from a laptop. Region-by-region workspaces so applies happen in waves. Module versions pinned and rolled out gradually. Drift detection on a schedule for every workspace. Clear ownership metadata on each workspace so alerts reach the right team.

   </details>

2. A plan shows a database will be replaced. What do you do? `hard`

   <details>
   <summary>Answer</summary>

   Stop and find out why. Look for `# forces replacement` in the plan to see which attribute changed. If it's a rename or a module refactor, add a `moved` block so Terraform treats it as a move. If an immutable attribute changed (engine version family, storage type, subnet group), decide whether the change is needed and plan a migration instead: create the new one, migrate data, switch, then retire the old. Either way, make sure policy blocks replacement of stateful resources without an explicit approval, and that deletion protection is on in the cloud.

   </details>

3. How do you detect and handle drift at scale? `hard`

   <details>
   <summary>Answer</summary>

   Run `terraform plan -detailed-exitcode` on a schedule for every workspace (exit code 2 means changes), report diffs to the owning team, and track drift count as a metric. Triage: if the change was a deliberate emergency fix, codify it in a PR; if it was accidental, revert by applying. Reduce sources: limit console write access, require break-glass for manual changes, and alert on cloud audit logs for changes made outside the IaC runner's identity.

   </details>

4. What policies would you enforce in CI on every plan? `hard`

   <details>
   <summary>Answer</summary>

   Block: deletion or replacement of stateful resources (databases, buckets, volumes) without a specific approval; public exposure (public buckets, 0.0.0.0/0 on admin ports); missing encryption; IAM wildcards; changes that touch more than one region or more than N resources at once without an override. Require: ownership and cost tags, module sources from the approved registry, pinned versions. Write them with OPA/Conftest against the plan JSON so they work for every team the same way, and keep a documented exception path.

   </details>

5. How do you roll out a breaking change to a module used by 300 workspaces? `hard`

   <details>
   <summary>Answer</summary>

   Release it as a new major version; consumers pinned with `~>` won't pick it up automatically. Provide `moved` blocks inside the module for renamed resources so upgrades don't destroy things. Write an upgrade guide. Upgrade a few low-risk workspaces first, read every plan, fix issues. Then automate upgrade PRs to the rest in waves, each with its plan attached, owned by the consuming team to approve. Track adoption and set an end-of-support date for the old version.

   </details>

6. Plans take 25 minutes in one workspace. What do you do? `hard`

   <details>
   <summary>Answer</summary>

   Most of the time goes to refreshing thousands of resources against cloud APIs, sometimes with rate limiting. Split the state by lifecycle and ownership: the stuff that changes daily away from the stuff that changes yearly. Use `moved` and `import` blocks or `terraform state mv` with a careful runbook to move resources between states without recreating them. Check provider parallelism and API throttling. `-target` and `-refresh=false` are short-term tricks, not fixes, because they skip the safety that a full plan gives.

   </details>

7. What lessons does the AWS S3 outage of February 2017 have for IaC and automation? `hard`

   <details>
   <summary>Answer</summary>

   An operator ran a command meant to remove a few servers, mistyped an input, and removed a much larger set, including servers that ran S3's index and placement subsystems in the region. The tool allowed too much capacity to be removed too fast. For automation: tools should refuse to go below a minimum capacity, rate-limit destructive actions, and show the blast radius before doing anything. For IaC: policy that blocks plans destroying more than a threshold, region-by-region applies, and plans that clearly highlight destroys. The point is to make a typo safe, not to expect no typos.

   </details>

8. How do you handle secrets in Terraform? `hard`

   <details>
   <summary>Answer</summary>

   Avoid putting secret values through Terraform where you can: have Terraform create the secret's container in a secrets manager and let the app or a separate process set the value. Where Terraform must handle a secret, remember it ends up in state in plain text, so state storage is encrypted, versioned, and readable only by the runner identity and a small admin group, with access logged. Mark variables and outputs `sensitive` so they don't print in plans. OpenTofu's client-side state encryption adds another layer.

   </details>

9. Walk me through what happens when you run `terraform apply` on a plan that replaces a load balancer. `hard`

    <details>
    <summary>Answer</summary>

    Terraform loads the saved plan, checks the state hasn't changed since (or the apply fails as stale), and walks the dependency graph with up to 10 operations in parallel. For a replace, the default is destroy then create, so there's a window with no load balancer; dependents (DNS records, target groups, listeners) are updated after the new one exists. With `create_before_destroy`, the new one is created first, dependents are switched, then the old one is destroyed, which avoids the gap if names can coexist. State is written after each resource, so a failure mid-way leaves a partial apply that the next plan finishes. Before approving, I'd ask why it's being replaced (`# forces replacement` shows the attribute), whether DNS TTLs and client connections can handle a new address, and whether it can be done as a new resource alongside the old one with a controlled cut-over.

    </details>

10. Terraform or a GitOps controller for platform infrastructure? Defend a choice. `hard`

    <details>
    <summary>Answer</summary>

    Example answer: both, split by layer. Cloud foundations (accounts, networks, IAM, DNS zones) change rarely and with high blast radius, so they get Terraform with a reviewed plan per change, applied in waves, with scheduled drift detection. In-cluster resources change often and benefit from continuous reconciliation, so they get Argo CD or Flux with staged environments. I'd be careful with self-heal and auto-prune: they're powerful and also mean a bad commit lands everywhere at once and a manual incident fix gets reverted, so incident runbooks must cover pausing sync. If a team wants cloud resources managed from Kubernetes (Crossplane), fine for app-scoped resources like a queue or bucket, not for the shared network.

    </details>

11. A team's Terraform has passwords in state. How do you fix it without downtime? `hard`

    <details>
    <summary>Answer</summary>

    First contain: restrict and audit access to the state bucket, check its access logs, and treat the secrets as exposed, which means rotating them. Then change the pattern: let the secrets manager generate and own the value (many managed databases can do this natively), with Terraform only creating the secret container and the IAM permission to read it; or use write-only arguments where the provider supports them, so the value never lands in state. Roll out by rotating one secret at a time with dual credentials where the system supports it (two valid passwords during the switch), so clients move over before the old one is revoked. Old state versions in the versioned bucket still contain the secrets, so expire those versions once the rotation is complete.

    </details>

12. How would you test a shared VPC module used by 300 workspaces before releasing a new version? `hard`

    <details>
    <summary>Answer</summary>

    Layers of tests, cheapest first: format, validate and lint; `terraform test` with plan-only assertions on naming, CIDR maths and conditionals; an apply test in a sandbox account that builds the VPC and checks connectivity (an instance in each subnet can reach what it should and nothing else). Then an upgrade test, which catches the dangerous changes: apply the current version, upgrade to the candidate, and fail if the plan contains any delete or replace. Release with semantic versioning and a changelog, then roll out in waves: platform-owned workspaces, a few volunteer teams, then everyone, with a policy check that blocks a destroy of networking resources in any consumer's plan.

    </details>

13. 40% of your cloud resources were created by hand. How do you bring them under IaC without breaking anything? `hard`

    <details>
    <summary>Answer</summary>

    Inventory first, from the cloud's own APIs or a config inventory service, tagged by account, owner and whether anything manages it. Prioritise by risk: failover paths, networking, security groups and IAM before dev sandboxes. Then import in small batches into the right per-team states using `import` blocks and generated configuration as a first draft, with the rule that the post-import plan must show no changes before merge. Put new hand-made changes behind a policy (alerts on resources created outside the pipeline's role, then SCP or org policy restrictions in production) so the gap stops growing while you close it. Report progress as a percentage per team; this is a quarters-long programme, and visible progress keeps it funded.

    </details>

## Links

- Terraform: [state locking](https://developer.hashicorp.com/terraform/language/state/locking), [sensitive data in state](https://developer.hashicorp.com/terraform/language/state/sensitive-data), [plan command](https://developer.hashicorp.com/terraform/cli/commands/plan), [refactoring with moved](https://developer.hashicorp.com/terraform/language/modules/develop/refactoring), [import](https://developer.hashicorp.com/terraform/language/import), [removed block](https://developer.hashicorp.com/terraform/language/block/removed), [lifecycle](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle), [version constraints](https://developer.hashicorp.com/terraform/language/expressions/version-constraints), [dependency lock file](https://developer.hashicorp.com/terraform/language/files/dependency-lock)
- [OpenTofu state encryption](https://opentofu.org/docs/language/state/encryption/), [Atlantis](https://www.runatlantis.io/), [Conftest](https://www.conftest.dev/)
- Postmortem: [AWS S3, February 2017](https://aws.amazon.com/message/41926/)
