# Configuration management with Ansible

Part of the [IaC and config management track](../../tracks/iac.md). **Prerequisites:** [the shell](../1-beginner/shell.md), [Linux administration](linux-admin.md) and SSH keys. YAML helps; you'll pick it up here. **Time:** 6-8 hours with the exercises and [lab 14](../../labs/14-ansible-idempotency/).

Terraform creates machines, networks and databases. Configuration management decides what's on the machines: packages, files, users, services. Kubernetes has taken over a lot of that job for applications, but there are still bastion hosts, database servers, Kafka brokers, GPU nodes and plenty of companies running VMs. Ansible is the tool interviewers ask about most, so it gets most of this page. The others get a section at the end.

All the outputs on this page come from ansible-core 2.22.1 against two Debian 12 containers, the same setup as lab 14. Run `../../labs/14-ansible-idempotency/setup.sh` and you can follow along with `docker compose exec control bash`.

## The idea: describe the state, not the steps

A shell script says "run these commands". Run it twice and it runs them twice: the second `useradd` fails, the second `echo >> file` appends a duplicate line.

Configuration management says "this is how the machine should look". The tool checks the current state and only acts on the difference. That property has a name, **idempotency**: applying the same thing twice gives the same result as applying it once, and the second run reports that nothing changed.

Idempotency is what lets you run the same playbook every ten minutes, against a hundred hosts, without fear. It also makes "changed" meaningful. If a scheduled run reports changes, either someone edited a server by hand or a task is broken.

## How Ansible works

- **Agentless, over SSH.** The control node (your laptop or a CI runner) connects to each host over SSH, copies a small Python program for each task, runs it and reads back JSON. Targets need SSH and Python, nothing else.
- **Push.** You run Ansible when you want a change. Nothing on the host pulls config by itself unless you schedule it (cron, `ansible-pull`, a CI job, AWX).
- **Inventory** lists the hosts and groups them.
- **Modules** do the work: `apt`, `copy`, `template`, `service`, `user`, `file` and thousands more. Each one knows how to check current state.
- **Playbooks** are YAML files that map groups of hosts to lists of tasks.

### Inventory

The lab's `inventory.ini`:

```ini
[web]
web1
web2

[web:vars]
ansible_user=root
ansible_ssh_private_key_file=/keys/id_ed25519
ansible_python_interpreter=/usr/bin/python3
```

`[web]` is a group. Hosts can be in many groups, and groups can contain groups (`[prod:children]`). There's always an implicit `all` group. In the cloud you usually use a dynamic inventory plugin that asks the provider's API for instances by tag, so the list never goes stale.

### Ad hoc commands

Before writing a playbook, check you can reach everything:

```text
$ ansible -i inventory.ini web -m ansible.builtin.ping
web1 | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
web2 | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
```

`ping` isn't ICMP. It proves Ansible can SSH in and run Python. Ad hoc commands are handy for one-off questions across a fleet:

```text
$ ansible -i inventory.ini web -a "uptime"
web2 | CHANGED | rc=0 >>
 21:33:18 up 18:46,  0 user,  load average: 0.80, 1.00, 1.01
web1 | CHANGED | rc=0 >>
 21:33:18 up 18:46,  0 user,  load average: 0.80, 1.00, 1.01
```

Note the `CHANGED`. `-a` uses the `command` module, and Ansible can't know whether an arbitrary command changed anything, so it assumes it did. That's the whole problem lab 14 is about.

### Facts

At the start of a play Ansible gathers **facts** about each host: OS, IPs, memory, disks. You can look at them directly:

```text
$ ansible -i inventory.ini web1 -m ansible.builtin.setup -a "filter=ansible_distribution*"
web1 | SUCCESS => {
    "ansible_facts": {
        "ansible_distribution": "Debian",
        "ansible_distribution_major_version": "12",
        "ansible_distribution_release": "bookworm",
        "ansible_distribution_version": "12.15",
        ...
    },
    "changed": false
}
```

In playbooks and templates, read them as `ansible_facts['distribution']`. The older top-level form (`ansible_distribution`) still works in 2.22 but prints a deprecation warning saying it goes away in 2.24.

## Playbooks

A playbook is a list of plays. Each play picks hosts and runs tasks in order, on all hosts in parallel (five at a time by default, set with `forks`):

```yaml
- name: Web servers
  hosts: web
  become: true            # run tasks with sudo; not needed when you log in as root
  vars:
    release: 2
  tasks:
    - name: Install nginx
      ansible.builtin.apt:
        name: nginx-light
        state: present

    - name: Write the site config
      ansible.builtin.copy:
        src: files/site.conf
        dest: /etc/nginx/sites-enabled/default
        mode: "0644"
      notify: Reload nginx

    - name: Make sure nginx is running and starts at boot
      ansible.builtin.service:
        name: nginx
        state: started
        enabled: true

  handlers:
    - name: Reload nginx
      ansible.builtin.service:
        name: nginx
        state: reloaded
```

Read it like this:

- `state: present` means "installed, any version". `state: latest` upgrades every run, which is rarely what you want in production.
- `copy` compares checksums and only writes if the file differs.
- `notify` queues a **handler**. Handlers run once at the end of the play, only if a notifying task reported a change, and only once however many tasks notified them ([handlers docs](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_handlers.html)). So nginx reloads when its config changed and never otherwise.
- Use fully qualified names like `ansible.builtin.copy`. Short names still work, but the long form says exactly which collection the module comes from.

Run it and read the `PLAY RECAP` at the end:

```text
PLAY RECAP *********************************************************************
web1                       : ok=5    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
web2                       : ok=5    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
```

`ok` counts tasks that ran and found nothing to do (or changed something; `changed` is a subset of `ok`). `failed` or `unreachable` above zero means that host stopped partway: the rest of the hosts carry on unless you set `any_errors_fatal` or `max_fail_percentage`.

### When you really need `command` or `shell`

Sometimes no module fits. Make the task honest:

```yaml
- name: Initialise the database once
  ansible.builtin.command: /opt/app/bin/init-db
  args:
    creates: /var/lib/app/.initialised     # skip if this file exists

- name: Read the app version
  ansible.builtin.command: /opt/app/bin/app --version
  register: app_version
  changed_when: false                      # reading never changes anything
```

`creates:` and `removes:` skip the task based on a file. `changed_when:` decides from the output or return code. `register:` saves the result for later tasks.

### Check mode and diff

Run with `--check --diff` before every real run against production. Check mode asks each module what it would do; diff shows file changes:

```text
$ ansible-playbook -i inventory.ini site.yml --check --diff -e release=3 --limit web1
TASK [Write the front page] ****************************************************
--- before: /var/www/html/index.html
+++ after: /var/www/html/index.html
@@ -1 +1 @@
-<h1>shop v2</h1>
+<h1>shop v3</h1>

changed: [web1]
```

Nothing was written. Two flags worth knowing from that command: `-e` sets extra variables (highest precedence), and `--limit` narrows the run to some hosts.

The catch: `command` and `shell` tasks are skipped in check mode, because Ansible can't simulate them. Any later task that depends on their registered result then has nothing to test. For read-only probes, add `check_mode: false` so they run in check mode too. The [check mode docs](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html) cover the details.

## Variables, templates and roles

### Where variables come from

Variables can be set in a lot of places, and the more specific place wins. The full list has more than twenty levels ([variable precedence](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_variables.html#understanding-variable-precedence)). The parts you'll use, lowest to highest:

1. Role defaults (`roles/x/defaults/main.yml`). Meant to be overridden.
2. Inventory `group_vars/all`, then `group_vars/<group>`.
3. Inventory `host_vars/<host>`.
4. Facts gathered from the host.
5. Play `vars:` and `vars_files:`.
6. Role vars (`roles/x/vars/main.yml`). Hard to override on purpose.
7. Task and block vars, `set_fact`, `register`.
8. Extra vars (`-e`). Always win.

A good rule: put tunables in role defaults, environment differences in `group_vars`, and the odd exception in `host_vars`. If you find yourself reasoning about levels 5 to 7, the layout is too clever.

### Templates

`template` renders a [Jinja2](https://jinja.palletsprojects.com/en/stable/templates/) file with the host's variables and facts, then copies it like `copy` does. A login banner template:

```jinja
{{ inventory_hostname }} ({{ ansible_facts['distribution'] }} {{ ansible_facts['distribution_version'] }})
Owned by the {{ motd_team }} team. Problems: {{ motd_oncall }}
{% if env == "prod" %}
PRODUCTION. Changes go through the playbook, not by hand.
{% endif %}
```

On web1 with `env: prod`, it renders:

```text
web1 (Debian 12.15)
Owned by the platform team. Problems: #ops-oncall
PRODUCTION. Changes go through the playbook, not by hand.
```

### Roles

A role is a directory with a fixed layout, so tasks, templates, defaults and handlers for one job live together and can be reused:

```text
roles/motd/
├── defaults/main.yml     # motd_team: platform, motd_oncall: "#ops-oncall"
├── handlers/main.yml     # optional
├── tasks/main.yml        # the template task
├── templates/motd.j2
└── vars/main.yml         # optional
```

And the play that uses it:

```yaml
- name: Login banner
  hosts: web
  vars:
    env: prod
  roles:
    - motd
```

Running it with `-e motd_team=payments --limit web2` overrides the role default for that run: the rendered banner on web2 then says "Owned by the payments team". Shared roles and modules are distributed as **collections** through [Ansible Galaxy](https://galaxy.ansible.com/); pin their versions in a `requirements.yml` the same way you'd pin Python packages.

### Secrets with Ansible Vault

Never commit a plain password. `ansible-vault` encrypts a whole file or a single value with AES256:

```text
$ ansible-vault encrypt_string --vault-password-file /tmp/vp "s3cret" --name db_password
db_password: !vault |
          $ANSIBLE_VAULT;1.1;AES256
          37626231623134333337363266663833393733386539333237373737363332613739343231663764
          ...
```

Paste that into a vars file and commit it. At run time, pass `--vault-password-file` (or `--ask-vault-pass`) and Ansible decrypts it in memory. Add `no_log: true` to tasks that handle the value, or it can show up in output. Many teams skip Vault and look secrets up at run time from a secrets manager instead (AWS Secrets Manager, HashiCorp Vault), which keeps rotation in one place.

## Running it safely against a fleet

- **`serial:`** runs a play in batches (`serial: 2` or `serial: "20%"`) so a bad change hits a few hosts, not all of them. Combine with `max_fail_percentage` to stop the rollout.
- **Health checks between batches:** take the host out of the load balancer, change it, check it (`uri` module against a health endpoint), put it back.
- **`--tags` and `--skip-tags`** run part of a playbook. **`--limit`** narrows hosts. **`--start-at-task`** resumes after a failure.
- **Lint and test:** [ansible-lint](https://docs.ansible.com/projects/lint/) catches non-idempotent patterns and style issues. [Molecule](https://docs.ansible.com/projects/molecule/) spins up containers, applies a role, runs it again to check idempotency, and runs verification tests.
- **Run from CI or AWX,** not from laptops, so every run is logged and uses the same Ansible version.

## Push versus pull, and the other tools

| Tool | Language | Model | Agent | Notes |
| --- | --- | --- | --- | --- |
| [Ansible](https://docs.ansible.com/) | YAML playbooks, Jinja2 | push over SSH | none | Easiest to start. Tasks run in order. |
| [Puppet](https://www.puppet.com/docs/) | Puppet DSL (declarative) | pull | `puppet agent` on each host fetches a compiled catalog from a server | Strong at enforcing state continuously; dependencies between resources are declared, not ordered. |
| [Chef](https://docs.chef.io/) | Ruby DSL (recipes, cookbooks) | pull | Chef Infra Client fetches from Chef Infra Server | Very flexible because it's Ruby; steeper to learn. |
| [Salt](https://docs.saltproject.io/) | YAML states with Jinja2 | push and pull | `salt-minion` connected to a master (ZeroMQ by default); `salt-ssh` for agentless | Fast parallel execution across large fleets; event bus for reactive automation. |

**Pull** tools converge every host on a schedule without anyone running anything, so drift gets corrected automatically. The cost is an agent and a server to run and secure. **Push** tools are simpler and only act when asked, so drift sits there until the next run, unless you schedule runs yourself.

The bigger shift is that many teams now avoid configuring long-lived servers at all. They bake images (Packer, Dockerfiles), boot them with cloud-init for the last few settings, and replace hosts instead of changing them. Configuration management is still how those images get built and how the remaining stateful servers stay consistent.

## Exercises

All of these run against lab 14's containers. Start it with `./setup.sh` in `labs/14-ansible-idempotency` and work in its `ansible/` directory.

1. Use an ad hoc command to find out how much free disk each web server has, without writing a playbook.

   <details>
   <summary>Solution</summary>

   ```bash
   docker compose exec control ansible -i inventory.ini web -a "df -h /"
   ```

   It reports `CHANGED` because it uses `command`; nothing actually changed. For structured data, `-m ansible.builtin.setup -a "filter=ansible_mounts"` returns the same information as facts.

   </details>

2. Add a task that creates a `deploy` user with a home directory and the shell `/bin/bash`. Run the playbook twice. What does the second run report for that task?

   <details>
   <summary>Solution</summary>

   ```yaml
   - name: Deploy user
     ansible.builtin.user:
       name: deploy
       shell: /bin/bash
       create_home: true
   ```

   First run: `changed`. Second run: `ok`, because the `user` module checks `/etc/passwd` first.

   </details>

3. This task appends a line every run. Make it idempotent.

   ```yaml
   - name: Raise the open files limit
     ansible.builtin.shell: echo "* soft nofile 65536" >> /etc/security/limits.conf
   ```

   <details>
   <summary>Solution</summary>

   ```yaml
   - name: Raise the open files limit
     ansible.builtin.lineinfile:
       path: /etc/security/limits.conf
       line: "* soft nofile 65536"
   ```

   `lineinfile` adds the line only if it isn't there. Better still, drop a whole file into `/etc/security/limits.d/` with `copy`, so you own the file and don't edit one you share with the package.

   </details>

4. Turn `files/site.conf` into a template that sets `worker_connections` from a variable defaulting to 1024, with `web2` overridden to 2048 through `host_vars`.

   <details>
   <summary>Solution</summary>

   `worker_connections` belongs in the `events` block of `nginx.conf`, so template that file: `templates/nginx.conf.j2` with `worker_connections {{ nginx_worker_connections }};` inside `events { }`, a `template` task to `/etc/nginx/nginx.conf` that notifies the reload handler, `nginx_worker_connections: 1024` in `group_vars/web.yml`, and `nginx_worker_connections: 2048` in `host_vars/web2.yml`. Host vars beat group vars. Run with `--check --diff` first and you'll see the different values per host. Add `validate: nginx -t -c %s` to the template task so a broken config is never put in place.

   </details>

5. Make the deploy play roll through one host at a time and stop if any host fails.

   <details>
   <summary>Solution</summary>

   ```yaml
   - name: Web servers
     hosts: web
     serial: 1
     max_fail_percentage: 0
   ```

   With `serial: 1`, the whole play (tasks and handlers) finishes on web1 before web2 starts. `max_fail_percentage: 0` aborts the remaining batches after any failure.

   </details>

6. Encrypt a database password with Ansible Vault and use it in a template without it appearing in the output of `-v`.

   <details>
   <summary>Solution</summary>

   Put the output of `ansible-vault encrypt_string ... --name db_password` into `group_vars/web.yml`, reference `{{ db_password }}` in the template, add `no_log: true` to any task that prints or passes the value as a module argument, and run with `--vault-password-file`. The `template` task's diff would show the decrypted value, so either don't use `--diff` for that task (`diff: false` on the task) or keep secrets in their own file.

   </details>

## Interview questions

1. What does idempotent mean, and how do you test that a role is idempotent? `easy`

   <details>
   <summary>Answer</summary>

   Applying it twice leaves the system in the same state as applying it once, and the second run reports no changes. Test it by running the role twice against a fresh host and failing if the second run has `changed` above zero. Molecule does exactly that in its default test sequence; you can also do it in CI with two `ansible-playbook` runs and a check of the recap.

   </details>

2. Your scheduled Ansible run reports `changed=3` on one host every time. How do you investigate? `medium`

   <details>
   <summary>Answer</summary>

   Run it with `--check --diff --limit thathost` to see which tasks change and what they'd change. Then sort them: a task that's always changed (`shell`, `command` without `changed_when`, `state: latest`, a template with a timestamp in it) is a bug in the playbook; a task that flips something back each time means something else on the host is also managing that file or setting, like a package post-install script, another tool, or a person. Fix the playbook or remove the competing writer. Either way, a stable run should report zero changes so that a non-zero result means something.

   </details>

3. Ansible versus Terraform: when would you use each? `easy`

   <details>
   <summary>Answer</summary>

   Terraform provisions infrastructure through cloud APIs and keeps state, so it knows what it created and can plan deletions. Ansible configures what's on hosts and has no state: it checks each host on every run and doesn't know about things it no longer manages. The common split is Terraform for networks, VMs, databases and DNS, and Ansible (or images plus cloud-init) for the OS and software. Ansible can call cloud APIs and Terraform can run provisioners, but each is awkward at the other's job.

   </details>

4. Explain variable precedence in Ansible with an example of where it bites. `medium`

   <details>
   <summary>Answer</summary>

   More specific sources win: role defaults lose to inventory group vars, which lose to host vars, then play vars, role vars, task vars and extra vars on top. The usual bite: someone sets a value in `roles/x/vars/main.yml` instead of `defaults/main.yml`, and then nobody can override it from inventory, because role vars sit above inventory vars. The other is `-e` in a CI job that silently overrides what every environment's `group_vars` says. Keep tunables in role defaults and use `-e` sparingly.

   </details>

5. Push (Ansible) versus pull (Puppet, Chef): what are the trade-offs? `medium`

   <details>
   <summary>Answer</summary>

   Pull agents converge every host on a schedule, so drift is corrected without anyone acting and new hosts configure themselves on boot. The cost is an agent on every host and a central server that must be available, scaled and secured, and a change goes out at the next agent run rather than when you choose. Push needs only SSH and runs when you run it, which makes rollouts explicit and easy to batch and watch, but drift persists until the next run and the control node needs network access to every host. Many push users schedule runs from CI to get pull-like convergence.

   </details>

6. You need to apply a kernel parameter change to 500 hosts behind a load balancer without an outage. Describe the playbook. `hard`

   <details>
   <summary>Answer</summary>

   Use `serial` batches (say 5% at a time) with `max_fail_percentage` low. For each host: drain it from the load balancer (API call with `delegate_to: localhost`), apply the change with `ansible.posix.sysctl` (it writes the persistent config and sets the live value), reboot with the `reboot` module if the change needs it, wait for the service health check with `uri` and `until`/`retries`, then add the host back. Run `--check --diff` on one canary host first, then a single small batch, and watch error rates before letting it continue. Make sure the playbook is idempotent so a rerun after an abort skips hosts already done.

   </details>

## Checkpoint: you can now

- Explain idempotency and why `shell` tasks break it.
- Write an inventory, run ad hoc commands and read facts.
- Write a playbook with modules, handlers, templates and a role, and read its `PLAY RECAP`.
- Use `--check --diff`, `--limit`, `-e`, `serial` and Vault.
- Compare Ansible with Puppet, Chef and Salt, and say when you'd bake images instead.

**Next:** do [lab 14](../../labs/14-ansible-idempotency/), then [IaC at scale](../4-staff/iac-at-scale.md) for state, drift and pipelines at staff depth.
