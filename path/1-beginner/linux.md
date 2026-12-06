# Linux

The Linux round is where SRE interviews differ most from SWE interviews. Google's SRE-SE track, Meta's Production Engineer loop, Apple and LinkedIn all have rounds that go deep here (see [companies/](../../companies/README.md)). You need to understand what the kernel is doing, not just which command to type.

> **Where this fits:** step 5 of the [Linux track](../../tracks/linux.md). If terms like pipes, permissions or `ps` are new, start with [the shell and the filesystem](linux-command-line.md). Next comes [Linux administration](../2-intermediate/linux-admin.md).
>
> **Staff depth:** for what happens underneath and staff-level interview questions, see [Linux internals](../4-staff/linux-internals.md).

## What to understand

### Processes

- A process is a running program with its own address space, file descriptors and credentials. Threads share the address space.
- New processes are made with `fork()` (copy the parent) then usually `exec()` (replace the program). That's how your shell runs every command.
- **Zombie:** the child exited but the parent hasn't called `wait()`. It holds a PID and an entry in the process table, nothing else. You can't kill a zombie; you fix or kill the parent.
- **Orphan:** the parent died first. It gets re-parented to PID 1 (or a subreaper), which reaps it.
- **Process states** in `ps`/`top`: `R` running/runnable, `S` interruptible sleep, `D` uninterruptible sleep (usually waiting on I/O, often NFS or a dying disk), `Z` zombie, `T` stopped.
- A process stuck in `D` ignores signals, including SIGKILL, until the I/O returns. That's a common interview question. One nuance worth knowing: since Linux 2.6.25 many waits (NFS among them) use `TASK_KILLABLE`, which shows as `D` but does wake up for a fatal signal like SIGKILL ([LWN](https://lwn.net/Articles/288056/)). So `kill -9` sometimes works on a `D` process and sometimes doesn't, depending on where in the kernel it's stuck.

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

1. What does load average measure on Linux, and why can it be high with idle CPU? `easy`

   <details>
   <summary>Answer</summary>

   The average number of tasks that are runnable or in uninterruptible sleep (D state), over 1, 5 and 15 minutes. Linux counts D state, which is usually tasks waiting on disk or NFS I/O, so load can be high while the CPUs are idle. Compare load to the number of cores, then look at `vmstat` (the `b` column and `wa`) and `ps -eo state,pid,cmd | grep '^D'`. Brendan Gregg's [Linux load averages](https://www.brendangregg.com/blog/2017-08-08/linux-load-averages.html) explains the history.

   </details>

2. Soft link vs hard link. What happens to each when you delete the original? `easy`

   <details>
   <summary>Answer</summary>

   A hard link is another directory entry for the same inode. Delete the original name and the data stays, because the inode still has a link. A symlink is a separate file whose content is a path. Delete the target and the symlink dangles. Hard links can't cross filesystems or (normally) point at directories; symlinks can do both.

   </details>

3. What's in an inode? What isn't? `easy`

   <details>
   <summary>Answer</summary>

   Metadata: type and permissions, owner and group, size, timestamps (atime, mtime, ctime), link count, and pointers to the data blocks (or extents). Not the file name; names live in directory entries that map name to inode number. That's why renaming a file within a filesystem is cheap, and why an open file survives deletion.

   </details>

4. SIGTERM vs SIGKILL. Why might SIGKILL not work on a process? `easy`

   <details>
   <summary>Answer</summary>

   SIGTERM (15) asks the process to exit and can be caught, so it can clean up. SIGKILL (9) can't be caught or ignored; the kernel removes the process. SIGKILL seems not to work when the process is in uninterruptible sleep (D state, stuck in the kernel waiting on I/O such as a dead disk or a hung NFS server) or is already a zombie. Waits marked `TASK_KILLABLE`, which many NFS paths use, do give way to SIGKILL; plain `TASK_UNINTERRUPTIBLE` waits don't. The kill is delivered when the syscall returns, which may be never. Also, PID 1 in a container ignores signals it has no handler for, though SIGKILL from the parent namespace still works.

   </details>

5. What is a zombie process and how do you get rid of one? `easy`

   <details>
   <summary>Answer</summary>

   A process that has exited but whose parent hasn't called `wait()` to collect its exit status. It uses no memory or CPU, just a PID table entry. You can't kill it, because it's already dead. Fix the parent: signal it to reap (`SIGCHLD`), or kill or restart the parent so init adopts and reaps the zombie. Thousands of zombies point to a buggy parent and can exhaust PIDs.

   </details>

6. Disk is 100% full but `du` adds up to 60%. What are the likely causes? `easy`

   <details>
   <summary>Answer</summary>

   Most likely a deleted file that's still open (common after log rotation): find it with `lsof +L1`, then restart the process or truncate it through `/proc/<pid>/fd/N`. Other causes: files hidden under a mount point (data written to `/data` before a volume was mounted over it), reserved blocks for root on ext4 (about 5% by default), or `du` not crossing into another filesystem. See [lab 02](../../labs/02-disk-full-inodes/).

   </details>

7. Why does a job started over SSH die when the connection drops, and why doesn't it under tmux? `easy`

   <details>
   <summary>Answer</summary>

   When the SSH session closes, the terminal hangs up and the shell sends SIGHUP to its jobs, whose default action is to exit. tmux (or screen) runs a server process that owns the terminal for your shell; detaching or losing SSH only disconnects your client from it, so nothing gets SIGHUP. `nohup` or `setsid` are lighter alternatives, and for anything that matters, a systemd unit.

   </details>

8. What does exit code 137 mean? `easy`

   <details>
   <summary>Answer</summary>

   128 + 9: the process was killed by SIGKILL. In containers that's usually the OOM killer (Kubernetes shows `Reason: OOMKilled`), or the kubelet killing it after the grace period ran out. Check `dmesg` or the pod's Last State to tell which. Exit 143 is 128 + 15, a normal SIGTERM exit.

   </details>

9. How would you find which process is doing the most disk I/O? `easy`

   <details>
   <summary>Answer</summary>

   `iotop` (needs root) shows per-process read and write rates. `pidstat -d 1` does the same with sysstat. `iostat -xz 1` tells you which device is busy and whether it's saturated (`%util`, `await`), but not which process. For history, `atop` or `sar` if they were already recording.

   </details>

10. What does `free` mean by "available" and why is low "free" memory usually fine? `easy`

    <details>
    <summary>Answer</summary>

    "Available" estimates how much memory could be given to new work without swapping: free memory plus page cache and reclaimable slab that the kernel can drop. Linux uses spare RAM for cache on purpose, so "free" is usually small on a healthy box. Worry when "available" is low, or when you see swapping (`si`/`so` in `vmstat`) or OOM kills.

    </details>

## Links

- [Linux Journey](https://linuxjourney.com/): free, beginner-friendly.
- [OverTheWire Bandit](https://overthewire.org/wargames/bandit/): shell practice as a game.
- [School of SRE: Linux basics](https://linkedin.github.io/school-of-sre/): LinkedIn's own onboarding course. Level 101 and 102 both have Linux modules.
- [biriukov.dev: what an SRE should know about the Linux shell](https://biriukov.dev/docs/fd-pipe-session-terminal/0-sre-should-know-about-gnu-linux-shell-related-internals-file-descriptors-pipes-terminals-user-sessions-process-groups-and-daemons): file descriptors, pipes, sessions, process groups. Very good on the tmux/SSH question.
- [Brendan Gregg: Linux performance](https://www.brendangregg.com/linuxperf.html) and the [USE method for Linux](https://www.brendangregg.com/USEmethod/use-linux.html).
- man pages worth reading once: [signal(7)](https://man7.org/linux/man-pages/man7/signal.7.html), [proc(5)](https://man7.org/linux/man-pages/man5/proc.5.html).
