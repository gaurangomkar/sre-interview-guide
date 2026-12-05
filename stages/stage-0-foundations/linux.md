# Linux

The Linux round is where SRE interviews differ most from SWE interviews. Google's SRE-SE track, Meta's Production Engineer loop, Apple and LinkedIn all have rounds that go deep here (see [companies/](../../companies/README.md)). You need to understand what the kernel is doing, not just which command to type.

## What to understand

### Processes

- A process is a running program with its own address space, file descriptors and credentials. Threads share the address space.
- New processes are made with `fork()` (copy the parent) then usually `exec()` (replace the program). That's how your shell runs every command.
- **Zombie:** the child exited but the parent hasn't called `wait()`. It holds a PID and an entry in the process table, nothing else. You can't kill a zombie; you fix or kill the parent.
- **Orphan:** the parent died first. It gets re-parented to PID 1 (or a subreaper), which reaps it.
- **Process states** in `ps`/`top`: `R` running/runnable, `S` interruptible sleep, `D` uninterruptible sleep (usually waiting on I/O, often NFS or a dying disk), `Z` zombie, `T` stopped.
- A process stuck in `D` ignores signals, including SIGKILL, until the I/O returns. That's a common interview question.

### Signals

- `SIGTERM` (15) asks a process to exit. It can catch it and clean up.
- `SIGKILL` (9) can't be caught or ignored. The kernel removes the process. No cleanup, no flushed buffers.
- `SIGHUP` is traditionally "reload config" for daemons, and is what a process gets when its terminal goes away. That's why a job started in a plain SSH session dies when SSH drops, and why it survives inside `tmux`/`screen` (the tmux server isn't attached to your SSH terminal).
- `SIGINT` is Ctrl-C. `SIGSTOP`/`SIGCONT` pause and resume.
- Signal masks: a process can block signals temporarily. Blocked signals stay pending.

### Memory

- Every process sees virtual memory. The kernel maps pages to physical RAM on demand.
- **Page cache:** the kernel keeps file data in otherwise unused RAM. "free" memory being low is usually fine; look at `available` in `free -m`.
- **Swap** moves cold pages to disk. Heavy swapping (`si`/`so` in `vmstat`) kills latency.
- **OOM killer:** when the kernel can't reclaim memory it picks a process to kill (check `dmesg` for "Out of memory: Killed process"). In containers, hitting the cgroup memory limit gets you OOM-killed with exit code 137 (128 + 9).
- RSS vs VSZ: resident set (what's actually in RAM) vs virtual size (everything mapped, including things never touched).

### Filesystems

- An **inode** stores metadata: owner, permissions, size, timestamps, pointers to data blocks. It does not store the filename.
- A **directory** maps names to inode numbers.
- **Hard link:** another name for the same inode. Same filesystem only. The data goes away when the link count hits zero and no process has it open.
- **Soft (symbolic) link:** a small file containing a path. Can cross filesystems. Breaks if the target moves.
- You can run out of inodes with free space left (`df -i`). Lots of tiny files do it.
- **Deleted but open:** if a process has a file open and you `rm` it, the space isn't freed until the process closes it. `df` shows the space used; `du` can't see the file. Find it with `lsof +L1` or `ls -l /proc/*/fd | grep deleted`.

### File descriptors

- Every open file, socket and pipe is an fd. 0/1/2 are stdin/stdout/stderr.
- Per-process limit: `ulimit -n`, `/proc/<pid>/limits`. "Too many open files" means you hit it.
- `ls -l /proc/<pid>/fd` shows what a process has open.

### /proc and /sys

- `/proc/<pid>/` has a process's status, command line, environment, limits, fds, memory maps.
- `/proc/loadavg`, `/proc/meminfo`, `/proc/pressure/*` (PSI) give system-wide numbers.

### systemd

- Units describe services, timers, mounts. `systemctl status`, `journalctl -u <unit>`, `systemctl cat <unit>`.
- Know `Restart=`, `ExecStart=`, dependencies (`After=`, `Requires=`), and how to read why a unit failed.

### Load average

Load average is the number of tasks running or waiting to run, **plus tasks in uninterruptible sleep**, averaged over 1, 5 and 15 minutes. On Linux, high load with idle CPU usually means tasks stuck in `D` state on I/O. Compare load against the number of CPUs (`nproc`).

### Boot, briefly

Firmware → bootloader → kernel → initramfs → PID 1 (systemd) → units. You don't need to memorise it, but you should know where to look when a box doesn't come back after a reboot (console, `journalctl -b -1`).

## Performance method

Don't memorise commands; learn a method. Brendan Gregg's [USE method](https://www.brendangregg.com/USEmethod/use-linux.html) says: for every resource (CPU, memory, disk, network), check **U**tilisation, **S**aturation and **E**rrors. His [60-second checklist](https://netflixtechblog.com/linux-performance-analysis-in-60-000-milliseconds-accc10403c55) gives you the first ten commands. My version is in the [cheat sheet](../../interview/cheatsheets/linux-60-seconds.md).

Tools to be fluent with: `top`/`htop`, `vmstat`, `mpstat`, `pidstat`, `iostat`, `free`, `sar`, `ss`, `lsof`, `strace`, `dmesg`, `journalctl`, `df`, `du`, `perf` (basics).

## Labs

1. Start a process, find its PID, look at everything in `/proc/<pid>/`. Send it SIGTERM with a handler that prints something; then SIGKILL and notice the handler doesn't run.
2. Make a zombie: a small Python script that forks and never calls `wait()`. Find it in `ps`. Kill the parent and watch it disappear.
3. Fill a filesystem with `fallocate`. Then make a small loopback filesystem and fill its inodes with `touch` in a loop.
4. Open a large file with `tail -f`, delete it, compare `df` and `du`. Find it with `lsof +L1`. Free the space without killing the process (truncate via `/proc/<pid>/fd/<n>`).
5. Run a memory hog inside a cgroup with a limit (e.g. `systemd-run --scope -p MemoryMax=100M`). Find the OOM kill in `dmesg`.
6. Use `strace -p` on a hanging process and work out what syscall it's stuck in.
7. Write a systemd unit for your app with `Restart=on-failure`. Break the binary path and read the failure in `journalctl`.

## Self-check questions

1. What does load average measure on Linux, and why can it be high with idle CPU?
2. Soft link vs hard link. What happens to each when you delete the original?
3. What's in an inode? What isn't?
4. SIGTERM vs SIGKILL. Why might SIGKILL not work on a process?
5. What is a zombie process and how do you get rid of one?
6. Disk is 100% full but `du` adds up to 60%. What are the likely causes?
7. Why does a job started over SSH die when the connection drops, and why doesn't it under tmux?
8. What does exit code 137 mean?
9. How would you find which process is doing the most disk I/O?
10. What does `free` mean by "available" and why is low "free" memory usually fine?

## Links

- [Linux Journey](https://linuxjourney.com/): free, beginner-friendly.
- [OverTheWire Bandit](https://overthewire.org/wargames/bandit/): shell practice as a game.
- [School of SRE: Linux basics](https://linkedin.github.io/school-of-sre/): LinkedIn's own onboarding course. Level 101 and 102 both have Linux modules.
- [biriukov.dev: what an SRE should know about the Linux shell](https://biriukov.dev/docs/fd-pipe-session-terminal/0-sre-should-know-about-gnu-linux-shell-related-internals-file-descriptors-pipes-terminals-user-sessions-process-groups-and-daemons): file descriptors, pipes, sessions, process groups. Very good on the tmux/SSH question.
- [Brendan Gregg: Linux performance](https://www.brendangregg.com/linuxperf.html) and the [USE method for Linux](https://www.brendangregg.com/USEmethod/use-linux.html).
- man pages worth reading once: [signal(7)](https://man7.org/linux/man-pages/man7/signal.7.html), [proc(5)](https://man7.org/linux/man-pages/man5/proc.5.html).
