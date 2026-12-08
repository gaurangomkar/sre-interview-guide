# Linux and networking deep dives: "explain what happens when..."

Google's SRE loop has a round on Linux and systems internals, and candidates describe it as going "very deep across the stack" ([toptechtransition, Dec 2025](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)). The 2015 article on SRE hiring lists UNIX internals and networks as interview topics, and says each interviewer tries to find "the limits of the candidate's knowledge in their topic" ([;login: June 2015](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers)). So the round keeps going down a layer until you run out. This page gives you more layers.

Topics reported for Google include what happens when you type a URL, parent and child processes and system calls, interrupts, signal masks, process states, hard and soft links, inodes, load average, zombies, traceroute, and what happens to tmux when SSH drops ([Prepfully](https://prepfully.com/interview-guides/google-site-reliability-engineer); more on the [Google company page](../../companies/google.md)).

Each deep dive has:

- **Two-minute answer:** what to say first, at the level of a good L4 answer.
- **Layers:** the follow-ups an interviewer uses to go deeper, each with a folded answer. Try each one out loud first.
- **Prove it:** commands to run on your own Linux machine so you've seen it, not just read it.

Reference pages: [Linux internals (staff tier)](../../path/4-staff/linux-internals.md), [networking internals](../../path/4-staff/networking-internals.md) and the [rapid-fire questions](../rapid-fire-linux.md).

## Contents

1. [Power on to login prompt](#1-power-on-to-login-prompt)
2. [You type ls -l and press Enter](#2-you-type-ls--l-and-press-enter)
3. [What a system call actually is](#3-what-a-system-call-actually-is)
4. [malloc 1 GB, then touch it](#4-malloc-1-gb-then-touch-it)
5. [read() the same file twice; write() and crash](#5-read-the-same-file-twice-write-and-crash)
6. [A packet arrives at the NIC](#6-a-packet-arrives-at-the-nic)
7. [TCP edge cases](#7-tcp-edge-cases)
8. [DNS, end to end, and where it breaks](#8-dns-end-to-end-and-where-it-breaks)
9. [Signals, sessions, and tmux when SSH drops](#9-signals-sessions-and-tmux-when-ssh-drops)

---

## 1. Power on to login prompt

### Two-minute answer

Firmware (UEFI on most current servers, BIOS on older ones) runs its self-test, finds a boot device and loads a bootloader, usually GRUB 2. GRUB reads its config, loads the kernel image and an initramfs into memory, and jumps to the kernel with a command line. The kernel sets up memory management, starts the other CPUs, initialises built-in drivers, and unpacks the initramfs as a temporary root filesystem. It runs `/init` from the initramfs as PID 1. That small userspace loads the drivers needed to find the real root (storage, RAID, LVM, encryption), mounts it, and switches root to it. Then the real init, systemd on most distributions, runs as PID 1. systemd starts units in dependency order until it reaches the default target, which includes `getty` on the console and `sshd`. Then you can log in.

```mermaid
flowchart LR
    FW["Firmware<br>UEFI/BIOS, POST"] --> BL["Bootloader<br>GRUB 2"]
    BL --> K["Kernel<br>+ initramfs in RAM"]
    K --> IR["initramfs /init<br>find and mount root"]
    IR --> SR["switch_root"]
    SR --> SD["systemd (PID 1)<br>units and targets"]
    SD --> L["getty, sshd:<br>login"]
```

### Layers

<details>
<summary>Why does the initramfs exist? Couldn't the kernel just mount root?</summary>

It can, if the driver for the root device is built into the kernel and finding root needs no logic. Distributions build most drivers as modules and support root on LVM, software RAID, LUKS encryption, iSCSI or NFS. Assembling those needs userspace tools (`lvm`, `mdadm`, `cryptsetup`), and those tools live on the filesystem you're trying to mount. The initramfs is a small archive with just enough to get there. It's built per kernel (`dracut` or `update-initramfs`), which is why a kernel update that fails to rebuild it can leave a machine that won't boot.

</details>

<details>
<summary>The machine stops at "Give root password for maintenance" or drops to a dracut shell. What happened and what do you do?</summary>

A dracut or initramfs shell means the initramfs couldn't find or mount the root filesystem: wrong `root=` on the kernel command line, a missing driver in the initramfs, a changed disk UUID, or a filesystem that needs `fsck`. Check `blkid` against `root=` in `/proc/cmdline`, and look at `/run/initramfs/rdsosreport.txt` if dracut wrote one.

A systemd emergency or maintenance prompt means the real root mounted, but something systemd treats as required failed, very often a line in `/etc/fstab` for a disk that's gone. `journalctl -xb` shows which unit failed. The fix is usually adding `nofail` to that fstab line, or removing it.

To get in when you can't boot normally: edit the kernel line in GRUB and add `systemd.unit=rescue.target` (single-user), `systemd.unit=emergency.target` (even less), or `rd.break` (stop inside the initramfs before switch_root).

</details>

<details>
<summary>Boot takes 3 minutes instead of 20 seconds. How do you find out why?</summary>

`systemd-analyze` gives the total split into firmware, loader, kernel and userspace. `systemd-analyze blame` lists units by how long they took, and `systemd-analyze critical-chain` shows the chain of units that actually held up the default target, which is more useful: a slow unit nothing waits for doesn't matter. Classic causes: waiting for a network that never comes up (`systemd-networkd-wait-online` or `NetworkManager-wait-online`), a device in fstab that doesn't exist (systemd waits 90 seconds by default), and a filesystem check.

</details>

<details>
<summary>What's PID 1's special job, and what happens if it dies?</summary>

PID 1 adopts orphaned processes and reaps them when they exit, so they don't stay zombies. It also gets special treatment for signals: the kernel doesn't deliver signals to PID 1 for which it hasn't installed a handler, so `kill -9 1` does nothing. If PID 1 exits, the kernel panics ("Attempted to kill init!"). Inside a container, your app is often PID 1, which is why apps that don't reap children leave zombies and why `tini` or `--init` exist.

</details>

<details>
<summary>What's the difference between UEFI and BIOS boot, in one minute?</summary>

BIOS reads the first sector of a disk (the MBR), which holds a tiny first-stage loader that loads the rest. UEFI understands partitions and FAT filesystems: it reads boot entries from NVRAM and loads an EFI executable (GRUB's `grubx64.efi`, or `shimx64.efi` first for Secure Boot) from the EFI System Partition. With Secure Boot, each stage checks the signature of the next, so an unsigned kernel or module won't load.

</details>

### Prove it

```bash
cat /proc/cmdline                 # what the bootloader passed to the kernel
systemd-analyze                   # time in firmware, loader, kernel, userspace
systemd-analyze critical-chain    # what held up the default target
journalctl -b -1 -p err           # errors from the previous boot
lsinitramfs /boot/initrd.img-$(uname -r) | head   # Debian/Ubuntu; lsinitrd on RHEL
```

---

## 2. You type ls -l and press Enter

### Two-minute answer

The terminal sends the characters to the shell through a pseudo-terminal; the kernel's line discipline handles echo and line editing settings. Bash reads the line, splits it into words, expands aliases, variables and globs, and looks up `ls`: it isn't a builtin or a function, so bash searches `$PATH` (and caches the result in its hash table). Bash calls `fork()`, which on Linux is the `clone` system call. The child is a copy of the shell that shares memory pages copy-on-write. The child calls `execve("/usr/bin/ls", ...)`, which replaces its memory with the new program. The kernel reads the ELF header, maps the program, and starts the dynamic linker (`ld-linux`), which maps `libc` and other libraries. `ls` then opens the directory, reads entries with `getdents64`, calls `statx` on each one for size, mode and times, looks up user and group names (through `/etc/nsswitch.conf`, usually `/etc/passwd` and `/etc/group`), formats the output and writes it to file descriptor 1, the terminal. It exits. The kernel sends `SIGCHLD` to bash, which collects the exit status with `wait4` and prints the next prompt.

### Layers

<details>
<summary>Why fork and then exec? Why not one call that starts a program?</summary>

Because the gap between them is useful: the child can set things up before it becomes the new program. That's how redirections and pipes work: for `ls > out.txt`, the child opens `out.txt` and `dup2`s it onto fd 1, then execs `ls`, which just writes to fd 1 without knowing. Same for changing directory, environment, limits or user. `posix_spawn` and `vfork` exist for when copying is too expensive. Copy-on-write makes fork cheap anyway: only the page tables are copied, and pages are copied only when one side writes.

</details>

<details>
<summary>What does the child inherit across exec, and what doesn't survive?</summary>

Survive: PID, parent, open file descriptors (unless they have the close-on-exec flag, `O_CLOEXEC`), current directory, environment if passed, resource limits, user and group IDs (unless the file is setuid), the signal mask, and ignored signals. Don't survive: the memory (code, heap, stack, mappings), signal handlers (they reset to default, because the handler code is gone), and threads other than the calling one.

</details>

<details>
<summary>What if the file ls is trying to list is on a hung NFS mount?</summary>

`statx` on that entry blocks inside the kernel waiting for the server, and the process goes into `D` state (uninterruptible sleep). It doesn't respond to Ctrl-C or even `kill -9` until the call returns (unless the mount uses options that allow interruption). It also counts towards the load average, which is why a hung NFS server can show load 80 on an idle machine. `cat /proc/<pid>/stack` (as root) shows where in the kernel it's stuck.

</details>

<details>
<summary>What's a zombie, and how do you get rid of one?</summary>

A process that has exited but whose parent hasn't called `wait` yet. It holds no memory, only its process table entry and exit status. You can't kill it; it's already dead. You make the parent reap it (fix the parent, or send it `SIGCHLD`), or kill the parent, so the zombie is reparented to PID 1 (or the nearest subreaper), which reaps it. A few zombies are harmless. Thousands mean a buggy parent, and they use up PIDs.

</details>

<details>
<summary>ls -l on a directory with 2 million files hangs for minutes. Why, and what's faster?</summary>

`ls` reads every entry, then sorts them (it has to have them all before it can print), then calls `statx` on each for `-l`, 2 million system calls and possibly 2 million inode reads from disk. `ls -f` skips sorting. `find dir -maxdepth 1 | wc -l` doesn't stat. To delete them: `find dir -type f -delete`, which works in one pass without building a huge argument list (`rm *` fails with "Argument list too long" because the glob is expanded into the arguments for `execve`, which has a size limit).

</details>

### Prove it

```bash
strace -f -e trace=clone,clone3,execve,wait4 bash -c 'ls >/dev/null; true'
strace -e trace=openat,getdents64,statx,newfstatat,write ls -l /tmp >/dev/null
strace -c ls -l /usr/bin >/dev/null   # count of each system call
```

On a current Debian system the first command shows bash calling `clone`, the child calling `execve("/usr/bin/ls", ...)`, and bash's `wait4` returning after a `SIGCHLD`. The second shows `getdents64` and one `statx` per file, and `ls` reading `/etc/passwd` and `/etc/group` to print names. You may also see `ls` try to connect to `/var/run/nscd/socket` and fail: that's the name-service cache daemon, which most machines don't run.

---

## 3. What a system call actually is

### Two-minute answer

A system call is how a program asks the kernel to do something it can't do itself: open a file, send a packet, start a process. The program (usually through a libc wrapper) puts the call number and arguments in registers and runs a special instruction (`syscall` on x86-64). The CPU switches to kernel mode and jumps to the kernel's entry point, which saves the user registers, looks up the handler in the system-call table, and runs it with the kernel's privileges. When it's done, the return value goes in a register and the CPU switches back to user mode. On failure the kernel returns a negative error number; the libc wrapper turns that into `-1` and sets `errno`.

### Layers

<details>
<summary>How expensive is a system call?</summary>

The mode switch itself is on the order of a hundred nanoseconds on modern hardware, more with some of the mitigations for CPU side-channel bugs, which flush or switch state on each entry. The work inside matters more: a `read` from the page cache is microseconds; one that has to go to disk can be milliseconds. Programs that make millions of tiny calls (reading a byte at a time) waste most of their time crossing the boundary, which is why buffered I/O exists.

</details>

<details>
<summary>Some calls, like getting the time, don't seem to enter the kernel at all. Why?</summary>

The vDSO. The kernel maps a small shared library into every process with code and data for a few read-only calls such as `clock_gettime` and `gettimeofday`. libc calls it like a normal function, and it reads the time from memory the kernel keeps updated, with no mode switch. That's why `strace` doesn't show them.

</details>

<details>
<summary>Why is strace slow, and what would you use on a busy production server instead?</summary>

`strace` uses `ptrace`: the kernel stops the traced process on every system call entry and exit and switches to `strace`, which reads the registers and lets it continue. That's several context switches per call; it can slow a busy process down many times over. On production use `perf trace` or eBPF tools (`bpftrace`, the bcc tools such as `opensnoop` and `execsnoop`), which run small programs inside the kernel and aggregate there, with far less overhead.

</details>

<details>
<summary>What's the difference between an interrupt, an exception and a system call?</summary>

All three switch the CPU into the kernel. An **interrupt** comes from hardware (a NIC, a timer, a disk) and is asynchronous: it can arrive at any time, regardless of what the CPU is running. An **exception** is caused by the instruction the CPU just ran: a page fault, a divide by zero, an invalid instruction. A **system call** is a deliberate request from the program. Interrupt handlers do the minimum and defer the rest to softirqs or kernel threads, so the CPU isn't stuck with interrupts disabled.

</details>

### Prove it

```bash
strace -c -f curl -s https://example.com >/dev/null    # which calls, how many, how long
perf trace -s -p <pid>                                  # same idea, lower overhead (needs perf)
grep vdso /proc/self/maps                               # the vDSO mapping
```

---

## 4. malloc 1 GB, then touch it

### Two-minute answer

`malloc(1 GB)` in glibc doesn't take memory from the heap; anything above a threshold (128 KB by default, adjusted at run time) gets its own `mmap` of anonymous memory. The kernel only reserves virtual address space and returns. No physical memory is used yet, and `free` and the process's RSS don't change. When the program writes to each page for the first time, the CPU finds no mapping and raises a page fault. The kernel allocates a physical page, zeroes it, maps it in the page table and returns. That's a minor fault: no disk involved. RSS grows a page at a time as the program touches the memory. If the process is in a cgroup with `memory.max`, the kernel tries to reclaim memory in that cgroup when it reaches the limit, and if it can't, the OOM killer kills a process in the cgroup.

### Layers

<details>
<summary>The machine has 16 GB. A process mallocs 64 GB and gets a valid pointer. How?</summary>

Overcommit. With the default `vm.overcommit_memory=0`, the kernel refuses only allocations that are obviously impossible and otherwise lets virtual allocations exceed RAM plus swap, betting most won't be fully used. With `1` it always says yes; with `2` it enforces a strict limit (`CommitLimit` in `/proc/meminfo`). The cost of overcommit is that failure comes later, as an OOM kill at the moment of touching, rather than as `malloc` returning NULL.

</details>

<details>
<summary>Minor fault, major fault: what's the difference, and which is a problem?</summary>

A minor fault is satisfied from memory: a new zero page, a page already in the page cache, a copy-on-write copy. Microseconds. A major fault needs I/O: reading a page from a file or from swap. Milliseconds on disk. A steady rate of major faults on a latency-sensitive process means it's paging: its working set doesn't fit. `ps -o min_flt,maj_flt -p <pid>` and `sar -B` show them.

</details>

<details>
<summary>How does the OOM killer choose?</summary>

It scores each candidate process by how much memory it uses (RSS, swap and page tables) as a fraction of what's available, adjusted by `oom_score_adj` (-1000 to 1000; -1000 means never). It kills the highest score. Inside a cgroup that hit `memory.max`, only processes in that cgroup are candidates. The kernel log line ("Out of memory: Killed process 1234 (java)", or "Memory cgroup out of memory" for a cgroup) shows who and why. In Kubernetes that's the `OOMKilled` reason and exit code 137 (128 + 9, SIGKILL).

</details>

<details>
<summary>free shows 200 MB free on a 64 GB machine. Is it running out of memory?</summary>

Probably not. Linux uses spare memory for the page cache, so "free" is always low on a busy machine. Look at `available` (`MemAvailable` in `/proc/meminfo`), which estimates how much could be given to programs without swapping, counting cache that can be dropped. Real pressure shows up as reclaim and stalls: PSI (`/proc/pressure/memory`), `kswapd` CPU, major faults, swap-in.

</details>

<details>
<summary>What's a huge page and when do they help?</summary>

Normal pages are 4 KB on x86-64; huge pages are 2 MB (or 1 GB). The CPU's TLB caches virtual-to-physical translations, and it has a limited number of entries; with huge pages, each entry covers 512 times more memory, so large-memory programs get fewer TLB misses. Transparent huge pages do this automatically, but compacting memory to make huge pages can cause latency spikes, which is why some databases recommend turning THP off or setting it to `madvise`.

</details>

### Prove it

```bash
python3 - <<'PY'
import mmap, os, resource
def rss(): return int(open('/proc/self/status').read().split('VmRSS:')[1].split()[0]) // 1024
m = mmap.mmap(-1, 1 << 30)                 # 1 GB of anonymous memory, untouched
print("after mmap  RSS MB:", rss())
for i in range(0, 1 << 30, 4096):          # touch one byte per 4 KB page
    m[i] = 1
print("after touch RSS MB:", rss(), " minor faults:", resource.getrusage(resource.RUSAGE_SELF).ru_minflt)
PY
```

RSS goes from a few MB to about 1,030 MB after the loop, with a bit over 262,000 minor faults (1 GB ÷ 4 KB = 262,144, plus Python's own). On a test machine with Python 3.13 and THP set to `madvise` it printed 8 MB, then 1,032 MB and 263,024 faults. With THP set to `always` you'll see far fewer faults, because each one maps 2 MB.

---

## 5. read() the same file twice; write() and crash

### Two-minute answer

The first `read()` goes through the VFS to the filesystem, which works out which blocks hold the data. They aren't in memory, so the kernel allocates pages in the page cache, sends a read to the block layer, and the device driver programs the disk to DMA the data into those pages. The process sleeps until the I/O completes, then the kernel copies the data from the page cache into the program's buffer. The kernel also reads ahead, guessing you'll want the next part of the file. The second `read()` finds the pages already in the page cache and only copies them: microseconds instead of milliseconds.

`write()` normally just copies into the page cache and marks the pages dirty, then returns. Background writeback flushes dirty pages later. If the machine loses power before that, the data is gone, even though `write()` returned success. `fsync()` is the call that waits until the data is on stable storage.

### Layers

<details>
<summary>When does the kernel write dirty pages back?</summary>

When they've been dirty for longer than `vm.dirty_expire_centisecs` (3000, that's 30 seconds, by default; the flusher wakes every `dirty_writeback_centisecs`, 5 seconds), when dirty memory exceeds `vm.dirty_background_ratio` (10% of available memory by default, background flushing starts), and when it exceeds `vm.dirty_ratio` (20%), at which point processes that write are made to wait. That last threshold is how a big file copy can make unrelated writes on the same machine stall.

</details>

<details>
<summary>A database says "fsync took 30 seconds". What could cause that?</summary>

`fsync` has to wait for all dirty data for that file (and on some filesystems, more: ext4 in `data=ordered` mode can have to flush other data in the same journal transaction). A big backlog of dirty pages, a slow or failing disk (check `iostat -x` for `await` and `%util`, and `dmesg` for errors), a full write cache on a RAID controller, or a noisy neighbour on shared storage. Also: if `fsync` ever returns an error, the data may be lost; retrying `fsync` and getting success doesn't mean it was written, a lesson PostgreSQL learned publicly in 2018 (the "fsyncgate" discussion).

</details>

<details>
<summary>What's O_DIRECT and who uses it?</summary>

It bypasses the page cache: data goes between the program's buffer and the device directly (with alignment rules). Databases that manage their own cache use it so data isn't cached twice and so they control when writes happen. It isn't the same as durable: you still need `fsync` (or `O_DSYNC`) to make sure the device has written it.

</details>

<details>
<summary>What's an inode, and what's the difference between a hard and a soft link?</summary>

An inode holds a file's metadata (owner, mode, size, timestamps, where the data blocks are) but not its name. Names live in directories, which map names to inode numbers. A **hard link** is another directory entry pointing at the same inode; the file is removed only when the link count reaches zero and nobody has it open. Hard links can't cross filesystems or (normally) point at directories. A **soft link** is a small file containing a path; it can point anywhere, including at nothing (a dangling link). Deleting the target breaks a soft link but not a hard one.

</details>

<details>
<summary>df says the disk is full, du says it's half empty. Why?</summary>

Usually a deleted file that a process still has open: the directory entry is gone, so `du` doesn't see it, but the inode and blocks stay allocated until the last file descriptor closes. `lsof +L1` lists open files with a link count of zero. Restart or signal the process, or truncate the file through `/proc/<pid>/fd/<n>`. Other causes: files hidden under a mount point, and reserved blocks (`tune2fs -l`). The [disk-full lab](../../labs/02-disk-full-inodes/) has you do this.

</details>

### Prove it

```bash
dd if=/dev/urandom of=/tmp/big bs=1M count=512 status=none
sync; echo 1 | sudo tee /proc/sys/vm/drop_caches >/dev/null   # empty the page cache (test machines only)
time cat /tmp/big >/dev/null     # first read: from disk
time cat /tmp/big >/dev/null     # second read: from the page cache
grep -E '^(Dirty|Writeback):' /proc/meminfo
```

---

## 6. A packet arrives at the NIC

### Two-minute answer

The NIC checks the frame and copies it by DMA into a ring buffer in memory that the driver set up in advance. It raises an interrupt. The driver's interrupt handler does almost nothing: it schedules NAPI polling and returns. In a softirq, the driver polls the ring and pulls in a batch of packets, wraps each in an `sk_buff`, and passes them up (merging related TCP segments with GRO). The IP layer checks the header, runs netfilter hooks (where iptables or nftables rules and conntrack live), and makes a routing decision: deliver locally or forward. For local TCP, the kernel finds the socket by the 4-tuple, checks sequence numbers, queues the data on the socket's receive queue, and sends or schedules an ACK. If a process is blocked in `recv()` or `epoll_wait()` on that socket, it's woken, and `recv()` copies the data into the program's buffer.

```mermaid
flowchart TD
    NIC["NIC: DMA into RX ring"] --> IRQ["Hard IRQ: schedule NAPI"]
    IRQ --> SIRQ["softirq: poll ring, GRO, sk_buff"]
    SIRQ --> IP["IP: netfilter PREROUTING,<br>conntrack, routing"]
    IP --> TCP["TCP: socket lookup,<br>receive queue, ACK"]
    TCP --> APP["Wake reader:<br>recv() copies to user"]
```

### Layers

<details>
<summary>Where can a packet be dropped on the way, and how would you see each?</summary>

| Where | Why | Where to look |
|---|---|---|
| NIC ring | ring full, CPU didn't poll fast enough | `ethtool -S eth0` (`rx_missed_errors`, `rx_no_buffer`, names vary by driver); `ip -s link` |
| softirq backlog | per-CPU backlog full | `/proc/net/softnet_stat`: second column is drops, third is "time squeeze" (ran out of budget) |
| netfilter | a rule drops it, or the conntrack table is full | `iptables -L -v -n` counters, `nft list ruleset`, `dmesg` for "nf_conntrack: table full" |
| routing | no route, or reverse-path filtering | `ip route get <addr>`, `rp_filter` sysctls, `nstat` |
| TCP listen | SYN queue or accept queue full | `nstat -az TcpExtListenOverflows TcpExtListenDrops`, `ss -lnt` (Recv-Q vs Send-Q) |
| socket buffer | app not reading fast enough | `ss -tm` (`rb` memory), `nstat` `TcpExtTCPRcvQDrop`; UDP: `RcvbufErrors` in `/proc/net/snmp` |

</details>

<details>
<summary>One CPU is at 100% in softirq and the others are idle. Why?</summary>

All of the NIC's interrupts and polling land on one CPU: a single receive queue, or several queues whose interrupts are all pinned to one core. Fixes: use more hardware queues and spread them (RSS, checked with `ethtool -l` and `/proc/interrupts`), set IRQ affinity or run `irqbalance`, or enable RPS to spread the protocol work in software. `mpstat -P ALL 1` shows the `%soft` column per CPU.

</details>

<details>
<summary>What's the accept queue, and what happens when it's full?</summary>

When a connection completes its handshake, it waits in the listening socket's accept queue until the application calls `accept()`. Its size is the `backlog` passed to `listen()`, capped by `net.core.somaxconn` (4096 by default since Linux 5.4). If the application is too slow to accept and the queue is full, the kernel drops the final ACK of new handshakes (by default), and clients retransmit. `ss -lnt` shows the current queue length as `Recv-Q` and the limit as `Send-Q` for listening sockets.

</details>

<details>
<summary>traceroute: how does it work, and why do some hops show * * *?</summary>

It sends probes with TTL 1, 2, 3 and so on. Each router that decrements the TTL to zero drops the packet and sends back an ICMP "time exceeded", which reveals its address. Classic Unix `traceroute` uses UDP to high ports; the destination answers with ICMP "port unreachable", which marks the end. `* * *` means no reply within the timeout: the router rate-limits or doesn't send ICMP, or a firewall drops it. That doesn't mean the path is broken if later hops answer. `mtr` combines traceroute and ping to show loss per hop; loss at one hop that doesn't continue to later hops is just that router deprioritising ICMP.

</details>

### Prove it

```bash
awk '{print "cpu" NR-1, "dropped=0x" $2, "squeezed=0x" $3}' /proc/net/softnet_stat   # values are hex
ss -lnt                                 # Recv-Q / Send-Q for listeners
nstat -az | grep -Ei 'listen|retrans|rcvq'
grep -E 'CPU|eth|ens' /proc/interrupts | head
```

---

## 7. TCP edge cases

Interviewers like the corners. Each answer here is what Linux does.

<details>
<summary>You connect() to a port nobody's listening on. What happens?</summary>

If the host is up and nothing filters the port, the kernel replies to the SYN with a RST, and `connect()` fails at once with `ECONNREFUSED`. If a firewall silently drops the SYN, there's no reply: the client retransmits the SYN (by default `tcp_syn_retries` is 6: after 1, 2, 4, 8, 16 and 32 seconds), and `connect()` fails with `ETIMEDOUT` after about 127 seconds. A firewall that rejects with an ICMP "port unreachable" or a RST makes it fail fast. So "refused" means you reached the machine; "timed out" means you didn't, or something dropped it.

</details>

<details>
<summary>The server process crashes. What does the client see?</summary>

If only the process died, the kernel closes its sockets: it sends a FIN for each connection (or a RST if there was unread data, see below). The client's next `read()` returns 0 (end of file). If the whole machine died or lost the network, nothing is sent. A client that's waiting to read sees nothing until a timeout: TCP keepalive (off by default, and the first probe only after 2 hours with `tcp_keepalive_time` 7200) or an application timeout. A client that writes keeps retransmitting until `tcp_retries2` (15 by default, about 15 minutes) gives up. That's why every network call needs an application-level timeout.

</details>

<details>
<summary>When does close() send a RST instead of a FIN?</summary>

When there's still unread data in the socket's receive buffer: Linux sends a RST to tell the peer the data was thrown away. Also with `SO_LINGER` set to on with a zero timeout, which aborts the connection. A RST skips `TIME_WAIT`, which is why people misuse linger-zero to "fix" TIME_WAIT, at the cost of possibly losing data in flight.

</details>

<details>
<summary>What happens if you write to a connection the peer has already reset?</summary>

The first `write()` may succeed (the data goes into the send buffer), the peer replies with a RST, and the next `write()` fails with `EPIPE` and raises `SIGPIPE`, which kills the process by default. Servers ignore `SIGPIPE` (or use `MSG_NOSIGNAL`) and handle `EPIPE` as an error. If the RST arrives while you're reading, `read()` fails with `ECONNRESET`.

</details>

<details>
<summary>What's a half-close?</summary>

`shutdown(fd, SHUT_WR)` sends a FIN: "I've finished sending". The other direction stays open, and you can keep reading the reply. It's how a client can say "that's the whole request" without closing the connection; the server reads until EOF, then writes its answer. The side that sent the FIN is in `FIN_WAIT_2` until the peer closes too.

</details>

<details>
<summary>Which side ends up in TIME_WAIT, and for how long? And CLOSE_WAIT?</summary>

The side that closes first (sends the first FIN) goes through `TIME_WAIT`, for 60 seconds on Linux (fixed in the kernel source, not a sysctl). It stops old duplicate segments being taken as part of a new connection on the same four-tuple. Lots of TIME_WAIT on a client making many short connections can run out of ephemeral ports. `CLOSE_WAIT` is on the side that received a FIN and hasn't called `close()` yet. Lots of it means the application isn't closing sockets: a bug, usually a missing close on an error path. If both close at the same moment, both send FINs, both go through `CLOSING` and both end in TIME_WAIT.

</details>

<details>
<summary>Small requests on a connection take an extra 40 ms. Why?</summary>

Nagle's algorithm plus delayed ACK. Nagle holds back a small write while earlier sent data is unacknowledged. The receiver delays its ACK (Linux's minimum delayed-ACK time is 40 ms) hoping to piggyback it on a reply. If the sender writes a request in two small pieces (header, then body), the second piece waits for an ACK that's waiting for more data: about 40 ms lost per request. Fix: write the request in one go, or set `TCP_NODELAY` (most RPC libraries do).

</details>

<details>
<summary>What's a SYN flood and how does Linux survive it?</summary>

An attacker sends lots of SYNs and never completes the handshake, filling the SYN queue so real clients can't connect. With `tcp_syncookies` on (the default), when the queue is full the kernel stops storing state: it encodes the connection details in the sequence number of the SYN-ACK, and rebuilds them from the client's ACK. Real clients get through; some TCP options are lost for those connections. The kernel logs "Possible SYN flooding on port N. Sending cookies."

</details>

### Prove it

```bash
python3 -c 'import socket; s=socket.socket(); s.connect(("127.0.0.1", 1))'   # ECONNREFUSED at once
ss -tan state time-wait | wc -l
ss -tan state close-wait
sudo tcpdump -i lo -nn 'tcp port 8080 and (tcp[tcpflags] & (tcp-fin|tcp-rst) != 0)'
```

---

## 8. DNS, end to end, and where it breaks

### Two-minute answer

A program calls `getaddrinfo("api.example.com")`. glibc reads `/etc/nsswitch.conf` to decide the order: usually `/etc/hosts` first, then DNS. For DNS it reads `/etc/resolv.conf` for nameservers, search domains and options, and sends a query (UDP, port 53) to the first nameserver: A and AAAA, often in parallel. That nameserver is a recursive resolver (or a local cache such as `systemd-resolved` that forwards to one). If the answer isn't cached, the recursive resolver asks a root server, which refers it to the `.com` servers, which refer it to `example.com`'s authoritative servers, which give the answer with a TTL. Each step is cached for its TTL. The resolver returns the answer; `getaddrinfo` returns addresses, and the program connects.

### Layers

<details>
<summary>The first nameserver in resolv.conf is down. What do users see?</summary>

Every lookup waits for the timeout before trying the next one. glibc's default is `timeout:5` and `attempts:2`, so lookups can take 5 seconds or more each, and an application that does several lookups per request gets very slow without anything "failing". `options timeout:1 rotate` reduces it. The real fix is healthy resolvers, or a local caching resolver on each host.

</details>

<details>
<summary>What do ndots and search domains do, and how do they hurt in Kubernetes?</summary>

If a name has fewer dots than `ndots`, the resolver tries it with each search domain appended before trying it as-is. Kubernetes pods get `ndots:5` and several search domains, so `api.example.com` (two dots) is first tried as `api.example.com.<namespace>.svc.cluster.local` and so on: several failed queries, times two for A and AAAA, before the real one. Fixes: a trailing dot (`api.example.com.`), a lower `ndots` in the pod's `dnsConfig`, NodeLocal DNSCache. More in [networking internals](../../path/4-staff/networking-internals.md).

</details>

<details>
<summary>You changed a DNS record with a 300-second TTL an hour ago. Some clients still use the old address. Why?</summary>

Something isn't honouring the TTL. Old Java versions cached lookups forever when a security manager was installed, and the JVM's own cache is still set by `networkaddress.cache.ttl`. Some applications resolve once at startup and never again (connection pools that keep connections to the old address count too). Some resolvers clamp TTLs to a minimum. And the old TTL matters, not the new one: if the record had a 1-day TTL before you changed it, caches can hold it for a day. Lower the TTL a day ahead of a planned change.

</details>

<details>
<summary>What's negative caching?</summary>

"This name doesn't exist" (NXDOMAIN) is cached too, for a time taken from the zone's SOA record (the smaller of the SOA's TTL and its minimum field). So if a client looks up a name before you create it, it may keep getting NXDOMAIN for that long after you do.

</details>

<details>
<summary>When does DNS use TCP?</summary>

When a response doesn't fit in UDP: the server sets the truncated (TC) flag and the client retries over TCP. With EDNS(0), UDP responses can be bigger than the original 512 bytes; the DNS Flag Day 2020 recommendation is about 1,232 bytes, to avoid IP fragmentation. Also zone transfers. Firewalls that only allow UDP 53 break large responses (DNSSEC, many records) in ways that look random.

</details>

<details>
<summary>Lookups from containers sometimes take exactly 5 seconds. Why?</summary>

A known Linux conntrack race: glibc sends the A and AAAA queries in parallel from the same socket, and when both packets go through conntrack and DNAT at the same moment (as with a Kubernetes Service IP for the DNS server), one can be dropped. The client waits the 5-second timeout and retries. Workarounds: `options single-request-reopen` or `single-request` in resolv.conf, a node-local DNS cache, or TCP for DNS. The Kubernetes issue tracking it is [kubernetes#56903](https://github.com/kubernetes/kubernetes/issues/56903).

</details>

### Prove it

```bash
getent ahosts example.com          # what applications get (nsswitch + resolver)
dig +trace example.com             # walk from the root yourself
dig example.com | grep -E 'IN|Query time'   # run twice: the second answer is cached, TTL lower
dig nonexistent-name-xyz.example.com | grep -A1 AUTHORITY   # the SOA used for negative caching
cat /etc/resolv.conf
```

---

## 9. Signals, sessions, and tmux when SSH drops

### Two-minute answer

When the SSH connection drops, the server-side `sshd` process notices and closes the pseudo-terminal it created. The kernel sends `SIGHUP` to the session leader that owns that terminal, your login shell. Bash, on `SIGHUP`, sends `SIGHUP` to its jobs and exits, and processes that don't handle it die (the default action for `SIGHUP` is to terminate). tmux survives because its server isn't attached to that terminal: when you first run `tmux`, it starts a server process that daemonises into its own session with no controlling terminal, and the shells inside tmux use pseudo-terminals the tmux server owns. Only the tmux client, attached to your SSH terminal, dies. Reattach with `tmux attach`.

### Layers

<details>
<summary>What's the difference between SIGTERM, SIGKILL and SIGSTOP?</summary>

`SIGTERM` (15, the default for `kill`) asks a process to exit; it can catch it, clean up, or ignore it. `SIGKILL` (9) and `SIGSTOP` can't be caught, blocked or ignored. The kernel acts on them directly. Even `SIGKILL` takes effect only when the process next returns towards user space, which is why a process in `D` state ignores it until its I/O completes. Shutdown sequences send `SIGTERM`, wait a grace period, then `SIGKILL` (Kubernetes' default grace period is 30 seconds).

</details>

<details>
<summary>What's a signal mask, and why would a program block signals?</summary>

Each thread has a mask of blocked signals. A blocked signal isn't lost; it stays pending until it's unblocked. Programs block signals around critical sections so a handler doesn't run in the middle of updating a data structure, and multi-threaded programs often block signals in all threads but one, which waits for them with `sigwait` or `signalfd`. `grep Sig /proc/<pid>/status` shows the pending, blocked, ignored and caught sets as hex bitmasks.

</details>

<details>
<summary>nohup, disown, setsid: what does each do?</summary>

`nohup cmd` starts the command with `SIGHUP` ignored and its output sent to `nohup.out` if it was a terminal. `disown` (a bash builtin) removes a job from the shell's job table so bash won't send it `SIGHUP` when bash exits. `setsid cmd` runs it in a new session with no controlling terminal, so there's no terminal hangup to receive at all. That's what daemons, and tmux's server, do.

</details>

<details>
<summary>What are the process states in ps, and what does each mean?</summary>

`R` running or runnable (on a CPU or waiting for one). `S` interruptible sleep (waiting for something, and a signal will wake it). `D` uninterruptible sleep (usually waiting for I/O; signals wait until it's done). `T` stopped (by `SIGSTOP` or a debugger). `Z` zombie (exited, not yet reaped). `I` idle kernel thread. The load average on Linux counts `R` and `D` tasks, which is why it includes I/O waits and isn't a pure CPU measure.

</details>

### Prove it

```bash
sleep 1000 &  grep -E 'Sig(Blk|Ign|Cgt)' /proc/$!/status; kill %1
ps -o pid,ppid,sid,tty,stat,comm -t "$(tty | sed 's|/dev/||')"   # your session
tmux new -d -s t 'sleep 1000'; ps -o pid,ppid,sid,tty,comm -C tmux,sleep      # tmux server has no tty
tmux kill-session -t t
```

---

## Quiz

Ten questions across the page. Answer each out loud in under a minute before you open it.

<details>
<summary>1. What runs as PID 1 before the real root filesystem is mounted?</summary>

`/init` from the initramfs. It finds and mounts the real root, then `switch_root` hands PID 1 over to the real init (systemd).

</details>

<details>
<summary>2. Why can't you rm * in a directory with a million files?</summary>

The shell expands the glob into a million arguments for `execve`, which exceeds the kernel's limit on argument size ("Argument list too long"). Use `find dir -type f -delete`.

</details>

<details>
<summary>3. Why doesn't strace show clock_gettime calls?</summary>

They usually go through the vDSO, which runs in user space and reads kernel-maintained time data without a system call.

</details>

<details>
<summary>4. A process mallocs 10 GB but its RSS is 50 MB. Is something wrong?</summary>

No. Memory is only allocated physically when it's touched. RSS counts touched, resident pages.

</details>

<details>
<summary>5. write() returned success, then the power went out. Is the data safe?</summary>

Not unless the program called `fsync()` (or used `O_SYNC`/`O_DSYNC`) and it returned success. `write()` only puts the data in the page cache.

</details>

<details>
<summary>6. ss -lnt shows Recv-Q 129 and Send-Q 128 on a listener. What does it mean?</summary>

The accept queue is full: 129 completed connections are waiting for the application to `accept()` them, against a limit of 128. The application is too slow to accept, or the backlog is too small. New handshakes are being dropped.

</details>

<details>
<summary>7. connect() fails after about two minutes with ETIMEDOUT. What does that tell you?</summary>

The SYNs got no reply at all: the host is down or unreachable, or a firewall drops them silently. A RST or ICMP rejection would have failed immediately.

</details>

<details>
<summary>8. Which side of a TCP connection ends up with sockets in CLOSE_WAIT, and what usually causes lots of them?</summary>

The side that received a FIN and hasn't called `close()` yet. Lots of them means the application isn't closing sockets, usually on an error path.

</details>

<details>
<summary>9. Every DNS lookup takes just over 5 seconds, then works. First guess?</summary>

The first nameserver in `/etc/resolv.conf` isn't answering, so each lookup waits for the 5-second timeout before trying the next one. In containers, also the conntrack race on parallel A/AAAA queries.

</details>

<details>
<summary>10. Why does a process stuck on a hung NFS server ignore kill -9?</summary>

It's in uninterruptible sleep (`D`) inside a system call. Signals, even `SIGKILL`, are acted on when it returns from the call, which won't happen until the I/O completes or times out.

</details>

## Sources

- [Hiring Site Reliability Engineers, ;login: June 2015](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers)
- [toptechtransition: Google SRE interview, Dec 2025](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)
- [Prepfully: Google SRE interview guide](https://prepfully.com/interview-guides/google-site-reliability-engineer)
- Kernel documentation: [boot parameters](https://docs.kernel.org/admin-guide/kernel-parameters.html), [ip-sysctl](https://docs.kernel.org/networking/ip-sysctl.html), [vm sysctls](https://docs.kernel.org/admin-guide/sysctl/vm.html), [scaling the networking stack](https://docs.kernel.org/networking/scaling.html)
- Man pages: [fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html), [execve(2)](https://man7.org/linux/man-pages/man2/execve.2.html), [vdso(7)](https://man7.org/linux/man-pages/man7/vdso.7.html), [signal(7)](https://man7.org/linux/man-pages/man7/signal.7.html), [tcp(7)](https://man7.org/linux/man-pages/man7/tcp.7.html), [resolv.conf(5)](https://man7.org/linux/man-pages/man5/resolv.conf.5.html), [proc(5)](https://man7.org/linux/man-pages/man5/proc.5.html)
- [systemd bootup(7)](https://www.freedesktop.org/software/systemd/man/latest/bootup.html), [dracut.cmdline(7)](https://man7.org/linux/man-pages/man7/dracut.cmdline.7.html)
- [DNS Flag Day 2020](https://www.dnsflagday.net/2020/)
- [kubernetes/kubernetes#56903: DNS intermittent delays of 5s](https://github.com/kubernetes/kubernetes/issues/56903)
