# Linux track: zero to staff

One path through every Linux page and lab in this guide, in order. It starts with "what is a shell?" and ends with kernel internals at staff interview depth. Each step says what you need first, what you'll be able to do after it, roughly how long it takes part-time, and a checkpoint to pass before moving on. If you already know a step, test yourself with its checkpoint and skip ahead.

**Total time:** roughly 4-6 months part-time from zero; 4-6 weeks for steps 9-12 if you already run Linux servers.
**You need:** a Linux VM you're allowed to break (local or a cheap cloud instance), and later Docker for the labs.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [The shell and the filesystem](../path/1-beginner/linux-command-line.md) | 1 | 6-10 h |
| 2 | [Users, permissions, sudo and packages](../path/1-beginner/linux-users-permissions-packages.md) | 1 | 6-8 h |
| 3 | [Text processing: grep, regex, sed, awk](../path/1-beginner/text-processing.md) | 1 | 8-10 h |
| 4 | [Shell scripting](../path/1-beginner/shell.md) | 1 | 10-12 h |
| 5 | [Linux fundamentals: processes, signals, memory, filesystems](../path/1-beginner/linux.md) and [hardware and virtualisation](../path/1-beginner/hardware-and-virtualisation.md) | 1 | 13-19 h |
| 6 | [Lab 02: disk full and inode exhaustion](../labs/02-disk-full-inodes/README.md) | 1 | 1-2 h |
| 7 | [Linux administration: systemd, logs, cron, boot, disks, SSH](../path/2-intermediate/linux-admin.md) | 2 | 15-20 h |
| 8 | [Containers](../path/2-intermediate/containers.md) and [lab 03: memory leak and OOMKill](../labs/03-memory-leak-oomkill/README.md) | 2 | 6-8 h |
| 9 | [The troubleshooting method](../interview/rounds/linux-troubleshooting.md), [60-second checklist](../interview/cheatsheets/linux-60-seconds.md) and [scenario bank](../interview/troubleshooting-scenarios.md) | 2-3 | 10-15 h |
| 10 | [Linux internals](../path/4-staff/linux-internals.md) | 4 | 30-40 h |
| 11 | [Lab 08: CPU throttling](../labs/08-cpu-throttling/README.md) and [lab 09: memory pressure](../labs/09-memory-pressure/README.md) | 4 | 3-4 h |
| 12 | [Container runtime internals](../path/4-staff/container-runtime-internals.md) | 4 | 15-20 h |
| Revision | [Rapid-fire Linux questions](../interview/rapid-fire-linux.md) | all | ongoing |

## Step by step

### 1. The shell and the filesystem

- **Prerequisites:** none.
- **You'll learn:** what the kernel, shell and terminal are; the directory tree; moving around; creating, finding and deleting files; redirection and pipes; getting help from `man`.
- **Checkpoint:** you can build a three-command pipeline that answers a question about `/etc/passwd`, and explain what `2>&1` does and why its position matters.

### 2. Users, permissions, sudo and packages

- **Prerequisites:** step 1.
- **You'll learn:** users, groups and UIDs; reading and setting permissions in letters and numbers; umask, setuid, setgid and the sticky bit; safe sudo; apt and dnf side by side.
- **Checkpoint:** you can set up a shared directory where a team can collaborate and others can't see in, and grant one user permission to restart one service and nothing else.

### 3. Text processing

- **Prerequisites:** step 1 (pipes and redirection).
- **You'll learn:** grep, regular expressions (basic and extended), cut, sort, uniq, sed, awk, xargs and jq, all on a real access log.
- **Checkpoint:** from an access log, in one line each, you can produce requests per minute, the error rate, and the average response time per path.

### 4. Shell scripting

- **Prerequisites:** steps 1-3.
- **You'll learn:** scripts, variables, arguments, exit codes, conditions, loops, functions, `set -euo pipefail`, traps and temporary files, ShellCheck; a complete backup script with retention.
- **Checkpoint:** you can write a retry wrapper with exponential backoff and a disk-usage checker that exits non-zero, both ShellCheck-clean, and explain where `set -e` doesn't protect you.

### 5. Linux fundamentals

- **Prerequisites:** steps 1-4.
- **You'll learn:** processes, fork and exec, process states, zombies and orphans; signals; virtual memory, the page cache, swap and the OOM killer; inodes, links and deleted-but-open files; file descriptors; `/proc`; load average; the USE method. Then the [hardware and virtualisation page](../path/1-beginner/hardware-and-virtualisation.md): CPU, memory, disk and network, reading `lscpu`, `free`, `lsblk` and `vmstat`, hypervisors and VMs versus containers, steal time.
- **Checkpoint:** you can answer the self-check questions on that page out loud, and the `easy` and `medium` questions in the "Processes and signals" and "Memory" sections of the [rapid-fire bank](../interview/rapid-fire-linux.md). From the hardware page, you can explain steal time and tell a VM from a container from a shell.

### 6. Lab 02: disk full and inode exhaustion

- **Prerequisites:** step 5 and Docker.
- **You'll practise:** a disk that's full though `du` disagrees, then a filesystem out of inodes, found from symptoms alone.
- **Checkpoint:** the lab's `check.sh` passes after your fix, and you can explain both causes without notes.

### 7. Linux administration

- **Prerequisites:** step 5. This is where you go from using a Linux machine to running one.
- **You'll learn:** writing and hardening systemd services, journald and logrotate, cron and timers, the boot chain, partitions, fstab, LVM, RAID, swap, SSH keys, config, jump hosts, tunnels and hardening.
- **Checkpoint:** on your VM you can add a disk, put it under LVM, mount it at boot safely, grow it online, run a service on it under systemd with restart and hardening, and reach the VM only through SSH keys via a jump host.

### 8. Containers and lab 03

- **Prerequisites:** step 7. Containers are Linux processes with namespaces and cgroups, so they belong in the Linux track.
- **You'll learn:** images, layers, namespaces and cgroups at the level needed to run containers; then a container being OOM-killed at its memory limit.
- **Checkpoint:** you can explain exit code 137 and where in the kernel and in Kubernetes the kill shows up.

### 9. The troubleshooting method

- **Prerequisites:** steps 5-8. This step bridges administration and internals: it's the same knowledge, used under time pressure with an interviewer asking "what next?".
- **You'll learn:** a repeatable method (scope, mitigate, check the host with USE, move outward, one hypothesis at a time), the first ten commands and what each tells you, and 17 worked scenarios.
- **Checkpoint:** you can talk through five scenarios from the bank in 15 minutes each, naming a command and a reason at every step, and get the `medium` and `hard` questions in the rapid-fire "Troubleshooting reflexes" section right.

### 10. Linux internals

- **Prerequisites:** step 9. Expect this to take a while; it's the staff-level page.
- **You'll learn:** the scheduler (CFS and EEVDF), cgroups v2 throttling and memory, namespaces, virtual memory, writeback, reclaim, NUMA, huge pages, the OOM killer, the I/O stack, io_uring, interrupts and softirqs, D state, virtualisation and hardware failures, and perf, strace and eBPF.
- **Checkpoint:** you can answer that page's 16 interview questions out loud with two follow-ups each, and explain CPU throttling under `cpu.max` with numbers.

### 11. Labs 08 and 09

- **Prerequisites:** step 10.
- **You'll practise:** a service throttled at 30% average CPU, and a container thrashing its page cache at its memory limit without ever being killed.
- **Checkpoint:** you find both causes from metrics alone (`cpu.stat`, PSI, `memory.events`) before reading the hints.

### 12. Container runtime internals

- **Prerequisites:** step 10.
- **You'll learn:** kubelet to containerd to runc, overlayfs, PID 1 and signals, capabilities, seccomp, user namespaces, container escapes, image pulls at scale.
- **Checkpoint:** you can trace a container start from the kubelet to `execve`, and say what isolates a container and what doesn't.

## You've finished the track when

- You can answer every question in the [rapid-fire bank](../interview/rapid-fire-linux.md) without looking, including the `hard` ones.
- You've run labs 02, 03, 08 and 09 and can explain each root cause.
- You can do a 45-minute live troubleshooting round, narrating your method, and handle "and how does that work underneath?" follow-ups on whatever you name.
