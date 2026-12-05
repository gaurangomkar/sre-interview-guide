# Infrastructure as code

Terraform for provisioning, Ansible (or similar) for configuring hosts. HashiCorp and Salesforce Dublin reports both mention Terraform depth; Mastercard technicals have included Ansible playbooks (see [companies/](../../companies/README.md)).

## What to understand

### Terraform

- Providers, resources, data sources, variables, outputs.
- **State** maps your config to real resources. Keep it remote (S3 + locking, GCS, Terraform Cloud), never in Git, and never edit it by hand unless you know exactly why.
- **Plan then apply.** Read every plan. A "destroy and recreate" on a database is how outages happen.
- **Drift:** someone changes a resource in the console. The next plan tries to put it back (or fails). Decide whether the code or the console is right, then fix one of them.
- Modules for reuse. Keep them boring.
- `terraform import`, `moved` blocks, `lifecycle { prevent_destroy = true }` on things you can't afford to lose.
- Plan in CI on every PR; apply from CI on merge, not from laptops.

### Ansible

- Inventory, playbooks, roles, idempotent tasks. Running a playbook twice should change nothing the second time.
- `--check` and `--diff` before you run it for real.

## Labs

1. Terraform the network, VM/cluster and database from the [cloud](cloud.md) lab. Remote state with locking.
2. Change a security group in the console. Run `plan` and read what it wants to do.
3. Rename a resource in code and use a `moved` block so Terraform doesn't destroy it.
4. Add `terraform fmt -check`, `validate` and `plan` to CI on pull requests.
5. Write an Ansible playbook that installs and configures Nginx. Run it twice and confirm the second run reports no changes.

## Self-check questions

1. What is Terraform state for, and what happens if two people apply at once without locking?
2. What happens if state drifts from reality?
3. How do you stop Terraform from deleting a production database?
4. What does idempotent mean for an Ansible task?

## Links

- [Terraform tutorials](https://developer.hashicorp.com/terraform/tutorials) and [state docs](https://developer.hashicorp.com/terraform/language/state).
- [Ansible docs](https://docs.ansible.com/).
