# Infrastructure as code at scale

The [intermediate IaC page](../2-intermediate/iac.md) covers Terraform basics, state, modules and plans. At staff level the problems are organisational as much as technical: hundreds of engineers changing shared infrastructure, a state file that takes 20 minutes to plan, a module update that touches every account, and drift nobody notices until a failover. The question interviewers are asking is how you let many teams change infrastructure quickly while keeping any one change from breaking everything.

## How it works underneath

### State and locking

- Terraform keeps a **state** file that maps resources in your config to real objects. Every plan reads it and refreshes the real objects; every apply writes it.
- Remote backends **lock** state for all operations that could write it, so two applies can't corrupt it. `terraform force-unlock` exists for stuck locks, and the docs warn that unlocking while someone else holds the lock can cause multiple writers ([state locking](https://developer.hashicorp.com/terraform/language/state/locking)).
- State contains secrets in **plain text** (any secret value the config handles), so it needs the same protection as a secrets store: encrypted storage, tight access, no local copies ([sensitive data](https://developer.hashicorp.com/terraform/language/state/sensitive-data)). OpenTofu can also encrypt state and plan files client-side ([OpenTofu state encryption](https://opentofu.org/docs/language/state/encryption/)).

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

## Failure scenarios

1. **A rename destroys a database.** A module refactor changes a resource's address. The plan shows "1 to destroy, 1 to add" in a long output; it's approved and the database is recreated empty. Fix: policy that blocks destroy or replace of stateful resources without a specific approval, `moved` blocks, deletion protection in the cloud.
2. **One module release breaks 200 workspaces.** A shared VPC module bumps a provider version and changes a default. All consumers were on `latest`. Fix: pinned versions, lock files, staged module rollout, and a changelog that calls out behaviour changes.
3. **Stuck lock during an incident.** CI crashed mid-apply and holds the lock; the on-call engineer force-unlocks while another apply is running, and state is corrupted. Fix: check the lock holder, use versioned state storage so you can recover a previous version, and a runbook for lock recovery.
4. **Drift hides a broken failover.** Someone changed a security group in the console in the primary region during an incident. The secondary region, managed by code, doesn't have the rule. Failover breaks. Fix: drift detection on a schedule and the "PR within a day" rule.
5. **Secrets leak through state.** A state bucket is readable by every engineer and CI job. It contains database passwords. Fix: encrypt and restrict state, use references to a secrets manager rather than secret values in config where possible.
6. **Apply touches every region at once.** One workspace manages all regions, so one bad change applies everywhere in a single run. Fix: per-region workspaces, applied in waves like a deploy.

## Interview questions

1. How would you structure Terraform for 50 teams with 3 cloud accounts per team and 4 regions?

   <details>
   <summary>Answer</summary>

   Layered, small states. A platform layer per account and region (network, identity, shared services) owned by the platform team, changed rarely with stricter review. A service layer per team per environment per region, using versioned shared modules. Interfaces between layers through outputs published to a parameter store, not cross-state reads. All plans and applies through a PR-driven runner with policy checks; nobody applies from a laptop. Region-by-region workspaces so applies happen in waves. Module versions pinned and rolled out gradually. Drift detection on a schedule for every workspace. Clear ownership metadata on each workspace so alerts reach the right team.

   </details>

2. A plan shows a database will be replaced. What do you do?

   <details>
   <summary>Answer</summary>

   Stop and find out why. Look for `# forces replacement` in the plan to see which attribute changed. If it's a rename or a module refactor, add a `moved` block so Terraform treats it as a move. If an immutable attribute changed (engine version family, storage type, subnet group), decide whether the change is needed and plan a migration instead: create the new one, migrate data, switch, then retire the old. Either way, make sure policy blocks replacement of stateful resources without an explicit approval, and that deletion protection is on in the cloud.

   </details>

3. How do you detect and handle drift at scale?

   <details>
   <summary>Answer</summary>

   Run `terraform plan -detailed-exitcode` on a schedule for every workspace (exit code 2 means changes), report diffs to the owning team, and track drift count as a metric. Triage: if the change was a deliberate emergency fix, codify it in a PR; if it was accidental, revert by applying. Reduce sources: limit console write access, require break-glass for manual changes, and alert on cloud audit logs for changes made outside the IaC runner's identity.

   </details>

4. What policies would you enforce in CI on every plan?

   <details>
   <summary>Answer</summary>

   Block: deletion or replacement of stateful resources (databases, buckets, volumes) without a specific approval; public exposure (public buckets, 0.0.0.0/0 on admin ports); missing encryption; IAM wildcards; changes that touch more than one region or more than N resources at once without an override. Require: ownership and cost tags, module sources from the approved registry, pinned versions. Write them with OPA/Conftest against the plan JSON so they work for every team the same way, and keep a documented exception path.

   </details>

5. How do you roll out a breaking change to a module used by 300 workspaces?

   <details>
   <summary>Answer</summary>

   Release it as a new major version; consumers pinned with `~>` won't pick it up automatically. Provide `moved` blocks inside the module for renamed resources so upgrades don't destroy things. Write an upgrade guide. Upgrade a few low-risk workspaces first, read every plan, fix issues. Then automate upgrade PRs to the rest in waves, each with its plan attached, owned by the consuming team to approve. Track adoption and set an end-of-support date for the old version.

   </details>

6. Plans take 25 minutes in one workspace. What do you do?

   <details>
   <summary>Answer</summary>

   Most of the time goes to refreshing thousands of resources against cloud APIs, sometimes with rate limiting. Split the state by lifecycle and ownership: the stuff that changes daily away from the stuff that changes yearly. Use `moved` and `import` blocks or `terraform state mv` with a careful runbook to move resources between states without recreating them. Check provider parallelism and API throttling. `-target` and `-refresh=false` are short-term tricks, not fixes, because they skip the safety that a full plan gives.

   </details>

7. What lessons does the AWS S3 outage of February 2017 have for IaC and automation?

   <details>
   <summary>Answer</summary>

   An operator ran a command meant to remove a few servers, mistyped an input, and removed a much larger set, including servers that ran S3's index and placement subsystems in the region. The tool allowed too much capacity to be removed too fast. For automation: tools should refuse to go below a minimum capacity, rate-limit destructive actions, and show the blast radius before doing anything. For IaC: policy that blocks plans destroying more than a threshold, region-by-region applies, and plans that clearly highlight destroys. The point is to make a typo safe, not to expect no typos.

   </details>

8. How do you handle secrets in Terraform?

   <details>
   <summary>Answer</summary>

   Avoid putting secret values through Terraform where you can: have Terraform create the secret's container in a secrets manager and let the app or a separate process set the value. Where Terraform must handle a secret, remember it ends up in state in plain text, so state storage is encrypted, versioned, and readable only by the runner identity and a small admin group, with access logged. Mark variables and outputs `sensitive` so they don't print in plans. OpenTofu's client-side state encryption adds another layer.

   </details>

## Links

- Terraform: [state locking](https://developer.hashicorp.com/terraform/language/state/locking), [sensitive data in state](https://developer.hashicorp.com/terraform/language/state/sensitive-data), [plan command](https://developer.hashicorp.com/terraform/cli/commands/plan), [refactoring with moved](https://developer.hashicorp.com/terraform/language/modules/develop/refactoring), [import](https://developer.hashicorp.com/terraform/language/import), [removed block](https://developer.hashicorp.com/terraform/language/block/removed), [lifecycle](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle), [version constraints](https://developer.hashicorp.com/terraform/language/expressions/version-constraints), [dependency lock file](https://developer.hashicorp.com/terraform/language/files/dependency-lock)
- [OpenTofu state encryption](https://opentofu.org/docs/language/state/encryption/), [Atlantis](https://www.runatlantis.io/), [Conftest](https://www.conftest.dev/)
- Postmortem: [AWS S3, February 2017](https://aws.amazon.com/message/41926/)
