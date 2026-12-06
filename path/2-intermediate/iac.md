# Infrastructure as code

Terraform for provisioning, Ansible (or similar) for configuring hosts. HashiCorp and Salesforce Dublin reports both mention Terraform depth; Mastercard technicals have included Ansible playbooks (see [companies/](../../companies/README.md)).

> **Staff depth:** for what happens underneath and staff-level interview questions, see [IaC at scale](../4-staff/iac-at-scale.md).

## What to understand

### Terraform

- Providers, resources, data sources, variables, outputs.
- **State** maps your config to real resources. Keep it remote (S3, GCS, HCP Terraform) with locking, never in Git, and never edit it by hand unless you know exactly why.
- **Plan then apply.** Read every plan. A "destroy and recreate" on a database is how outages happen.
- **Drift:** someone changes a resource in the console. The next plan tries to put it back (or fails). Decide whether the code or the console is right, then fix one of them.
- Modules for reuse. Keep them boring.
- `terraform import`, `moved` blocks, `lifecycle { prevent_destroy = true }` on things you can't afford to lose.
- Plan in CI on every PR; apply from CI on merge, not from laptops.
- On S3, current Terraform locks state with a lock file in the bucket (`use_lockfile = true`); the older DynamoDB lock table is deprecated ([S3 backend docs](https://developer.hashicorp.com/terraform/language/backend/s3)). Interviewers who learned Terraform a few years ago may still expect DynamoDB, so know both.
- **Terraform vs OpenTofu:** HashiCorp moved Terraform to the Business Source License in 2023, and the community fork [OpenTofu](https://opentofu.org/) (under the Linux Foundation) stayed open source. They're close to drop-in compatible for most code. It's worth knowing why some companies switched, and that HashiCorp is now part of IBM.

### Ansible

- Inventory, playbooks, roles, idempotent tasks. Running a playbook twice should change nothing the second time.
- `--check` and `--diff` before you run it for real.

## Labs

1. Terraform the network, VM/cluster and database from the [cloud basics](../1-beginner/cloud-basics.md) lab. Remote state with locking.
2. Change a security group in the console. Run `plan` and read what it wants to do.
3. Rename a resource in code and use a `moved` block so Terraform doesn't destroy it.
4. Add `terraform fmt -check`, `validate` and `plan` to CI on pull requests.
5. Write an Ansible playbook that installs and configures Nginx. Run it twice and confirm the second run reports no changes.

## Self-check questions

1. What is Terraform state for, and what happens if two people apply at once without locking?

   <details>
   <summary>Answer</summary>

   State maps the resources in your code to real resource IDs and stores their last known attributes, so Terraform can work out what to create, change or destroy. Without locking, two applies can read the same state, both make changes, and the last writer overwrites the other's state. You end up with resources Terraform doesn't know about (orphans) or duplicate resources. Use a remote backend that supports locking.

   </details>

2. What happens if state drifts from reality?

   <details>
   <summary>Answer</summary>

   `plan` refreshes state from the real world and shows the difference as changes to make. If someone changed something by hand, Terraform will try to put it back to what the code says. If someone deleted a resource, Terraform plans to recreate it. Decide whether the code or reality is right: update the code, use `terraform import` for new things, or let the apply restore it.

   </details>

3. How do you stop Terraform from deleting a production database?

   <details>
   <summary>Answer</summary>

   `lifecycle { prevent_destroy = true }` on the resource, deletion protection on the database itself (most clouds have a flag), requiring human review of `plan` output in CI with a check that fails on any destroy of protected resources, splitting long-lived data resources into their own state so a mistake elsewhere can't reach them, and backups or snapshots that Terraform doesn't manage.

   </details>

4. What does idempotent mean for an Ansible task?

   <details>
   <summary>Answer</summary>

   Running it a second time changes nothing and reports "ok", not "changed". Built-in modules like `file`, `package` and `service` work that way because they check current state first. `command` and `shell` run every time unless you add `creates:`, `removes:` or `changed_when:` to make them idempotent.

   </details>

## Links

- [Terraform tutorials](https://developer.hashicorp.com/terraform/tutorials) and [state docs](https://developer.hashicorp.com/terraform/language/state).
- [Ansible docs](https://docs.ansible.com/).
