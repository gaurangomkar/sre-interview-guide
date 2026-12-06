#!/usr/bin/env bash
# Replace shell commands with modules that check state first, and restart
# nginx only through a handler that fires when the config changed.
set -euo pipefail
cd "$(dirname "$0")"
cat > ansible/site.yml <<'YAML'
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
YAML
echo "Playbook rewritten. Run it twice: docker compose exec control ansible-playbook -i inventory.ini site.yml"
