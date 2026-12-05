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
4. Take your Nginx log from the beginner-tier lab and answer five questions with one-liners: requests per minute, top paths, 5xx count, slowest requests, unique user agents.

A LinkedIn post by Sai Chowdary Kukkapalli put it well: type the scripts, run them, break them, fix them. Reading scripts doesn't teach you much.

## Self-check questions

1. What does `set -euo pipefail` do, and what can still go wrong with it on?

   <details>
   <summary>Answer</summary>

   `-e` exits when a command fails, `-u` treats unset variables as errors, and `-o pipefail` makes a pipeline fail if any part fails, not only the last. Still wrong with it on: `-e` is ignored inside `if` conditions, `&&`/`||` lists and functions called from them; a failure inside `$(...)` in a `local` declaration is swallowed (`local x=$(false)` succeeds); `grep` returning 1 for "no match" kills the script; and a pipeline into `head` can fail with SIGPIPE. It's a safety net, not error handling.

   </details>

2. Why does a script work in your terminal but fail in cron?

   <details>
   <summary>Answer</summary>

   cron runs with a minimal environment: a short `PATH`, no shell profile or aliases, a different working directory (usually home), often `sh` instead of `bash`, no terminal, and none of your environment variables. Use absolute paths, set `PATH` and `SHELL` at the top of the crontab or script, `cd` explicitly, and redirect output to a log so you can see errors. Also check that `%` is escaped in the crontab line.

   </details>

3. Difference between `$*` and `"$@"`?

   <details>
   <summary>Answer</summary>

   Unquoted, both split every argument on whitespace and expand globs. Quoted, `"$*"` joins all arguments into one string (separated by the first character of `IFS`), while `"$@"` expands to each argument as its own word, preserved exactly. Use `"$@"` when passing arguments through to another command.

   </details>

4. How do you make sure a temp file is removed even if the script crashes?

   <details>
   <summary>Answer</summary>

   Create it with `mktemp`, then set a trap right away: `tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT`. The EXIT trap runs on normal exit and on `set -e` failures; add `INT TERM` if you also want it on Ctrl-C and kill. Nothing runs on SIGKILL, so for important cleanup also put temp files somewhere that gets cleared (like a tmpfs `/tmp`).

   </details>

5. Write a one-liner to count 500s per minute from an access log.

   <details>
   <summary>Answer</summary>

   For the common nginx/Apache combined format, where field 4 is `[05/Dec/2026:10:15:32` and field 9 is the status:

   ```bash
   awk '$9 == 500 { print substr($4, 2, 17) }' access.log | sort | uniq -c
   ```

   `substr($4, 2, 17)` keeps `05/Dec/2026:10:15`, so each line counts one minute. Check the format before trusting field numbers; a quoted user agent with spaces doesn't move them, but a custom log format will.

   </details>

## Links

- [Greg's Wiki BashGuide](https://mywiki.wooledge.org/BashGuide) and [BashPitfalls](https://mywiki.wooledge.org/BashPitfalls).
- [ShellCheck](https://www.shellcheck.net/).
- [OverTheWire Bandit](https://overthewire.org/wargames/bandit/).
- [School of SRE](https://linkedin.github.io/school-of-sre/): Linux and shell modules.
