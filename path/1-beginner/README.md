# Tier 1: Beginner

Linux, networking, scripting, Git, one cloud and the basics of monitoring. This is the part people skip and then regret. Linux and troubleshooting rounds still show up at Google, Meta and Apple; for example, a 2024 Google SRE-SE candidate described a Linux/Unix fundamentals round on parent and child processes and system calls, next to a "troubleshoot a 502" round ([r/sre, Sep 2024](https://www.reddit.com/r/sre/comments/1fhki82/)). Kubernetes and Terraform make far more sense once the Linux and networking underneath are familiar.

**Time:** about 10-12 weeks part-time. Less if you already work on Linux every day.

When you can pass this tier, the [staff depth tier](../4-staff/README.md) goes much deeper on the same Linux and networking topics. You don't need it yet.

## Learning goals

- Use a Linux shell without looking things up every five minutes.
- Explain processes, signals, memory, filesystems and inodes, permissions and systemd.
- Debug a slow or broken host with a method, not guesses.
- Explain IP, routing, TCP, DNS, TLS and HTTP well enough to say which one is failing.
- Use Git for branches and pull requests.
- Write small, safe Python programs and Bash scripts.
- Build a small network, a VM and an IAM role in one cloud.
- Know what to monitor on a host and a service, and what's worth a page.

## Reading list

Work through these in order. For Linux from zero, follow the [Linux track](../../tracks/linux.md), which also orders the later Linux pages and labs.

| Page | What's in it |
|---|---|
| [The shell and the filesystem](linux-command-line.md) | from zero: what a shell is, the directory tree, files, pipes, getting help |
| [Users, permissions and packages](linux-users-permissions-packages.md) | users and groups, permissions, umask, special bits, sudo, apt and dnf |
| [Text processing](text-processing.md) | grep, regex, sed, awk, xargs, jq on a real log |
| [Shell scripting](shell.md) | first script to safe production scripts, with a worked backup script |
| [Linux](linux.md) | processes, signals, memory, filesystems, systemd, performance basics |
| [Hardware and virtualisation](hardware-and-virtualisation.md) | CPU, memory, disk, network, VMs vs containers, steal time |
| [Networking from zero](networking-from-zero.md) | packets, layers, IP addresses and CIDR, routing, ARP, ports, a TCP handshake in tcpdump |
| [Networking](networking.md) | IP, routing, TCP, DNS, TLS, HTTP, the tools to see them |
| [Git](git.md) | commits, branches, rebase vs merge, PR workflow |
| [Python from zero](python-from-zero.md) | first program to a tested CLI log tool: types, dicts, files, exceptions, argparse, HTTP with timeouts |
| [Programming](programming.md) | Python first (Go optional): files, HTTP, logs, tests |
| [Cloud basics](cloud-basics.md) | pick one cloud; VPC, IAM, compute, storage, managed DB, load balancers |
| [Monitoring basics](monitoring-basics.md) | symptoms vs causes, host signals, logs, what deserves a page |

Outside reading: [School of SRE](https://linkedin.github.io/school-of-sre/) (LinkedIn's free course, Level 101), [The Art of Command Line](https://github.com/jlevy/the-art-of-command-line), and [what happens when you type a URL](https://github.com/alex/what-happens-when).

## Labs

Your own machine:

1. Get a VM (local VirtualBox/UTM/multipass or a cheap cloud VPS).
2. Serve a small Python app behind Nginx and put TLS on it (Let's Encrypt or a self-signed cert).
3. Break DNS on purpose (wrong record, wrong resolver) and fix it using `dig` and `tcpdump`.
4. Fill the disk. Then exhaust inodes with lots of tiny files. Then delete a large file that a process still has open, and explain why `df` and `du` disagree.
5. Write a Python log parser for the Nginx access log (status counts, top paths, p95 latency if you log it).
6. Wrap it in a Bash script with `set -euo pipefail` and a `trap` for cleanup.
7. Load the box (`stress-ng` or a busy loop) and run through the [60-second checklist](../../interview/cheatsheets/linux-60-seconds.md).
8. Add node_exporter and an uptime check (see [monitoring basics](monitoring-basics.md)).

From the [break-and-fix labs](../../labs/README.md):

| Lab | Why now |
|---|---|
| [02 Disk full and inodes](../../labs/02-disk-full-inodes/) | `df` vs `du`, deleted-but-open files, inodes |
| [05 TLS certificate expiry](../../labs/05-tls-cert-expiry/) | reading a cert with `openssl`, and a reload nobody did |
| [01 DNS failure](../../labs/01-dns-failure/) | runs on kind, but the debugging is pure DNS; try it at the end of this tier |

## Self-checks

Answer these out loud before opening the answers.

- Someone gives you SSH to a host that's "slow". Talk through what you'd run, in order, and what each result would tell you.

  <details>
  <summary>What good looks like</summary>

  Start broad, then narrow. `uptime` for the load trend, `dmesg -T | tail` for OOM kills and disk errors, `vmstat 1` for run queue, swap and iowait, `mpstat -P ALL 1` for one hot core, `pidstat 1` for the culprit process, `iostat -xz 1` for disk saturation, `free -m`, `sar -n DEV,TCP,ETCP 1` for network errors and retransmits, then the app's own logs and latency by endpoint. Say what each result rules in or out as you go. Before all of that, ask whether this host is the only slow one; if they're all slow, the problem is probably shared. The [60-second checklist](../../interview/cheatsheets/linux-60-seconds.md) is the same list with notes.

  </details>

- Explain the difference between a TLS failure and a DNS failure, and how you'd tell them apart from the client side.

  <details>
  <summary>What good looks like</summary>

  DNS fails before any connection is made: you get "could not resolve host", NXDOMAIN or SERVFAIL, and `dig name` shows the problem. TLS fails after TCP connects: the name resolved and port 443 answered, but the handshake failed (expired or untrusted cert, wrong name, protocol or cipher mismatch). From the client: `dig +short name` first, then `nc -vz ip 443` (or `curl -v`) to show TCP works, then `openssl s_client -connect host:443 -servername host` to see the handshake and the cert. [Lab 01](../../labs/01-dns-failure/) and [lab 05](../../labs/05-tls-cert-expiry/) let you see both.

  </details>

- Show a small Python tool in a Git repo that's safe to run twice (no duplicate side effects).

  <details>
  <summary>What good looks like</summary>

  A repo with a README, a small script with argument parsing and timeouts, tests that run in CI, and a design where running it twice is harmless. For example, it checks whether the record or file already exists before creating it, uses a deterministic name or an idempotency key, and writes to a temp file then renames atomically. You should be able to explain what happens if it dies halfway through.

  </details>

- Draw the network for a web app in your cloud: where the load balancer, app servers and database sit, and how traffic gets in and out.

  <details>
  <summary>What good looks like</summary>

  A VPC with public subnets for the load balancer (and a NAT gateway) and private subnets for app servers and the database, spread over at least two zones. Inbound traffic hits the load balancer, which forwards to app servers; security groups allow only the load balancer to reach the app port and only the app servers to reach the database. Outbound traffic from private subnets goes through NAT. App servers use an IAM role, not keys on disk.

  </details>

- Your service went down for ten minutes last night and nobody noticed until a customer emailed. What monitoring would you add first?

  <details>
  <summary>What good looks like</summary>

  An external black-box check on a real user path (not just `/health`), with a short timeout, that pages when it fails a few times in a row. Then error rate and latency from the service itself. Then host basics on a dashboard. Explain why you'd page on the first two and not on CPU.

  </details>

## You're ready for the intermediate tier when

- You can debug a slow host and a failing HTTPS request without notes, and say what each command told you.
- You can explain what happens when you type a URL, from DNS to the rendered page, for ten minutes with follow-ups.
- You've written a Python script and a Bash script that someone else could run safely, and they're in Git.
- You've built a VM, a network and an IAM role in one cloud, and torn them down.
- You've finished labs 02 and 05 without opening the hints.

If you can't do these yet, spend another week or two here. Everything later assumes it.
