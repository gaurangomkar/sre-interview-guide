# Stage 0: Foundations

Linux, shell, networking, Git and one programming language. This is the stage people skip and then regret. Candidates with AWS, Kubernetes and Terraform on their CV still fail Linux rounds ([r/sre, Apr 2026](https://www.reddit.com/r/sre/comments/1shvm3a/lc_grind_or_advanced_k8s_to_cry_alone/)), and beginners who jump straight into Kubernetes YAML describe feeling a "disconnect" because the networking and Linux underneath are missing ([r/devops](https://www.reddit.com/r/devops/comments/d6f3h6/new_to_devops_i_feel_like_i_am_missing_something/)).

**Time:** about 10 weeks part-time. Less if you already work on Linux daily.

## Goals

- Use a Linux shell without looking things up every five minutes.
- Explain processes, signals, memory, filesystems and inodes, permissions and systemd.
- Debug a slow or broken host with a method.
- Explain IP, routing, TCP, DNS, TLS and HTTP well enough to say which one is failing.
- Use Git for branches and pull requests.
- Write small, safe Python programs and Bash scripts.

## Topics

| Topic | What's in it |
|---|---|
| [Linux](linux.md) | processes, signals, memory, filesystems, systemd, performance basics |
| [Shell](shell.md) | Bash you can trust, text processing, cron |
| [Networking](networking.md) | IP, routing, TCP, DNS, TLS, HTTP, the tools to see them |
| [Git](git.md) | commits, branches, rebase vs merge, PR workflow |
| [Programming](programming.md) | Python first (Go optional): files, HTTP, logs, tests |

## Stage labs

1. Get a VM (local VirtualBox/UTM/multipass or a cheap cloud VPS).
2. Serve a small Python app behind Nginx and put TLS on it (Let's Encrypt or a self-signed cert).
3. Break DNS on purpose (wrong record, wrong resolver) and fix it using `dig` and `tcpdump`.
4. Fill the disk. Then exhaust inodes with lots of tiny files. Then delete a large file that a process still has open, and explain why `df` and `du` disagree.
5. Write a Python log parser for the Nginx access log (status counts, top paths, p95 latency if you log it).
6. Wrap it in a Bash script with `set -euo pipefail` and a `trap` for cleanup.
7. Load the box (`stress-ng` or a busy loop) and run through the [60-second checklist](../../interview/cheatsheets/linux-60-seconds.md).

## Self-check (pass before Stage 1)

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

  Good looks like: a repo with a README, a small script with argument parsing and timeouts, tests that run in CI, and a design where running it twice is harmless. For example, it checks whether the record or file already exists before creating it, uses a deterministic name or an idempotency key, and writes to a temp file then renames atomically. You should be able to explain what happens if it dies halfway through.

  </details>

If you can't do these without notes, spend another week here. Everything later assumes it.
