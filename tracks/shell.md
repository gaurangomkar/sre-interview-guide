# Shell and scripting track: zero to staff

From your first command to writing automation other people trust in production, and knowing when to stop using Bash. It shares its first steps with the [Linux track](linux.md) and hands off to the [programming track](programming.md) for anything bigger than glue.

**Total time:** roughly 6-8 weeks part-time from zero; 2 weeks for steps 5-8 if you already script daily.
**You need:** a Linux machine or VM, and ShellCheck.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [The shell and the filesystem](../path/1-beginner/linux-command-line.md) | 1 | 6-10 h |
| 2 | [Users, permissions, sudo and packages](../path/1-beginner/linux-users-permissions-packages.md) | 1 | 6-8 h |
| 3 | [Text processing: grep, regex, sed, awk, jq](../path/1-beginner/text-processing.md) | 1 | 8-10 h |
| 4 | [Shell scripting](../path/1-beginner/shell.md) | 1 | 10-12 h |
| 5 | [Linux administration: cron, systemd timers, logs](../path/2-intermediate/linux-admin.md) | 2 | 15-20 h |
| 6 | [Python from zero](../path/1-beginner/python-from-zero.md): when a script outgrows Bash | 1 | 15-20 h |
| 7 | [The 60-second Linux checklist](../interview/cheatsheets/linux-60-seconds.md) and [troubleshooting scenarios](../interview/troubleshooting-scenarios.md) | 2-3 | 8-10 h |
| 8 | [Toil and automation](../path/3-advanced/toil-and-automation.md) | 3 | 3-4 h |

## Step by step

### 1. The shell and the filesystem

- **Prerequisites:** none.
- **You'll learn:** what a shell is, navigating the filesystem, files, redirection and pipes, `man`.
- **Checkpoint:** a three-command pipeline that answers a question about `/etc/passwd`, and an explanation of `2>&1`.

### 2. Permissions

- **Prerequisites:** step 1.
- **You'll learn:** the permission bits your scripts need (`chmod +x`), sudo, and why scripts shouldn't run as root without reason.
- **Checkpoint:** the checkpoint on that page.

### 3. Text processing

- **Prerequisites:** step 1.
- **You'll learn:** grep and regular expressions, cut, sort, uniq, sed, awk, xargs, jq.
- **Checkpoint:** from an access log, one line each for requests per minute, error rate, and average response time per path.

### 4. Shell scripting

- **Prerequisites:** steps 1-3.
- **You'll learn:** variables and quoting, arguments, exit codes, conditions, loops, functions, `set -euo pipefail` and its gaps, traps, temporary files, ShellCheck, a complete backup script with retention.
- **Checkpoint:** a retry wrapper with exponential backoff and a disk-usage checker, both ShellCheck-clean.

### 5. Scheduling and logging

- **Prerequisites:** step 4.
- **You'll learn:** cron and systemd timers, where script output goes, journald, logrotate.
- **Checkpoint:** your backup script running from a systemd timer, logging to the journal, with a failure that shows up in `systemctl --failed`.

### 6. When to switch to Python

- **Prerequisites:** step 4.
- **You'll learn:** the same log report written as a tested Python CLI with argparse, exit codes, timeouts and JSON.
- **Checkpoint:** you can say, for a given task, whether you'd write it in Bash or Python and why.

### 7. One-liners under pressure

- **Prerequisites:** steps 3-5.
- **You'll practise:** the commands you reach for in the first minute of an incident, and building one-liners live in a troubleshooting round.
- **Checkpoint:** five scenarios from the bank, each solved with commands typed from memory.

### 8. Toil and automation

- **Prerequisites:** steps 4-6.
- **You'll learn:** what counts as toil, how to measure it, and which automation pays off first.
- **Checkpoint:** a toil inventory for your own work, with the top item automated.

## You've finished the track when

- You can write a Bash script that handles errors, quoting, temporary files and signals correctly, and passes ShellCheck.
- You can answer log questions with a pipeline in under a minute.
- You know when to stop writing Bash and move to Python.
- You can justify automation by the toil it removes.
