# Lab 14: An Ansible deploy that restarts nginx every ten minutes

**Runs on:** docker compose, ansible-core 2.22, Debian 12 targets over SSH. **Time:** 30-45 minutes. **Practises:** Ansible modules versus `shell`, idempotency, handlers, reading `PLAY RECAP`.

Part of the [IaC and config management track](../../tracks/iac.md). Read the [Ansible section of the config management page](../../path/2-intermediate/config-management.md) first if you haven't written a playbook before.

## The story

The shop's front page is served by two nginx boxes, `web1` and `web2`. A playbook deploys the page and the nginx config, and cron runs it every ten minutes so the boxes never drift.

The on-call engineer noticed two things. Every playbook run reports `changed=4` on both hosts, even when nobody has touched anything. And every ten minutes, a few requests fail at the load balancer. The timing matches the cron job.

## Start

```bash
./setup.sh
```

The first run builds two images: a control node with ansible-core and an SSH client, and a Debian target with sshd, Python and nginx. Setup generates an SSH key, starts everything, and runs the playbook twice. Look at the two `PLAY RECAP` blocks it prints.

The playbook lives in `ansible/`. Run it yourself with:

```bash
docker compose exec control ansible-playbook -i inventory.ini site.yml
docker compose exec control ansible-playbook -i inventory.ini site.yml --check --diff
```

### Symptoms

- `changed=4` on both hosts on every run, including the second of two back-to-back runs.
- The nginx master process ID changes after every run: `docker compose exec web1 cat /run/nginx.pid`.
- The page itself is correct: `curl -si localhost:8091` shows `shop v2` and an `X-Served-By` header.

### Your task

Rewrite `ansible/site.yml` so that:

- both servers still serve `shop v2` with the `X-Served-By` header,
- a run where nothing changed reports `changed=0` on both hosts,
- nginx is not restarted (its master PID stays the same) when nothing changed,
- a change to `files/site.conf` still reaches the servers and takes effect.

Then run `./check.sh`.

<details>
<summary>Hint 1: why every task is "changed"</summary>

Ansible can't know what an arbitrary shell command did, so `shell` and `command` tasks report `changed` every time unless you tell them otherwise. Which built-in modules install a package, write a file, or manage a service, and check the current state before acting?

</details>

<details>
<summary>Hint 2: restarting only when needed</summary>

Look up `notify` and `handlers`. A handler runs once at the end of the play, and only if a task that notifies it reported a change.

</details>

<details>
<summary>Solution</summary>

Each task in the original playbook uses `shell` or `command`. The [command module docs](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/command_module.html) say it plainly: these modules always report `changed` unless you set `changed_when`, because Ansible has no idea whether the command changed anything. Worse, the last task restarts nginx unconditionally, which drops in-flight connections on every run. That's the error spike every ten minutes.

The fix is to describe the state you want with modules that compare the current state first:

- `ansible.builtin.apt` with `state: present` checks the package database and does nothing if nginx is installed.
- `ansible.builtin.copy` compares checksums of the source and the destination and only writes when they differ. With `content:` it does the same for an inline string, so it can write the front page too.
- The config task gets `notify: Reload nginx`. The handler runs only when the config file actually changed, and it reloads rather than restarts: on `reload`, nginx starts new workers with the new config and lets old workers finish their requests ([nginx: controlling nginx](https://nginx.org/en/docs/control.html)).
- Starting nginx when it isn't running is a separate, guarded step. In these containers there's no systemd, so the lab uses `pgrep` with `changed_when: false` and a `when:` condition. `check_mode: false` lets that read-only probe run under `--check` too; without it, `command` tasks are skipped in check mode and the `when:` that depends on them has nothing to test. On a normal server you'd use `ansible.builtin.service: name=nginx state=started enabled=true`, which is idempotent by itself.

`./solution.sh` writes this playbook:

```yaml
- name: Web servers
  hosts: web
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

    - name: Write the front page
      ansible.builtin.copy:
        content: "<h1>shop v{{ release }}</h1>\n"
        dest: /var/www/html/index.html
        mode: "0644"

    - name: Check nginx is running
      ansible.builtin.command: pgrep -x nginx
      register: nginx_running
      changed_when: false
      failed_when: false
      check_mode: false

    - name: Start nginx if it isn't running
      ansible.builtin.command: service nginx start
      when: nginx_running.rc != 0

  handlers:
    - name: Reload nginx
      ansible.builtin.command: service nginx reload
```

Run it twice and the second `PLAY RECAP` shows `changed=0`. Now edit `files/site.conf` (add another header, say) and run it again: the config task reports `changed`, the handler fires, and the PID stays the same because it was a reload.

Two habits worth taking from this:

- Run `--check --diff` before a real run. With modules it tells you exactly what would change. With `shell` tasks it can't, because a shell command is skipped in check mode.
- Treat `changed` as a signal. If a scheduled run reports changes, either someone changed the server by hand (drift you want to know about) or a task isn't idempotent (a bug). Either way, alert on it.

</details>
