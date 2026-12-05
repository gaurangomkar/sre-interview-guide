# Shell

You'll use Bash every day and in most troubleshooting rounds. It's fine for one-liners and glue. It's a poor choice for a full coding interview problem; use Python or Go for that ([TechScreen 2026](https://techscreen.app/articles/site-reliability-engineer-interview-guide-2026) makes the same point).

## What to understand

- **Pipes and redirection:** `|`, `>`, `>>`, `2>&1`, `<`, here-docs. Know that `cmd > file 2>&1` and `cmd 2>&1 > file` are different.
- **Exit codes:** 0 is success. `$?` holds the last one. `&&` and `||` chain on them.
- **Quoting:** double quotes expand variables, single quotes don't. Quote your variables (`"$file"`), always.
- **Text tools:** `grep`, `sed`, `awk`, `sort`, `uniq -c`, `cut`, `tr`, `xargs`, `find`, `jq` for JSON.
- **Safe scripts:**
  - `set -euo pipefail`: exit on error, on unset variables, and when any command in a pipeline fails.
  - `trap 'cleanup' EXIT` to remove temp files even when the script fails.
  - `mktemp` for temp files, never fixed paths in `/tmp`.
  - Make scripts idempotent: safe to run twice.
- **Job control and processes:** `&`, `jobs`, `fg`, `nohup`, `wait`, `timeout`.
- **cron and systemd timers:** cron runs with a minimal environment. Most "works in my shell, fails in cron" bugs are `PATH` or missing env vars.

## Useful one-liners to be able to write from scratch

```bash
# top 10 client IPs in an nginx access log
awk '{print $1}' access.log | sort | uniq -c | sort -rn | head

# count HTTP status codes
awk '{print $9}' access.log | sort | uniq -c | sort -rn

# lines with 5xx in the last 1000 lines
tail -n 1000 access.log | awk '$9 ~ /^5/'

# biggest directories under /var, one level deep
du -xh --max-depth=1 /var 2>/dev/null | sort -h | tail

# files deleted but still open
lsof +L1
```

## Labs

1. Do OverTheWire Bandit up to level 20 or so.
2. Write a backup script: tar a directory into a timestamped file, keep the last 7, log what it did. Use `set -euo pipefail`, `trap`, `mktemp`. Run it from cron. Break it (remove write permission on the target) and make sure it fails loudly.
3. Run [ShellCheck](https://www.shellcheck.net/) on every script you write. Fix what it finds.
4. Take your Nginx log from the Stage 0 lab and answer five questions with one-liners: requests per minute, top paths, 5xx count, slowest requests, unique user agents.

A LinkedIn post by Sai Chowdary Kukkapalli put it well: type the scripts, run them, break them, fix them. Reading scripts doesn't teach you much.

## Self-check questions

1. What does `set -euo pipefail` do, and what can still go wrong with it on?
2. Why does a script work in your terminal but fail in cron?
3. Difference between `$*` and `"$@"`?
4. How do you make sure a temp file is removed even if the script crashes?
5. Write a one-liner to count 500s per minute from an access log.

## Links

- [Greg's Wiki BashGuide](https://mywiki.wooledge.org/BashGuide) and [BashPitfalls](https://mywiki.wooledge.org/BashPitfalls).
- [ShellCheck](https://www.shellcheck.net/).
- [OverTheWire Bandit](https://overthewire.org/wargames/bandit/).
- [School of SRE](https://linkedin.github.io/school-of-sre/): Linux and shell modules.
