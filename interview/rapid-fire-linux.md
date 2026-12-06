# Rapid-fire Linux questions

106 short questions with short answers, for revision and warm-ups. They're the kind of thing interviewers ask in the first ten minutes of a Linux round, or fire off between bigger questions, and the kind of fact that repo-style question banks like [chassing's](https://github.com/chassing/linux-sysadmin-interview-questions) and [trimstray's](https://github.com/trimstray/test-your-sysadmin-skills) collect. The answers were written for this guide and checked against man pages and the pages linked below; they're deliberately brief. For the reasoning behind them, follow the [Linux track](../tracks/linux.md).

Each question has a difficulty tag:

- `easy`: tier 1, you should answer instantly.
- `medium`: tier 2, expected for any SRE role.
- `hard`: senior and staff, or a common follow-up that separates candidates.

Prefer flashcards? Every question here and in the tier pages is in the [Anki export](flashcards/README.md).

How to use it: cover the answer, say yours out loud, then check. Mark the ones you missed and come back to them in two days.

## Basics and the filesystem

1. `easy` What's the difference between the kernel and the shell?

   <details>
   <summary>Answer</summary>

   The kernel manages hardware, memory and processes. The shell is an ordinary program that reads commands and asks the kernel to run them.

   </details>

2. `easy` What does `/etc` hold, and what does `/var` hold?

   <details>
   <summary>Answer</summary>

   `/etc` holds configuration files. `/var` holds data that changes while the system runs: logs, caches, spools, databases.

   </details>

3. `easy` Absolute vs relative path?

   <details>
   <summary>Answer</summary>

   An absolute path starts at `/` and means the same thing everywhere. A relative path starts from the current directory.

   </details>

4. `easy` How do you show hidden files?

   <details>
   <summary>Answer</summary>

   `ls -a`. Hidden files are simply names that start with a dot.

   </details>

5. `easy` What do `>`, `>>` and `2>&1` do?

   <details>
   <summary>Answer</summary>

   `>` sends stdout to a file, replacing it; `>>` appends; `2>&1` sends stderr to wherever stdout currently goes.

   </details>

6. `easy` What's `/dev/null`?

   <details>
   <summary>Answer</summary>

   A device that discards everything written to it and returns end-of-file when read.

   </details>

7. `easy` How do you find which manual section a command or file is in?

   <details>
   <summary>Answer</summary>

   `man -k word` or `apropos word`. Section 1 is user commands, 5 file formats, 8 admin commands.

   </details>

8. `medium` Hard link vs symbolic link?

   <details>
   <summary>Answer</summary>

   A hard link is another directory entry for the same inode; it only works within one filesystem and the data stays until every link is gone. A symlink is a small file holding a path; it can cross filesystems and breaks if the target moves.

   </details>

9. `medium` What's stored in an inode, and what isn't?

   <details>
   <summary>Answer</summary>

   Type, permissions, owner, group, size, timestamps, link count and pointers to the data blocks. Not the file name; names live in directories.

   </details>

10. `medium` `df` says the disk is full but `du` adds up to much less. Why?

    <details>
    <summary>Answer</summary>

    Usually a deleted file that a process still has open: the space isn't freed until it's closed. Find it with `lsof +L1`. Other causes: files hidden under a mount point, or reserved blocks.

    </details>

11. `medium` You have free space but can't create files. Why?

    <details>
    <summary>Answer</summary>

    You've run out of inodes, usually from millions of tiny files. Check with `df -i`.

    </details>

12. `easy` What does `$PATH` do?

    <details>
    <summary>Answer</summary>

    It's the list of directories the shell searches, in order, for a command you type without a path.

    </details>

13. `medium` Single vs double quotes in Bash?

    <details>
    <summary>Answer</summary>

    Double quotes expand variables and command substitutions; single quotes keep everything literal.

    </details>

14. `easy` What does `Ctrl-Z` do, and how do you resume?

    <details>
    <summary>Answer</summary>

    It stops (pauses) the foreground job. `bg` resumes it in the background, `fg` in the foreground.

    </details>

## Users, permissions and sudo

1. `easy` What's UID 0?

   <details>
   <summary>Answer</summary>

   root, the superuser. The kernel skips most permission checks for it.

   </details>

2. `easy` What does `chmod 640 file` give?

   <details>
   <summary>Answer</summary>

   Owner read and write, group read, others nothing (rw-r-----).

   </details>

3. `easy` What does `x` mean on a directory?

   <details>
   <summary>Answer</summary>

   Permission to enter it and reach the files inside it by name.

   </details>

4. `medium` Which permission do you need to delete a file?

   <details>
   <summary>Answer</summary>

   Write (and execute) on the directory that contains it, not on the file itself, unless the directory has the sticky bit.

   </details>

5. `medium` What's the sticky bit and where is it used?

   <details>
   <summary>Answer</summary>

   On a directory, it stops users deleting or renaming files they don't own. `/tmp` is mode 1777 for this reason.

   </details>

6. `medium` What does setuid do on an executable?

   <details>
   <summary>Answer</summary>

   The program runs with the file owner's privileges instead of the caller's. `passwd` uses it to update `/etc/shadow`.

   </details>

7. `medium` What does setgid do on a directory?

   <details>
   <summary>Answer</summary>

   New files created in it inherit the directory's group, which makes shared team directories work.

   </details>

8. `easy` With umask 022, what permissions do new files and directories get?

   <details>
   <summary>Answer</summary>

   Files 644, directories 755.

   </details>

9. `medium` Why is the password hash in `/etc/shadow` and not `/etc/passwd`?

   <details>
   <summary>Answer</summary>

   `/etc/passwd` must be readable by everyone; `/etc/shadow` is readable only by root, so users can't copy the hashes to crack them offline.

   </details>

10. `medium` Why does `usermod -G docker bob` lock bob out of sudo?

    <details>
    <summary>Answer</summary>

    Without `-a`, `-G` replaces all supplementary groups, removing him from `sudo`/`wheel`. Use `usermod -aG`.

    </details>

11. `easy` How should you edit sudoers?

    <details>
    <summary>Answer</summary>

    With `visudo` (or `visudo -f /etc/sudoers.d/file`), which locks the file and checks the syntax before saving.

    </details>

12. `medium` Why does `sudo echo x > /root/file` fail?

    <details>
    <summary>Answer</summary>

    Your unprivileged shell performs the redirect before sudo runs. Use `echo x | sudo tee /root/file`.

    </details>

13. `hard` Why is membership of the `docker` group equivalent to root?

    <details>
    <summary>Answer</summary>

    Members can ask the Docker daemon, which runs as root, to start a privileged container with the host filesystem mounted.

    </details>

14. `medium` How do you find all setuid-root binaries?

    <details>
    <summary>Answer</summary>

    `find / -perm -4000 -user root -type f 2>/dev/null`.

    </details>

## Processes and signals

1. `easy` What's the difference between SIGTERM and SIGKILL?

   <details>
   <summary>Answer</summary>

   SIGTERM (15) asks a process to exit and can be caught for cleanup. SIGKILL (9) can't be caught or ignored; the kernel ends the process.

   </details>

2. `easy` What's a zombie process?

   <details>
   <summary>Answer</summary>

   A process that has exited but whose parent hasn't collected its exit status with `wait()`. It holds only a process table entry.

   </details>

3. `medium` How do you get rid of a zombie?

   <details>
   <summary>Answer</summary>

   You can't kill it. Make the parent reap it (fix it, or send it SIGCHLD), or kill the parent so PID 1 adopts and reaps the zombie.

   </details>

4. `medium` What does `D` state mean in `ps`?

   <details>
   <summary>Answer</summary>

   Uninterruptible sleep, usually waiting on I/O. Such a process ignores most signals until the I/O completes.

   </details>

5. `medium` Why can load average be high while the CPU is idle?

   <details>
   <summary>Answer</summary>

   On Linux, load counts runnable tasks plus tasks in uninterruptible sleep, so processes stuck on slow disk or NFS raise it without using CPU.

   </details>

6. `easy` What's PID 1 on a modern distribution?

   <details>
   <summary>Answer</summary>

   systemd, which starts and supervises everything else and adopts orphans.

   </details>

7. `medium` How do fork and exec work together?

   <details>
   <summary>Answer</summary>

   `fork()` creates a copy of the calling process; the child then calls `exec()` to replace itself with a new program. That's how a shell runs a command.

   </details>

8. `medium` Why does a job started over SSH die when the connection drops?

   <details>
   <summary>Answer</summary>

   The terminal hangs up and the shell sends SIGHUP to its jobs. Use `tmux`/`screen`, `nohup`, or a systemd unit.

   </details>

9. `easy` How do you see what files a process has open?

   <details>
   <summary>Answer</summary>

   `lsof -p PID` or `ls -l /proc/PID/fd`.

   </details>

10. `hard` A process ignores SIGTERM. What can you learn before using SIGKILL?

    <details>
    <summary>Answer</summary>

    Check its state (`D` means it's stuck in the kernel), what it's doing (`strace -p`, `/proc/PID/stack`, `cat /proc/PID/status` for signal masks), and whether it handles SIGTERM slowly on purpose (draining). SIGKILL skips any cleanup.

    </details>

11. `medium` What's exit code 137?

    <details>
    <summary>Answer</summary>

    128 + 9: the process was killed by SIGKILL, very often by the OOM killer.

    </details>

12. `medium` What does `nice` change?

    <details>
    <summary>Answer</summary>

    The scheduling weight of a process: higher niceness means a smaller share of CPU when there's contention. It doesn't cap CPU use when the CPU is idle.

    </details>

## Memory

1. `easy` In `free -m`, which column tells you how much memory is really available?

   <details>
   <summary>Answer</summary>

   `available`: an estimate of memory that can be given to new work without swapping, including reclaimable page cache.

   </details>

2. `medium` RSS vs VSZ?

   <details>
   <summary>Answer</summary>

   RSS is memory actually resident in RAM; VSZ is everything mapped into the address space, much of which may never be touched.

   </details>

3. `medium` What is the page cache?

   <details>
   <summary>Answer</summary>

   File data the kernel keeps in otherwise unused RAM to speed up reads and buffer writes. It's given back when programs need memory.

   </details>

4. `medium` How do you tell if a machine is swapping heavily?

   <details>
   <summary>Answer</summary>

   `vmstat 1` and look at `si`/`so` (swap in/out per second); sustained non-zero values mean memory pressure.

   </details>

5. `medium` How do you find out the OOM killer ran?

   <details>
   <summary>Answer</summary>

   `dmesg` or `journalctl -k` shows "Out of memory: Killed process ..."; in containers the exit code is 137 and Kubernetes reports OOMKilled.

   </details>

6. `hard` What's the difference between `memory.high` and `memory.max` in cgroups v2?

   <details>
   <summary>Answer</summary>

   `memory.high` throttles and forces reclaim when exceeded; `memory.max` is the hard limit, beyond which the OOM killer runs inside the cgroup.

   </details>

7. `hard` What's PSI?

   <details>
   <summary>Answer</summary>

   Pressure stall information: `/proc/pressure/{cpu,memory,io}` report the share of time tasks were stalled waiting for that resource.

   </details>

## Filesystems, disks and boot

1. `easy` How do you list disks, partitions and their mount points?

   <details>
   <summary>Answer</summary>

   `lsblk` (add `-f` for filesystems and UUIDs).

   </details>

2. `medium` Why mount by UUID in `/etc/fstab`?

   <details>
   <summary>Answer</summary>

   Device names like `/dev/sdb` can change between boots; UUIDs identify the filesystem itself.

   </details>

3. `medium` What does `nofail` do in fstab?

   <details>
   <summary>Answer</summary>

   The boot continues if that device is missing, instead of dropping to emergency mode.

   </details>

4. `medium` How do you test fstab changes before rebooting?

   <details>
   <summary>Answer</summary>

   `sudo findmnt --verify` and `sudo mount -a`.

   </details>

5. `medium` Name LVM's three layers.

   <details>
   <summary>Answer</summary>

   Physical volumes (disks), volume groups (pools of PVs) and logical volumes (resizable slices you format and mount).

   </details>

6. `medium` You ran `lvextend` but `df` shows the old size. Why?

   <details>
   <summary>Answer</summary>

   The filesystem wasn't grown. Use `lvextend -r`, or run `resize2fs` (ext4) or `xfs_growfs` (XFS).

   </details>

7. `easy` Can XFS be shrunk?

   <details>
   <summary>Answer</summary>

   No, only grown. ext4 can be shrunk (offline) and grown.

   </details>

8. `medium` RAID 1 vs RAID 5 vs RAID 10?

   <details>
   <summary>Answer</summary>

   RAID 1 mirrors; RAID 5 stripes with one parity disk and survives one failure; RAID 10 stripes across mirrored pairs and survives one failure per pair.

   </details>

9. `easy` Is RAID a backup?

   <details>
   <summary>Answer</summary>

   No. It copies mistakes and corruption as faithfully as good data.

   </details>

10. `easy` Where do you see software RAID status?

    <details>
    <summary>Answer</summary>

    `cat /proc/mdstat` or `mdadm --detail /dev/md0`.

    </details>

11. `medium` List the boot stages from power-on to login.

    <details>
    <summary>Answer</summary>

    Firmware (UEFI/BIOS), boot loader (GRUB), kernel, initramfs, PID 1 (systemd), then units up to the default target.

    </details>

12. `medium` What's the initramfs for?

    <details>
    <summary>Answer</summary>

    A temporary root filesystem with the drivers and tools needed to find and mount the real root (storage drivers, LVM, RAID, encryption).

    </details>

13. `medium` How do you see what slowed down boot?

    <details>
    <summary>Answer</summary>

    `systemd-analyze blame` and `systemd-analyze critical-chain`.

    </details>

14. `medium` Where's the running kernel's command line?

    <details>
    <summary>Answer</summary>

    `/proc/cmdline`.

    </details>

15. `hard` After a kernel update the machine panics at boot with "unable to mount root fs". What's likely and how do you recover?

    <details>
    <summary>Answer</summary>

    The new kernel or its initramfs lacks the storage driver. Boot the previous kernel from the GRUB menu, then rebuild the initramfs (`update-initramfs -u -k VERSION` or `dracut -f`).

    </details>

## systemd, logs and scheduling

1. `easy` How do you start a service now and at every boot?

   <details>
   <summary>Answer</summary>

   `systemctl enable --now NAME`.

   </details>

2. `easy` How do you see a service's logs?

   <details>
   <summary>Answer</summary>

   `journalctl -u NAME` (add `-f` to follow, `--since "1 hour ago"` to limit).

   </details>

3. `medium` Why does `journalctl -b -1` say there's no previous boot?

   <details>
   <summary>Answer</summary>

   The journal isn't persistent: with the default `Storage=auto`, journald only keeps logs on disk if `/var/log/journal` exists.

   </details>

4. `medium` What happens if a service crashes repeatedly?

   <details>
   <summary>Answer</summary>

   With `Restart=` set, systemd restarts it until it hits the start limit (by default 5 starts in 10 seconds), then marks it failed.

   </details>

5. `medium` How do you change a packaged unit's settings safely?

   <details>
   <summary>Answer</summary>

   `systemctl edit NAME`, which creates a drop-in override in `/etc/systemd/system/NAME.service.d/`.

   </details>

6. `medium` `Wants=` vs `After=`?

   <details>
   <summary>Answer</summary>

   `Wants=` pulls another unit in; `After=` only orders them. You usually need both.

   </details>

7. `easy` Read this cron line: `*/10 * * * *`

   <details>
   <summary>Answer</summary>

   Every 10 minutes.

   </details>

8. `medium` Why does a script work in your shell but fail in cron?

   <details>
   <summary>Answer</summary>

   cron's environment is minimal: short `PATH`, no profile, `sh` instead of bash, a different working directory. Use absolute paths and log the output.

   </details>

9. `medium` What does `Persistent=true` do on a systemd timer?

   <details>
   <summary>Answer</summary>

   Runs the job at boot if a scheduled run was missed while the machine was off.

   </details>

10. `medium` How do you stop a cron job from overlapping with itself?

    <details>
    <summary>Answer</summary>

    Wrap it with `flock -n /run/lock/job.lock CMD`, or use a systemd timer (systemd won't start a service that's already running).

    </details>

11. `medium` What's `copytruncate` in logrotate, and its downside?

    <details>
    <summary>Answer</summary>

    It copies the log and truncates the original for apps that can't reopen their log; lines written between the copy and truncate are lost.

    </details>

## Networking from the host

1. `easy` How do you see IP addresses and routes?

   <details>
   <summary>Answer</summary>

   `ip addr` and `ip route`.

   </details>

2. `easy` How do you see which processes are listening on which ports?

   <details>
   <summary>Answer</summary>

   `ss -tulpn`.

   </details>

3. `easy` Where does the system get its DNS resolvers?

   <details>
   <summary>Answer</summary>

   `/etc/resolv.conf` (often managed by systemd-resolved or NetworkManager); `/etc/nsswitch.conf` decides whether `/etc/hosts` is checked first.

   </details>

4. `medium` `dig` works but the application can't resolve the name. Why might that be?

   <details>
   <summary>Answer</summary>

   `dig` queries DNS directly and ignores `/etc/hosts` and nsswitch; the app uses the system resolver (glibc), which may use a different order, search domains, or a cache.

   </details>

5. `medium` What does a lot of `CLOSE_WAIT` mean?

   <details>
   <summary>Answer</summary>

   The remote side closed the connection but the local application hasn't called `close()`: usually a bug or a leak in the app.

   </details>

6. `medium` What does a lot of `TIME_WAIT` mean?

   <details>
   <summary>Answer</summary>

   The local side closed many short-lived connections; they wait a fixed time before the port is reused. Usually harmless unless you run out of ports.

   </details>

7. `medium` How do you capture traffic to port 443 on eth0?

   <details>
   <summary>Answer</summary>

   `sudo tcpdump -i eth0 -nn port 443` (add `-w file.pcap` to save it for Wireshark).

   </details>

8. `easy` How do you test if a TCP port is open on a remote host?

   <details>
   <summary>Answer</summary>

   `nc -vz host port`, or `curl -v telnet://host:port`.

   </details>

9. `hard` What's the conntrack table, and what happens when it fills?

   <details>
   <summary>Answer</summary>

   The kernel's table of tracked connections for NAT and stateful firewalling; when full, new connections are dropped and `dmesg` shows "nf_conntrack: table full, dropping packet".

   </details>

## SSH

1. `easy` How do you create an SSH key and install it on a server?

   <details>
   <summary>Answer</summary>

   `ssh-keygen -t ed25519`, then `ssh-copy-id user@server`.

   </details>

2. `medium` SSH refuses your key on one server. What's the first file permission to check?

   <details>
   <summary>Answer</summary>

   `~/.ssh` should be 700 and `authorized_keys` 600, and the home directory not writable by others; sshd's StrictModes rejects keys otherwise.

   </details>

3. `easy` What's the default for `PermitRootLogin`?

   <details>
   <summary>Answer</summary>

   `prohibit-password`: root may log in with keys but not passwords.

   </details>

4. `medium` What does `ssh -L 8080:internal:80 bastion` do?

   <details>
   <summary>Answer</summary>

   Listens on local port 8080 and forwards connections through the bastion to `internal:80`.

   </details>

5. `medium` What does `ssh -J bastion target` do?

   <details>
   <summary>Answer</summary>

   Connects to `target` by jumping through `bastion` (ProxyJump).

   </details>

6. `medium` How do you check sshd config before restarting it?

   <details>
   <summary>Answer</summary>

   `sudo sshd -t` for syntax, `sudo sshd -T` to print the effective configuration. Keep your current session open while testing.

   </details>

7. `hard` Why do large fleets move from SSH keys to SSH certificates?

   <details>
   <summary>Answer</summary>

   Certificates signed by a central CA can be short-lived and carry principals, so there are no long-lived keys to distribute, rotate and revoke on every host.

   </details>

## Text processing

1. `easy` How do you print lines that don't match a pattern?

   <details>
   <summary>Answer</summary>

   `grep -v pattern`.

   </details>

2. `easy` How do you count lines containing "error", any case?

   <details>
   <summary>Answer</summary>

   `grep -ci error file`.

   </details>

3. `easy` How do you print the third column of a space-separated file?

   <details>
   <summary>Answer</summary>

   `awk '{print $3}' file`.

   </details>

4. `medium` Top 10 most frequent values of column 1?

   <details>
   <summary>Answer</summary>

   `awk '{print $1}' file | sort | uniq -c | sort -rn | head`.

   </details>

5. `easy` Replace every `foo` with `bar` in a file in place, keeping a backup?

   <details>
   <summary>Answer</summary>

   `sed -i.bak 's/foo/bar/g' file`.

   </details>

6. `medium` Basic vs extended regex?

   <details>
   <summary>Answer</summary>

   In basic regex, `+ ? { } ( ) |` are literal unless escaped; in extended regex (`grep -E`, `sed -E`, awk) they're operators.

   </details>

7. `medium` Print lines 10 to 20 of a file?

   <details>
   <summary>Answer</summary>

   `sed -n '10,20p' file` (or `awk 'NR>=10 && NR<=20'`).

   </details>

8. `medium` Sum the fifth column?

   <details>
   <summary>Answer</summary>

   `awk '{s += $5} END {print s}' file`.

   </details>

9. `medium` Why use `find ... -print0 | xargs -0`?

   <details>
   <summary>Answer</summary>

   NUL separators handle file names with spaces and newlines, which break plain `xargs`.

   </details>

10. `medium` How do you get every pod name from `kubectl get pods -o json`?

    <details>
    <summary>Answer</summary>

    `jq -r '.items[].metadata.name'`.

    </details>

## Troubleshooting reflexes

1. `medium` First commands on a slow Linux box?

   <details>
   <summary>Answer</summary>

   `uptime`, `dmesg -T | tail`, `vmstat 1`, `mpstat -P ALL 1`, `pidstat 1`, `iostat -xz 1`, `free -m`, `sar -n DEV 1`, `sar -n TCP,ETCP 1`, `top` (the 60-second checklist).

   </details>

2. `medium` How do you see what a hung process is doing?

   <details>
   <summary>Answer</summary>

   `strace -p PID` for system calls, `cat /proc/PID/stack` (as root) for the kernel stack, `cat /proc/PID/wchan`.

   </details>

3. `medium` "Too many open files": where do you look?

   <details>
   <summary>Answer</summary>

   `ulimit -n` and `/proc/PID/limits` for the limit, `ls /proc/PID/fd | wc -l` for usage, and `LimitNOFILE=` in the systemd unit for services.

   </details>

4. `medium` How do you find the biggest directories on a full filesystem without crossing into other mounts?

   <details>
   <summary>Answer</summary>

   `du -xh --max-depth=1 / | sort -h | tail`.

   </details>

5. `hard` `iostat` shows one disk with high `await` and `%util` near 100 while others are idle. What next?

   <details>
   <summary>Answer</summary>

   Find who's writing (`iotop`, `pidstat -d 1`), check for errors on that disk (`dmesg`, `smartctl -a`), and check whether it's a single hot volume (a log or database on one disk) or a failing device.

   </details>

6. `hard` What does sustained `st` (steal) in `top` tell you on a VM?

   <details>
   <summary>Answer</summary>

   The hypervisor isn't giving the vCPU time it wants: a noisy neighbour or an exhausted burstable-instance CPU credit balance. Fix it with the instance type, not in the guest.

   </details>

7. `medium` How do you see the previous boot's errors?

   <details>
   <summary>Answer</summary>

   `journalctl -b -1 -p err` (needs a persistent journal).

   </details>

## Where to go deeper

- [The shell and the filesystem](../path/1-beginner/linux-command-line.md), [users, permissions and packages](../path/1-beginner/linux-users-permissions-packages.md), [text processing](../path/1-beginner/text-processing.md), [shell scripting](../path/1-beginner/shell.md)
- [Linux fundamentals](../path/1-beginner/linux.md) and [Linux administration](../path/2-intermediate/linux-admin.md)
- [Linux internals](../path/4-staff/linux-internals.md) for the staff-level versions of these questions
- [Troubleshooting scenarios](troubleshooting-scenarios.md) to practise putting the answers together
