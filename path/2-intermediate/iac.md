# Infrastructure as code

Part of the [IaC and config management track](../../tracks/iac.md). **Prerequisites:** [cloud basics](../1-beginner/cloud-basics.md), [the shell](../1-beginner/shell.md) and [Git](../1-beginner/git.md). **Time:** 6-8 hours including the Terraform walkthrough.

Terraform for provisioning, Ansible (or similar) for configuring hosts. HashiCorp and Salesforce Dublin reports both mention Terraform depth; Mastercard technicals have included Ansible playbooks (see [companies/](../../companies/README.md)).

> **Staff depth:** for what happens underneath and staff-level interview questions, see [IaC at scale](../4-staff/iac-at-scale.md).

## Terraform from zero

You don't need a cloud account to learn the workflow. The `local` provider manages files on your own disk, which is enough to see init, plan, apply, state and drift. Install Terraform from the [install page](https://developer.hashicorp.com/terraform/install) (or OpenTofu; the commands are the same with `tofu` in place of `terraform`). The output below is from Terraform 1.17.3.

Make an empty directory with one file, `main.tf`:

```hcl
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

variable "env" {
  type    = string
  default = "dev"
}

resource "local_file" "config" {
  filename = "${path.module}/out/${var.env}.conf"
  content  = "env=${var.env}\nreplicas=2\n"
}

output "config_path" {
  value = local_file.config.filename
}
```

The parts:

- **`terraform { required_providers }`** says which providers this code needs and which versions. A provider is a plugin that knows one API: AWS, Kubernetes, Cloudflare, or here, the local filesystem.
- **`variable`** is an input. Set it with `-var env=prod`, a `.tfvars` file or `TF_VAR_env`.
- **`resource "local_file" "config"`** is something Terraform creates and owns. Its address is `local_file.config`. `${...}` interpolates values.
- **`output`** prints a value after apply and makes it readable by other code.

Now the workflow:

1. `terraform init` downloads the provider into `.terraform/` and writes `.terraform.lock.hcl`, which records the exact provider version and checksums. Commit the lock file; ignore `.terraform/`.
2. `terraform plan` compares the code with the state and shows what it would do:

   ```text
   Terraform will perform the following actions:

     # local_file.config will be created
     + resource "local_file" "config" {
         + content              = <<-EOT
               env=dev
               replicas=2
           EOT
         + content_sha256       = (known after apply)
         + file_permission      = "0777"
         + filename             = "./out/dev.conf"
         + id                   = (known after apply)
         ...
       }

   Plan: 1 to add, 0 to change, 0 to destroy.
   ```

   `+` is create, `~` is update in place, `-` is destroy, and `-/+` is destroy then create (a replacement). "Known after apply" values only exist once the real thing does, like a cloud resource's ID.

3. `terraform apply` shows the plan again, asks for `yes`, and makes the changes. Afterwards there's a `terraform.tfstate` file recording what Terraform created.
4. `terraform state list` shows the addresses it manages; `terraform state show local_file.config` shows the stored attributes.
5. Change `replicas=2` to `replicas=3` and plan again. The local provider can't edit a file in place, so the plan shows a replacement. On a cloud provider, some attribute changes are in-place updates and some force replacement; the plan marks the ones that do with `# forces replacement`. That marker on a database is the line to look for in every review.
6. Delete `out/dev.conf` by hand and plan again. Terraform refreshes, notices the file is gone, and plans to create it. That's drift detection in miniature.
7. `terraform destroy` removes everything in the state.

The state file is the thing to respect. It's how Terraform knows that `local_file.config` is that file and not some other one. Lose it and Terraform thinks nothing exists and tries to create everything again; on a cloud that means duplicates or name clashes. That's why teams keep it in a remote backend with locking, covered below.

### Exercises

1. Add a second variable, `replicas` (number, default 2), and use it in the content. Plan with `-var replicas=5`. What does the plan show?

   <details>
   <summary>Solution</summary>

   ```hcl
   variable "replicas" {
     type    = number
     default = 2
   }
   # content = "env=${var.env}\nreplicas=${var.replicas}\n"
   ```

   If the file already exists, the plan shows `local_file.config` must be replaced, with the content diff from 2 to 5. If not, it shows a create with `replicas=5` in the content.

   </details>

2. Create two files, one per environment, from a single resource block.

   <details>
   <summary>Solution</summary>

   ```hcl
   resource "local_file" "config" {
     for_each = toset(["dev", "prod"])
     filename = "${path.module}/out/${each.key}.conf"
     content  = "env=${each.key}\n"
   }
   ```

   The addresses become `local_file.config["dev"]` and `local_file.config["prod"]`. Use `for_each` over a set or map rather than `count`: with `count`, removing the first item shifts every index and Terraform replaces the rest.

   </details>

3. You renamed `local_file.config` to `local_file.app_config`. Plan shows one destroy and one create. Stop that without touching state by hand.

   <details>
   <summary>Solution</summary>

   ```hcl
   moved {
     from = local_file.config
     to   = local_file.app_config
   }
   ```

   The plan now shows the resource has moved, with no destroy. On a database, this is the difference between a rename and an outage.

   </details>

4. Two engineers run `terraform apply` at the same time against the same local state file. What can go wrong, and what fixes it?

   <details>
   <summary>Solution</summary>

   Both read the same starting state, both make changes, and whichever writes the state last wins; the other's resources exist but aren't in state. A remote backend with locking fixes it: the second apply waits or fails with a lock error. Running applies only from CI, one at a time per state, is the process fix on top.

   </details>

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
- The full walkthrough, with real output, exercises and the Puppet/Chef/Salt comparison, is on [configuration management with Ansible](config-management.md). [Lab 14](../../labs/14-ansible-idempotency/) is a broken playbook to fix.

## Labs

1. Terraform the network, VM/cluster and database from the [cloud basics](../1-beginner/cloud-basics.md) lab. Remote state with locking.
2. Change a security group in the console. Run `plan` and read what it wants to do.
3. Rename a resource in code and use a `moved` block so Terraform doesn't destroy it.
4. Add `terraform fmt -check`, `validate` and `plan` to CI on pull requests.
5. Write an Ansible playbook that installs and configures Nginx. Run it twice and confirm the second run reports no changes.

## Self-check questions

1. What is Terraform state for, and what happens if two people apply at once without locking? `easy`

   <details>
   <summary>Answer</summary>

   State maps the resources in your code to real resource IDs and stores their last known attributes, so Terraform can work out what to create, change or destroy. Without locking, two applies can read the same state, both make changes, and the last writer overwrites the other's state. You end up with resources Terraform doesn't know about (orphans) or duplicate resources. Use a remote backend that supports locking.

   </details>

2. What happens if state drifts from reality? `medium`

   <details>
   <summary>Answer</summary>

   `plan` refreshes state from the real world and shows the difference as changes to make. If someone changed something by hand, Terraform will try to put it back to what the code says. If someone deleted a resource, Terraform plans to recreate it. Decide whether the code or reality is right: update the code, use `terraform import` for new things, or let the apply restore it.

   </details>

3. How do you stop Terraform from deleting a production database? `medium`

   <details>
   <summary>Answer</summary>

   `lifecycle { prevent_destroy = true }` on the resource, deletion protection on the database itself (most clouds have a flag), requiring human review of `plan` output in CI with a check that fails on any destroy of protected resources, splitting long-lived data resources into their own state so a mistake elsewhere can't reach them, and backups or snapshots that Terraform doesn't manage.

   </details>

4. What does idempotent mean for an Ansible task? `easy`

   <details>
   <summary>Answer</summary>

   Running it a second time changes nothing and reports "ok", not "changed". Built-in modules like `file`, `package` and `service` work that way because they check current state first. `command` and `shell` run every time unless you add `creates:`, `removes:` or `changed_when:` to make them idempotent.

   </details>

## Checkpoint: you can now

- Write a small Terraform configuration with a provider, variables, a resource and an output.
- Run init, plan, apply and destroy, and read a plan, including `# forces replacement`.
- Explain what state is, why it lives in a locked remote backend, and what drift looks like.
- Use `for_each`, `moved` and `prevent_destroy`.

**Next:** [configuration management with Ansible](config-management.md), then [CI/CD](cicd.md) to run all of this from a pipeline.

## Links

- [Terraform tutorials](https://developer.hashicorp.com/terraform/tutorials) and [state docs](https://developer.hashicorp.com/terraform/language/state).
- [Ansible docs](https://docs.ansible.com/).
