# Linux internals for staff SREs

The [beginner Linux page](../1-beginner/linux.md) teaches you to find your way around a broken host. This page is about why the host behaves the way it does: how the kernel schedules, limits, caches and kills, and how to prove what's happening with tracing instead of guessing. At staff level, interviewers stop asking "what does `top` show" and start asking "why is p99 latency up when CPU is at 40%?"

Examples assume a kernel from the last few years (5.15 or later) with cgroup v2, which is what current distributions and Kubernetes nodes run.

## How it works underneath

### Process lifecycle

- A new process starts with `clone()` (which `fork()` wraps). Memory is shared copy-on-write, so a fork of a 10 GB process is cheap until one side writes to its pages. Then `execve()` replaces the program image.
- To the kernel, threads are just tasks that share an address space. `ps -eLf` or `/proc/<pid>/task/` shows them. Each one is scheduled on its own.
- When a process exits, it stays a **zombie** until the parent calls `wait()`. A zombie holds no memory, only a PID and its exit status. Lots of zombies point to a parent that doesn't reap its children. If the parent dies, the children are re-parented to PID 1 (or to the nearest "subreaper"), which is why PID 1 in a container has to reap.
- PIDs are finite: see `/proc/sys/kernel/pid_max`, and per cgroup, `pids.max`. A fork bomb or thread leak inside a cgroup hits `pids.max` and `fork()` starts failing with `EAGAIN`.

### The scheduler: CFS and EEVDF

- Each CPU has its own run queue. The fair scheduler hands out CPU time in proportion to weight (set by `nice`, or by `cpu.weight` for cgroups).
- **CFS** (Completely Fair Scheduler) tracked each task's *virtual runtime* and always ran the task with the least. Starting with Linux 6.6, the kernel began replacing CFS with **EEVDF** (Earliest Eligible Virtual Deadline First). EEVDF still shares CPU fairly by weight, but each task also gets a virtual deadline based on its time slice, so latency-sensitive tasks with short slices can run sooner without needing extra weight ([kernel docs: EEVDF](https://docs.kernel.org/scheduler/sched-eevdf.html), [CFS](https://docs.kernel.org/scheduler/sched-design-CFS.html)).
- Real-time classes (`SCHED_FIFO`, `SCHED_RR`) run before fair tasks. A runaway RT task can starve everything else on that CPU.
- Load balancing moves tasks between CPUs, but not instantly. So one CPU can have a queue while another sits idle for a short time. That shows up as **run-queue latency**: time spent runnable but waiting for a CPU.
- `vmstat`'s `r` column is the number of runnable tasks. `/proc/<pid>/sched` and `/proc/<pid>/status` (`voluntary_ctxt_switches`, `nonvoluntary_ctxt_switches`) show how a task gives up the CPU. Lots of non-voluntary switches mean it's being preempted, which usually means CPU contention.

### cgroups v2

cgroup v2 is one unified hierarchy under `/sys/fs/cgroup`. Each controller exposes files you can read directly ([kernel docs: cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)).

**CPU.**

- `cpu.weight` (1-10000, default 100): a relative share, which only matters when CPUs are contended.
- `cpu.max` is `$MAX $PERIOD`, default `max 100000`, meaning no limit with a 100 ms period. `200000 100000` means 200 ms of CPU time every 100 ms, so two CPUs' worth.
- The quota is shared by **all threads** in the cgroup. A service with 8 busy threads and a 2-CPU limit can burn its 200 ms of quota in 25 ms of wall time. Then it's **throttled** for the other 75 ms of the period, even if the node is idle. Average CPU use looks fine; p99 latency gets up to 75 ms added to it. This is the most common "latency up, CPU fine" cause in containers.
- `cpu.stat` shows `nr_periods`, `nr_throttled` and `throttled_usec`. A rising `nr_throttled / nr_periods` ratio is the signal. `cpu.max.burst` lets a cgroup save unused quota for short bursts.

**Memory.**

- `memory.current` is everything charged to the cgroup, **including page cache** from files it read or wrote. A container that copies big files can look close to its limit when most of that memory is reclaimable cache.
- `memory.min` and `memory.low` are protection: memory below them is kept (hard, or best-effort) when the system needs to reclaim.
- `memory.high` is a throttle. Above it, the cgroup's tasks are slowed down and pushed into heavy reclaim, but never OOM-killed for going over it.
- `memory.max` is the hard limit. If usage reaches it and reclaim can't free enough, the OOM killer runs **inside that cgroup**.
- `memory.events` counts `low`, `high`, `max`, `oom` and `oom_kill`. `memory.stat` breaks usage into `anon`, `file`, `kernel`, `sock` and so on. Read both before deciding something "leaks".

**Pressure (PSI).** `/proc/pressure/{cpu,memory,io}` and each cgroup's `cpu.pressure`, `memory.pressure` and `io.pressure` show the share of time tasks were stalled waiting for that resource ([kernel docs: PSI](https://docs.kernel.org/accounting/psi.html)). `some` means at least one task was stalled; `full` means all non-idle tasks were stalled at once. `memory full avg10=20` means that for 20% of the last 10 seconds, nothing in that group made progress because of memory. PSI is a better saturation signal than utilisation, and tools like systemd-oomd act on it.

### Namespaces

A namespace gives a process its own view of one kernel resource ([namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html)):

| Namespace | Isolates |
|---|---|
| mount | mount points (the container's root filesystem) |
| PID | process IDs; the first process is PID 1 inside |
| network | interfaces, routes, iptables/nftables rules, sockets, conntrack table |
| UTS | hostname |
| IPC | System V IPC, POSIX message queues |
| user | UID/GID mappings, so root in the container can be unprivileged outside |
| cgroup | the view of the cgroup hierarchy |
| time | `CLOCK_MONOTONIC` and `CLOCK_BOOTTIME` offsets |

`lsns` lists them. `nsenter -t <pid> -n ss -tanp` runs the host's `ss` inside a container's network namespace, which is the fastest way to debug a container with no tools in it. Namespaces isolate *what you can see*; cgroups limit *what you can use*. Neither is a security boundary on its own; capabilities, seccomp and LSMs (AppArmor, SELinux) do that part.

### Virtual memory

- Every process sees its own virtual address space. Pages are mapped to physical memory on first touch (a **minor fault**), or read from disk (a **major fault**, which is slow).
- **VSZ** is mapped address space and means very little. **RSS** is resident memory, but it counts shared pages in full for every process. **PSS** splits shared pages fairly (`smem`, or `/proc/<pid>/smaps_rollup`).
- **Overcommit:** Linux lets processes allocate more than exists and fails later, at page-fault time, via the OOM killer. `vm.overcommit_memory` is 0 (heuristic, the default), 1 (always allow) or 2 (strict accounting) ([vm sysctl docs](https://docs.kernel.org/admin-guide/sysctl/vm.html)).
- **Huge pages** (2 MB on x86-64 instead of 4 KB) cut TLB misses. They come in two kinds with very different behaviour; see [huge pages](#huge-pages-thp-and-hugetlbfs) below.
- `vm.swappiness` (0-200) is the relative cost of swapping anonymous memory versus dropping page cache, not a "swap threshold".

### Page cache and writeback

- Reads fill the page cache, and later reads of the same data come from memory. `free -m`'s `available` column, not `free`, is what you can actually use, because the cache gives memory back when needed.
- Buffered writes only dirty pages in the cache. Background flusher threads write them out once dirty data passes `vm.dirty_background_ratio` (default 10% of reclaimable memory) or ages past `dirty_expire_centisecs` (default 30 s, checked every 5 s). Once dirty data hits `vm.dirty_ratio` (default 20%), the **process doing the writing** is made to write back itself and stalls ([page-writeback.c](https://github.com/torvalds/linux/blob/master/mm/page-writeback.c)).
- On a box with 256 GB of RAM, 20% is about 50 GB of dirty data. When it flushes, everything that writes, or calls `fsync()`, can stall for seconds. Lowering those settings with `dirty_background_bytes` and `dirty_bytes` trades throughput for smoother latency.
- `fsync()` forces the file's dirty pages and metadata to stable storage. Databases call it on commit, so their commit latency is really disk-flush latency.

### Memory reclaim: kswapd and direct reclaim

Free memory isn't wasted memory to Linux; it fills it with page cache. So the interesting question is how fast it can get memory back when something asks for it.

- Each memory zone has three **watermarks**: min, low and high. When free pages fall below **low**, the kernel wakes **kswapd** (one per NUMA node), which reclaims in the background until free pages pass **high**. Nobody waits for it.
- If allocations outrun kswapd and free memory reaches **min**, the allocating task has to reclaim pages itself before it gets its memory. That's **direct reclaim**, and the time shows up as latency in whatever the task was doing: a request, a `malloc`, a page fault.
- `vm.min_free_kbytes` sets the min watermark. `vm.watermark_scale_factor` sets the gap between the watermarks in units of 0.01% of memory (default 10, so 0.1%; maximum 3000). The kernel docs say a high rate of `allocstall` or `kswapd_low_wmark_hit_quickly` means kswapd's buffer is too small for your allocation bursts, and this knob is the fix ([vm sysctl docs](https://docs.kernel.org/admin-guide/sysctl/vm.html)).
- What gets reclaimed: clean page cache is cheap (drop it), dirty page cache has to be written first, anonymous memory needs swap. Without swap, anonymous pages can't be reclaimed at all, so under pressure the kernel throws away page cache, including the executable code of running programs, and then has to read it straight back. That's **thrashing**, and `workingset_refault_file` in `/proc/vmstat` (or a cgroup's `memory.stat`) counts it.
- cgroups reclaim the same way, one level down: a cgroup that hits `memory.high` or `memory.max` reclaims from its own pages first. A container can thrash while the host has plenty free. [Lab 09](../../labs/09-memory-pressure/) shows this.
- Counters to know in `/proc/vmstat`: `pgscan_kswapd` and `pgscan_direct` (pages scanned), `pgsteal_kswapd` and `pgsteal_direct` (pages reclaimed), `allocstall_*` (direct reclaim entries), `compact_stall` (tasks that had to compact memory to get a contiguous block), `workingset_refault_*` (pages read back soon after being evicted). Direct-reclaim counters growing on a latency-sensitive host is a finding on its own.

### NUMA

- On multi-socket servers, and on many large single-socket CPUs, memory is split into **NUMA nodes**, each attached to some of the cores. Access to another node's memory is slower than local access; the kernel docs call it a "performance penalty" ([numa_balancing](https://docs.kernel.org/admin-guide/sysctl/kernel.html)). `numactl --hardware` shows the nodes, their memory and the relative distance table.
- By default the kernel allocates memory on the node of the CPU that first touches it. A process that allocates on node 0 and is later scheduled on node 1 reads its memory remotely.
- **Automatic NUMA balancing** (`kernel.numa_balancing`) samples page accesses with hinting faults and migrates pages towards the node that uses them. It helps long-running processes, and costs some CPU for the faults and migrations. `numa_hint_faults` and `numa_pages_migrated` in `/proc/vmstat` show how busy it is.
- `vm.zone_reclaim_mode` is off by default: when a node runs out, allocations spill to other nodes instead of reclaiming locally. Turning it on can make a node evict its page cache while other nodes have free memory, which looks like a mysterious cache-hit drop ([vm sysctl docs](https://docs.kernel.org/admin-guide/sysctl/vm.html)).
- `numastat -p <pid>` shows how a process's memory is spread across nodes. For latency-critical services that fit on one node, `numactl --cpunodebind=0 --membind=0` (or Kubernetes' Topology Manager with the `single-numa-node` policy) keeps CPU and memory together.
- The classic failure: a database with a buffer pool bigger than one node, pinned with `--membind` to one node, hits the OOM killer or swaps while the other node has gigabytes free. `--interleave=all` spreads big shared allocations evenly.

### Huge pages: THP and hugetlbfs

- **hugetlbfs** pages are reserved up front (`vm.nr_hugepages`, or at boot for 1 GB pages), never swapped, and only used by programs that ask for them (databases, DPDK, JVMs with the right flag). `HugePages_Total` and `HugePages_Free` in `/proc/meminfo` show them. Reserved huge pages are taken away from everything else even when unused, so a wrong number on a host is a memory leak you configured.
- **Transparent huge pages (THP)** are automatic. `/sys/kernel/mm/transparent_hugepage/enabled` is `always`, `madvise` (only for regions that ask with `madvise(MADV_HUGEPAGE)`) or `never`. The `defrag` file decides how hard the kernel tries to *make* a huge page on a fault: synchronously compacting memory (`always`), waking background compaction (`defer`), or only for `madvise` regions ([THP docs](https://docs.kernel.org/admin-guide/mm/transhuge.html)).
- **khugepaged** scans memory in the background and collapses runs of small pages into huge ones. `AnonHugePages` in `/proc/meminfo` (and per mapping in `/proc/<pid>/smaps`) shows how much THP memory is in use.
- The costs: synchronous compaction stalls a page fault for milliseconds; memory bloat, because a process that touches one byte in a 2 MB region gets 2 MB; and copy-on-write after `fork()` copying 2 MB at a time. Redis's docs describe exactly that last one: with THP on, a fork for persistence causes copy-on-write of almost the whole process memory, big latency and big memory use, and they say to disable THP ([Redis latency docs](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)).
- A reasonable default for mixed fleets is `enabled=madvise` with `defrag=defer+madvise`: programs that know they benefit (JVMs with `-XX:+UseTransparentHugePages`, some databases) opt in, and nobody else pays for compaction. Check what your database vendor recommends; some say `never`.

### The OOM killer

- When a cgroup hits `memory.max`, or the whole machine runs out, the kernel picks a victim by **badness**: roughly the task's RSS plus swap plus page-table pages, plus `oom_score_adj` scaled to total memory ([mm/oom_kill.c](https://github.com/torvalds/linux/blob/master/mm/oom_kill.c)). `oom_score_adj` runs from -1000 (never kill) to +1000 ([proc_pid_oom_score_adj(5)](https://man7.org/linux/man-pages/man5/proc_pid_oom_score_adj.5.html)). `/proc/<pid>/oom_score` shows the current score.
- Kubernetes sets `oom_score_adj` by QoS: -997 for Guaranteed pods, 1000 for BestEffort, and something in between for Burstable based on the memory request ([node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/)).
- `dmesg -T | grep -i -A20 "out of memory\|oom-kill"` shows which cgroup hit its limit (`oom-kill:constraint=CONSTRAINT_MEMCG` versus `CONSTRAINT_NONE` for a global OOM), the task list with RSS, and the victim.
- With `memory.oom.group=1`, the kernel kills the whole cgroup instead of one process, which is safer for workloads where a half-dead process group is worse than a restart.

### The I/O stack

```text
read()/write() → VFS → filesystem (ext4, xfs) → page cache
              → block layer (blk-mq) → I/O scheduler → driver → device
```

- **blk-mq** gives each CPU its own software queue that maps onto hardware queues ([blk-mq docs](https://docs.kernel.org/block/blk-mq.html)). NVMe devices have many hardware queues.
- I/O schedulers: `none` (common for NVMe), `mq-deadline`, `bfq` and `kyber`. See and change them in `/sys/block/<dev>/queue/scheduler`.
- `iostat -xz 1`: `r_await`/`w_await` is average latency including queueing, and `aqu-sz` is average queue depth. `%util` only means "the device was busy some of the time". On SSDs and NVMe, which serve many requests in parallel, 100% `%util` doesn't mean saturated. Check latency and queue depth instead.
- Direct I/O (`O_DIRECT`) skips the page cache. Databases use it so they can manage their own caching.

### io_uring

- `io_uring` replaces "one syscall per I/O" with two ring buffers shared between the process and the kernel: the process puts requests on the **submission queue** (SQ), calls `io_uring_enter(2)` once for a batch (or not at all, with a kernel polling thread), and reads results from the **completion queue** (CQ) ([io_uring(7)](https://man7.org/linux/man-pages/man7/io_uring.7.html)). It works for files and sockets, and gives truly async buffered I/O, which the old Linux AIO never did.
- It's fast because it batches and avoids syscalls. It's also a large, young attack surface. Google reported that 60% of the kernel exploits submitted to its kCTF bug bounty in one year used io_uring, and said it disabled io_uring on ChromeOS and on production Google servers ([Google security blog, June 2023](https://security.googleblog.com/2023/06/learnings-from-kctf-vrps-42-linux.html)).
- `kernel.io_uring_disabled` controls it: 0 allows everyone (the default), 1 allows only processes in `kernel.io_uring_group`, 2 disables it for everyone ([kernel sysctl docs](https://docs.kernel.org/admin-guide/sysctl/kernel.html)).
- Debugging is different: an io_uring program makes very few syscalls, so `strace` shows almost nothing. Use the `io_uring:*` tracepoints with `perf trace` or bpftrace, and look for `iou-wrk-*` and `iou-sqp-*` kernel threads in `ps`.
- Staff-level take: io_uring is a per-workload decision (a storage engine or proxy that needs the throughput), with a seccomp or sysctl policy saying who may use it, not something to allow or ban by default without thinking.

### The system-call path

- A system call switches from user mode to kernel mode via the `syscall` instruction on x86-64, runs the handler, and returns. It costs from tens of nanoseconds up, plus whatever the handler does. Some calls, like `clock_gettime`, are served by the **vDSO** in user space and never enter the kernel.
- `strace` uses `ptrace`. It stops the process on every syscall, which can slow a busy process down by many times, so never leave it attached to a production hot path. `perf trace` and eBPF tools see the same calls with much lower overhead.

### Interrupts and softirqs

- A device signals the CPU with a **hardware interrupt**. The handler does as little as possible and schedules the rest as a **softirq** (`NET_RX`, `NET_TX`, `TIMER`, `BLOCK`, `RCU`, `SCHED` and a few more), which runs soon after on the same CPU. `/proc/interrupts` counts hardware interrupts per CPU and device; `/proc/softirqs` counts softirqs per CPU.
- Network receive uses **NAPI**: after the first interrupt, the driver is polled in softirq context. One polling cycle handles at most `net.core.netdev_budget` packets (default 300) or `netdev_budget_usecs` (default two jiffies, so 8 ms at `HZ=250`) ([net sysctl docs](https://docs.kernel.org/admin-guide/sysctl/net.html), [net/core/hotdata.c](https://github.com/torvalds/linux/blob/master/net/core/hotdata.c)).
- When softirq work keeps coming, the kernel hands it to the per-CPU **`ksoftirqd/N`** thread, which is scheduled like a normal task. A `ksoftirqd` at high CPU means that core is spending its time on packet (or timer, or block) processing.
- `/proc/net/softnet_stat` has one line per CPU, in hex. The first column is packets processed, the second is packets **dropped** because the per-CPU backlog (`netdev_max_backlog`, default 1000) was full, and the third is **time_squeeze**: how often the budget ran out with work still waiting ([net/core/net-procfs.c](https://github.com/torvalds/linux/blob/master/net/core/net-procfs.c)). Growing drops or squeezes on one CPU while others idle means the interrupt load isn't spread.
- `mpstat -P ALL 1` shows `%irq` and `%soft` per CPU. One core at 100% `%soft` with the rest idle is the signature of a NIC with too few queues, or all queues' interrupts pinned to one core. Fixes: more NIC queues (`ethtool -L`), RSS and IRQ affinity (`irqbalance` or manual `smp_affinity`), and RPS for devices with one queue. The [networking page](networking-internals.md#the-kernel-packet-path) covers the receive path.

### D state and hung tasks

- `D` (uninterruptible sleep) means a task is waiting inside the kernel for something it can't abandon halfway: usually disk or network-filesystem I/O, sometimes a kernel lock. Normal signals don't wake it, and it counts towards the load average, which is why a load of 200 on an idle machine usually means D-state tasks, not CPU.
- `SIGKILL` works on tasks in `TASK_KILLABLE` sleeps (many NFS and filesystem paths use it), but not on plain `TASK_UNINTERRUPTIBLE` ones ([LWN: TASK_KILLABLE](https://lwn.net/Articles/288056/)).
- The kernel's hung-task detector logs "task ... blocked for more than 120 seconds" with a stack trace when a D-state task hasn't run for `kernel.hung_task_timeout_secs` (default 120). `kernel.hung_task_panic` can turn that into a panic, which some fleets use to reboot a stuck node rather than leave it half alive ([kernel sysctl docs](https://docs.kernel.org/admin-guide/sysctl/kernel.html), [lib/Kconfig.debug](https://github.com/torvalds/linux/blob/master/lib/Kconfig.debug)).
- Triage, in order:
  1. `ps -eo pid,stat,wchan:32,comm | awk '$2 ~ /D/'` lists D-state tasks and the kernel function they're waiting in.
  2. `cat /proc/<pid>/stack` (root) shows the full kernel stack. `nfs_`, `rpc_` frames mean the NFS server; `blk_`, `io_schedule`, `jbd2` mean the local disk or journal; `rwsem` or `mutex` frames mean a kernel lock, and you then need to find the holder.
  3. `echo w > /proc/sysrq-trigger` dumps all blocked tasks to `dmesg` at once.
  4. Check the device: `iostat -xz 1` for a disk with huge `await` and nothing completing, `dmesg` for I/O errors, resets or timeouts, `nfsstat -c` and `mount` options for NFS.
- An NFS mount with `hard` (the default) retries forever, so every process touching it goes to D state when the server disappears. That's the right default for data safety; the operational fix is monitoring the server and keeping NFS off the path of things that must stay up, not switching to `soft` and risking silent data loss.

### Virtualisation and the hardware underneath

- **KVM** turns the Linux kernel into a hypervisor. A user-space program (QEMU, or a cloud provider's own VMM) opens `/dev/kvm` and uses ioctls to create a VM and its virtual CPUs ([KVM API](https://docs.kernel.org/virt/kvm/api.html)); each vCPU is a thread on the host, scheduled like any other. Guests use paravirtual **virtio** devices for disk and network instead of emulated hardware.
- On AWS, Nitro moves storage, networking and management onto dedicated cards and uses a lightweight hypervisor that AWS describes as close to bare-metal performance for most workloads ([Nitro System](https://docs.aws.amazon.com/ec2/latest/instancetypes/ec2-nitro-instances.html)). EBS volumes and the network appear as NVMe and ENA devices, which is why `nvme` tools work on EBS volumes.
- **Steal time** (`st` in `top`, "time stolen from this vm by the hypervisor" per [top(1)](https://man7.org/linux/man-pages/man1/top.1.html)) is time your vCPU was ready to run but the host ran something else. Sustained steal means a noisy neighbour or CPU credits running out on burstable instances; the fix is a different instance type or host, not tuning inside the guest.
- **Containers vs VMs:** containers share the host kernel (namespaces and cgroups); VMs each run their own. That's why a kernel bug or a kernel parameter affects every container on a node, and why sandboxed runtimes like gVisor and Kata exist (see [container runtime internals](container-runtime-internals.md)).
- **Hardware still fails under the cloud,** and on your own fleet you see it directly:
  - **Memory:** ECC corrects single-bit errors and counts them. The kernel's EDAC subsystem exposes the counters under `/sys/devices/system/edac/mc/` (`ce_count` for corrected, `ue_count` for uncorrected) ([RAS docs](https://docs.kernel.org/admin-guide/RAS/main.html)). A DIMM with a rising corrected-error count is a DIMM about to fail; replace it before the uncorrected error panics the box. `rasdaemon` records these events.
  - **Disks:** `smartctl -a /dev/sda` (or `nvme smart-log /dev/nvme0`) shows reallocated sectors, media errors and wear. I/O errors in `dmesg` and a rising `await` on one disk come first.
  - **CPU and machine checks:** `mce` lines in `dmesg` or the journal.
  - **Out-of-band management:** servers have a **BMC** reachable over IPMI or Redfish, with its own network port: power cycle, serial console and hardware event log (`ipmitool sel list`) when the OS is unreachable.
- At fleet scale, the SRE work is automation: detect the symptom (EDAC counters, SMART, MCE, a host failing health checks), drain the host, file the hardware ticket, and return it to service after repair, without a human deciding each time.

## Debug workflows

### Start with the USE method

For every resource, check **utilisation, saturation and errors** ([Brendan Gregg: USE method](https://www.brendangregg.com/usemethod.html)).

| Resource | Utilisation | Saturation | Errors |
|---|---|---|---|
| CPU | `mpstat -P ALL 1`, `pidstat 1` | `vmstat 1` (`r` > CPUs), `/proc/pressure/cpu`, `cpu.stat` throttling, `runqlat` | `perf stat` for machine-check events; rare |
| Memory | `free -m` (`available`), `memory.current` | `vmstat` `si`/`so`, `/proc/pressure/memory`, `memory.events` `high` | `dmesg` OOM kills, `memory.events` `oom_kill` |
| Disk | `iostat -xz 1` | `aqu-sz`, `await`, `/proc/pressure/io` | `dmesg` I/O errors, `smartctl` |
| Network | `sar -n DEV 1`, `ip -s link` | `ss -tin` (send queues), `nstat` drops, `netstat -s` listen overflows | `ip -s link` errors/drops, `nstat` |
| PIDs, file descriptors | `pids.current`, `/proc/sys/fs/file-nr` | near `pids.max` / `ulimit -n` | `EAGAIN` on fork, `EMFILE` on open |

### Memory, NUMA and interrupts

```bash
vmstat 1                                   # si/so = swap in/out; free and cache trends
grep -E 'allocstall|pgscan_(kswapd|direct)|pgsteal|compact_stall|workingset_refault' /proc/vmstat
sar -B 1                                   # pgscank/s vs pgscand/s: background vs direct reclaim
cat /proc/pressure/memory                  # "some" = someone waited on memory; "full" = everyone did
numactl --hardware                         # nodes, memory per node, distances
numastat -p <pid>                          # where a process's memory lives
grep -E 'AnonHugePages|HugePages_(Total|Free)' /proc/meminfo
cat /sys/kernel/mm/transparent_hugepage/{enabled,defrag}
mpstat -P ALL 1                            # %irq and %soft per CPU
watch -d -n1 cat /proc/softirqs            # which softirq, which CPU
cat /proc/net/softnet_stat                 # hex: col 2 = backlog drops, col 3 = budget squeezes
ps -eo pid,stat,wchan:32,comm | awk '$2 ~ /D/'
```

What to look for: `pgscan_direct` and `allocstall` growing (latency from direct reclaim), refaults growing with no swap (thrashing), `numa_miss` growing in `numastat`, one CPU with all the `NET_RX`, and D-state tasks with the same `wchan`.

### strace

```bash
strace -f -tt -T -p <pid> -e trace=network,file   # follow threads, timestamps, time in each call
strace -c -f -p <pid>                              # summary: which syscalls, how often, how long; Ctrl-C to print
strace -f -e trace=openat -e status=failed ./app   # only failed opens: missing config, permissions
```

Look for: long `-T` times on `read`/`recvfrom` (waiting on a peer), `futex` (lock contention), `epoll_wait` (idle, which is fine), repeated `ENOENT`, and `connect` returning `EINPROGRESS` followed by a long `poll`.

### perf

```bash
perf top -g                                          # live hottest functions, kernel and user
perf record -F 99 -a -g -- sleep 30                  # sample all CPUs at 99 Hz for 30 s with stacks
perf report --stdio --sort comm,dso,symbol | head -60
perf script | ./stackcollapse-perf.pl | ./flamegraph.pl > cpu.svg   # FlameGraph repo
perf stat -e cycles,instructions,cache-misses -p <pid> -- sleep 10  # IPC; low IPC often means memory stalls
perf sched latency                                  # after perf sched record: per-task scheduling delay
```

Sample at 99 Hz, not 100, so you don't sample in lockstep with timer activity. Missing symbols for JIT runtimes (JVM, Node) need a perf map agent. Gregg's [perf examples](https://www.brendangregg.com/perf.html) and [flame graphs](https://www.brendangregg.com/flamegraphs.html) are the reference.

CPU profiles only show on-CPU time. If a request is slow but CPU is low, the time is *off-CPU*: blocked on I/O, locks or the scheduler. Use `offcputime` for that.

### eBPF: bcc and bpftrace

eBPF runs small verified programs in the kernel on events (tracepoints, kprobes, uprobes, perf events), with low overhead and no kernel module ([kernel BPF docs](https://www.kernel.org/doc/html/latest/bpf/index.html), [Gregg: eBPF](https://www.brendangregg.com/ebpf.html)).

[bcc](https://github.com/iovisor/bcc) tools (on Ubuntu they're installed with a `-bpfcc` suffix, for example `runqlat-bpfcc`):

| Tool | Answers |
|---|---|
| `execsnoop` | what short-lived processes are being spawned? (cron storms, health checks forking shells) |
| `opensnoop` | which files are being opened, and which fail? |
| `runqlat` | how long do tasks wait for a CPU? (histogram) |
| `offcputime` | where do threads block when they're not on CPU? |
| `biolatency`, `biosnoop` | disk I/O latency distribution, per request |
| `cachestat` | page cache hit ratio |
| `tcpretrans`, `tcpdrop` | which connections retransmit or drop, and from which kernel path |
| `tcplife`, `tcpconnect`, `tcpaccept` | connection lifetimes, outbound and inbound connections |
| `gethostlatency` | DNS lookup latency from libc calls |
| `oomkill` | OOM kills with the triggering process |
| `syscount` | syscall counts by type or process |

[bpftrace](https://github.com/bpftrace/bpftrace) one-liners (older bpftrace versions write `args->` instead of `args.`):

```bash
# who opens what
bpftrace -e 'tracepoint:syscalls:sys_enter_openat { printf("%s %s\n", comm, str(args.filename)); }'
# CPU profile by kernel stack at 99 Hz
bpftrace -e 'profile:hz:99 { @[kstack] = count(); }'
# block I/O issued, by process
bpftrace -e 'tracepoint:block:block_rq_issue { @[comm] = count(); }'
# read() size distribution for one process
bpftrace -e 'tracepoint:syscalls:sys_exit_read /pid == 1234/ { @bytes = hist(args.ret); }'
```

## Failure scenarios

**Latency up, CPU at 40%, in a container.** `cpu.stat` shows `nr_throttled` climbing every period. The service has a 2-CPU limit and a 16-thread pool (the runtime saw the node's 32 cores and sized its pools for them). Fix: size thread pools to the limit (many runtimes read cgroup limits now, but check), raise or remove the CPU limit and rely on requests (`cpu.weight`) for fairness, or use `cpu.max.burst`.

**Slow, not dead, under memory pressure.** `memory.events` `high` is rising and `memory.pressure` `full` is above zero. The cgroup sits at `memory.high` and every allocation goes through direct reclaim. Nothing is killed, so no alert fires. Fix: raise the limit or reduce the working set. Alert on PSI, not only on OOM kills.

**fsync stalls every few minutes.** A batch job writes tens of GB through the page cache. Dirty data passes `dirty_ratio`, writers stall, and the database on the same disk sees commit latency in seconds. `/proc/meminfo` `Dirty:` and `Writeback:` spike at the same moment. Fix: separate disks, lower `dirty_bytes`, have the batch job use `O_DIRECT` or `fsync` in smaller chunks, or throttle it with `io.max`.

**Deleted log still filling the disk.** `df` says full, `du` disagrees. `lsof +L1` finds the deleted file still held open. (Beginner-tier material, but at staff level the follow-up is "how do you stop this happening across 10,000 hosts?": log rotation that signals the process, `copytruncate` where the process can't reopen, and alerting on `df` and `du` disagreeing.) See [lab 02](../../labs/02-disk-full-inodes/).

**Fork fails with `Resource temporarily unavailable`.** Memory is fine. `pids.current` equals `pids.max` for the cgroup: a thread leak, or a shell script forking in a loop. `execsnoop` shows the pattern.

**Periodic latency spikes with nothing in the app logs.** `perf` shows time in `compact_zone` or `khugepaged`. THP compaction stalls. Fix: set THP to `madvise` or `never` for that workload.

**Load average 300, CPU idle, nothing responds.** Hundreds of tasks in `D` state, all with `wchan` in `rpc_wait_bit_killable` or `nfs_`. The NFS server behind a shared mount went away and everything that touched the mount, including the monitoring agent's `df`, is stuck. Fix: restore the server or lazily unmount; afterwards, keep monitoring agents from walking network mounts (`df -x nfs4`), and treat shared NFS on the critical path as a design problem. See [D state and hung tasks](#d-state-and-hung-tasks) and [scenario 4](../../interview/troubleshooting-scenarios.md#4-a-process-is-stuck-in-d-state).

**p99 latency spikes every few seconds on a host with 20 GB "free".** `sar -B` shows `pgscand/s` (direct reclaim) spiking with every allocation burst; `allocstall` climbs in `/proc/vmstat`. The app allocates in large bursts faster than kswapd refills free memory. Fix: raise `vm.watermark_scale_factor` so kswapd starts earlier and keeps a bigger buffer, or `min_free_kbytes`; confirm with `allocstall` flattening.

**A database is 30% slower on the new two-socket machines.** `numastat -p` shows most of its memory on node 0 while half its threads run on node 1. Fix: interleave the buffer pool (`numactl --interleave=all`) or run one instance per node, pinned to that node's CPUs and memory.

**Packet drops at 40% overall CPU.** `mpstat` shows CPU 0 at 100% `%soft`, the rest mostly idle; `/proc/net/softnet_stat` shows the third column (time squeeze) growing on CPU 0 only, and `/proc/interrupts` shows every NIC queue's interrupt on CPU 0. Fix: spread IRQ affinity across cores (`irqbalance` or `smp_affinity`), check the NIC has enough queues with `ethtool -l`, and enable RPS if it has only one.

## Interview questions

1. A latency-sensitive service in Kubernetes has p99 spikes of about 80 ms, but CPU use averages 30% of its limit. What's going on and how do you prove it? `hard`

   <details>
   <summary>Answer</summary>

   Most likely CFS bandwidth throttling. The quota in `cpu.max` is enforced per 100 ms period across all threads, so a burst of parallel work can use the whole quota early in the period and then wait out the rest. Average use stays low because the bursts are short. Prove it with `cat /sys/fs/cgroup/.../cpu.stat` over time: `nr_throttled` and `throttled_usec` going up, matched against the latency spikes. cAdvisor exposes `container_cpu_cfs_throttled_periods_total`. Fixes, in order of preference: size thread pools to the CPU limit, raise or remove the limit and rely on requests for fairness, or allow bursts with `cpu.max.burst`. Then measure again.

   </details>

2. Explain the difference between `memory.high` and `memory.max`. When would you set `memory.high`? `hard`

   <details>
   <summary>Answer</summary>

   `memory.max` is a hard limit: when usage can't be reclaimed below it, the OOM killer runs inside the cgroup. `memory.high` is a throttle: above it, the cgroup's tasks are slowed and forced into reclaim, but nothing is killed for crossing it. Set `memory.high` a little below `memory.max` so a workload slows down and gives you a pressure signal before it gets killed. Watch `memory.events` (`high` counts) and `memory.pressure`. The risk is a workload stuck at `memory.high` that's slow without any alert, so alert on PSI.

   </details>

3. Walk through what happens, step by step, when a container hits its memory limit. `hard`

   <details>
   <summary>Answer</summary>

   Allocation pushes `memory.current` toward `memory.max`. The kernel tries reclaim in that cgroup first: dropping clean page cache, writing dirty pages, swapping anonymous memory if swap is allowed. If that frees enough, the allocation succeeds (slowly). If not, the cgroup OOM killer picks the task with the highest badness score in that cgroup (RSS + swap + page tables, adjusted by `oom_score_adj`) and sends SIGKILL. `memory.events` `oom_kill` goes up, `dmesg` logs `constraint=CONSTRAINT_MEMCG`, and if it was the container's main process the runtime reports exit 137 and Kubernetes shows `OOMKilled`. If `memory.oom.group` is set, the whole cgroup is killed.

   </details>

4. A host has 64 GB of RAM, `free` shows 500 MB free, and the team wants more memory. What do you check? `hard`

   <details>
   <summary>Answer</summary>

   `free`'s "free" column is nearly meaningless; Linux uses spare memory for page cache. Check `available`. Then `/proc/meminfo`: how much is `Cached`, `Dirty`, `AnonPages`, `Shmem` (tmpfs counts here and can't simply be dropped), `Slab` (`SReclaimable` vs `SUnreclaim`). Then pressure: `vmstat` `si`/`so` and `/proc/pressure/memory`. If PSI is near zero and `available` is healthy, there's no problem. If `SUnreclaim` is large and growing, look for a kernel memory leak (`slabtop`).

   </details>

5. How does the kernel decide which process the OOM killer kills, and how do you protect a critical one? `hard`

   <details>
   <summary>Answer</summary>

   It computes a badness score per candidate task: resident memory plus swap entries plus page-table pages, plus `oom_score_adj` scaled to total memory. The highest score is killed. Only tasks in the constrained scope are candidates: the cgroup for a cgroup OOM, everything for a global OOM. Protect a process with a negative `oom_score_adj` (-1000 makes it unkillable, which is dangerous if it's the one leaking), by putting it in a cgroup with `memory.min` protection, or in Kubernetes by making it Guaranteed QoS. The better answer is to stop relying on the OOM killer: set limits so the leaker hits its own `memory.max` first.

   </details>

6. What's the difference between CFS and EEVDF, and does it matter to an SRE? `hard`

   <details>
   <summary>Answer</summary>

   Both share CPU fairly by weight. CFS picks the task with the lowest virtual runtime and has heuristics for wakeup latency. EEVDF, which replaced it starting in Linux 6.6, gives each task a virtual deadline based on its requested slice and runs the eligible task with the earliest deadline, so latency-sensitive tasks can ask for shorter slices instead of relying on heuristics. For an SRE it matters in two ways: scheduling-latency behaviour can change after a kernel upgrade (so benchmark latency-sensitive services on the new kernel before rolling it out), and the old CFS tuning knobs some teams set are gone or behave differently. Measure with `runqlat` before and after.

   </details>

7. How would you find what a process is doing if it's slow but using almost no CPU? `hard`

   <details>
   <summary>Answer</summary>

   It's spending time off-CPU. `cat /proc/<pid>/wchan` and `/proc/<pid>/stack` for a quick look at where it's blocked; `strace -T -p` to see which syscalls take time (a long `recvfrom` means waiting on a peer, `futex` means lock contention, `read` on a file means disk). For the whole picture, `offcputime -p <pid>` from bcc gives stacks weighted by blocked time, which you can turn into an off-CPU flame graph. Check `runqlat` too: if it's runnable but waiting for a CPU, that's scheduler contention, not blocking.

   </details>

8. Why is `strace` dangerous in production and what do you use instead? `hard`

   <details>
   <summary>Answer</summary>

   `strace` uses `ptrace`, which stops the traced process twice for every syscall and context-switches to the tracer. A syscall-heavy process can slow down many times over, and that can turn a slow service into an outage. Use it briefly, with `-e` filters, on one instance taken out of rotation. For production, use `perf trace` or eBPF (`syscount`, `opensnoop`, bpftrace on syscall tracepoints), which summarise in the kernel and cost far less.

   </details>

9. A database's commit latency jumps to several seconds every few minutes. The disk is an NVMe drive with low average utilisation. Where do you look? `hard`

   <details>
   <summary>Answer</summary>

   Periodic stalls point at writeback. Check `/proc/meminfo` `Dirty` and `Writeback` over time, and whether another process on the host writes a lot through the page cache. When dirty data passes `vm.dirty_ratio`, writers are throttled, and a large flush can queue ahead of the database's `fsync`. `biolatency` shows the latency distribution; `biosnoop` shows who issued the I/O. Also check the filesystem journal (ext4 `jbd2`, XFS log) and whether the device itself has periodic latency (garbage collection on cheap SSDs). Fixes: isolate the database disk, cap dirty memory with `dirty_bytes`/`dirty_background_bytes`, throttle the batch writer with `io.max`.

   </details>

10. Explain load average on Linux and why it can mislead you. `hard`

    <details>
    <summary>Answer</summary>

    It's an exponentially damped average of tasks that are runnable plus tasks in uninterruptible sleep (`D`), over 1, 5 and 15 minutes. Because it includes `D` tasks, disk or NFS waits raise it without using CPU. It's system-wide, so it hides one saturated cgroup or one hot core. It counts threads, so a program with 200 threads blocked on NFS can show load 200 on an idle box. Use PSI (`/proc/pressure/*`) for real saturation, `mpstat -P ALL` for per-CPU detail, and `vmstat` to split runnable (`r`) from blocked (`b`).

    </details>

11. What does a container actually consist of, at the kernel level? What does that mean for isolation? `hard`

    <details>
    <summary>Answer</summary>

    A set of processes with their own namespaces (mount, PID, network, UTS, IPC, optionally user, cgroup, time), placed in a cgroup that limits CPU, memory, I/O and PIDs, with a root filesystem from overlay layers, reduced capabilities, a seccomp filter and usually an LSM profile. They share the host kernel. So a kernel bug or a container with `CAP_SYS_ADMIN` and host mounts can escape; noisy neighbours share the page cache, kernel locks, conntrack and the network stack; and some resources aren't namespaced at all (kernel keyrings historically, some `/proc` and `/sys` entries, the system clock). For stronger isolation you use user namespaces, gVisor, or micro-VMs like Firecracker or Kata.

    </details>

12. You need to know which process on a busy host is doing the most disk I/O, and what latency it's seeing. Which tools, in what order? `hard`

    <details>
    <summary>Answer</summary>

    `iostat -xz 1` to see which device is busy and its latency and queue depth. `pidstat -d 1` or `iotop` for I/O per process. `biolatency -D` for the latency distribution per disk, which shows tails that averages hide. `biosnoop` for per-request detail with the process name, size and latency. Then `io.stat` and `io.pressure` in the cgroup to see whether the slow I/O belongs to one container. Remember that writes are often issued by kernel flusher threads, not by the process that dirtied the pages, so the "who" can be misleading for buffered writes.

    </details>

13. How would you roll out a kernel or kernel-setting change across 50,000 hosts? `hard`

    <details>
    <summary>Answer</summary>

    Treat it like a code deploy. Write down the expected effect and the metrics that show it (latency, PSI, throttling, error rates), then canary on a few hosts per hardware type and workload, compare against a control group, and widen in stages: one rack, one cluster, one zone, one region, with automatic halt on regression. Make it reversible: sysctls via config management with a fast revert, kernels with the previous version still installed and a reboot path. Watch for interactions you can't predict (a scheduler change hurting one latency-sensitive tenant). Record why the setting exists so nobody "cleans it up" in two years.

    </details>

14. A latency-sensitive service shows periodic p99 spikes. CPU, disk and network look fine. Memory is 60% used. Where do you look? `hard`

    <details>
    <summary>Answer</summary>

    At reclaim and compaction, because "60% used" says nothing about how fast the kernel can hand out memory. I'd check `/proc/vmstat` for `allocstall` and `pgscan_direct` growing (tasks doing direct reclaim), `compact_stall` (tasks compacting for huge pages), and `/proc/pressure/memory` `some`. `sar -B` lines up direct scans with the spikes. `perf record -g` during a spike would show stacks in `try_to_free_pages` or `compact_zone`. If it's direct reclaim, raise `watermark_scale_factor` so kswapd keeps more free; if it's THP compaction, set `defrag` to `defer+madvise` or THP to `madvise`. If it's a container, check the cgroup's own `memory.events` and `memory.stat`, because it may be reclaiming at its limit while the host is fine.

    </details>

15. A node has a load average of 400 and the box is unresponsive, but `top` shows CPUs mostly idle. Walk me through it. `hard`

    <details>
    <summary>Answer</summary>

    Load average counts tasks that are runnable *or* in uninterruptible sleep, so high load with idle CPUs means D-state tasks. `ps -eo pid,stat,wchan:32,comm | awk '$2 ~ /D/'` lists them, and the `wchan` column usually groups them: all in NFS RPC waits, or all waiting on one block device, or on one lock. `cat /proc/<pid>/stack` for one of them, or `echo w > /proc/sysrq-trigger` for all, shows the kernel path. `dmesg` will have "blocked for more than 120 seconds" hung-task warnings with stacks. Then check the dependency: the NFS server, `iostat` for a device with requests in flight and nothing completing, or I/O errors. Mitigate by restoring the dependency, failing the disk, or draining the node; `kill -9` won't help for non-killable sleeps. Follow-ups: keep critical processes off network filesystems, make agents skip network mounts, and decide whether `hung_task_panic` (reboot and move on) is better for this fleet than a node stuck half-alive.

    </details>

16. A latency-sensitive service on a cloud VM has periodic p99 spikes with no change in its own CPU usage. `top` shows `st` jumping to 20-30% during the spikes. What's happening and what do you do? `hard`

    <details>
    <summary>Answer</summary>

    Steal time is time the vCPU was runnable but the hypervisor ran something else. 20-30% steal during the spikes means the guest isn't getting the CPU it thinks it has: a noisy neighbour on a shared host, or a burstable instance (like AWS T-family) that has run out of CPU credits and is being throttled to its baseline. Confirm with the provider's metrics (CPU credit balance for burstable types) and correlate steal with the latency spikes. Fixes: move to a non-burstable or larger instance type, use dedicated hosts or instances for the most sensitive tier, or stop and start the instance to land on a different host as a short-term fix. Tuning inside the guest won't help, because the guest can't create CPU time the hypervisor isn't giving it. Add steal to the node dashboards so it's visible next time.

    </details>

## Links

- [Kernel docs: cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html), [PSI](https://docs.kernel.org/accounting/psi.html), [EEVDF](https://docs.kernel.org/scheduler/sched-eevdf.html), [vm sysctls](https://docs.kernel.org/admin-guide/sysctl/vm.html), [blk-mq](https://docs.kernel.org/block/blk-mq.html)
- Man pages: [namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html), [clone(2)](https://man7.org/linux/man-pages/man2/clone.2.html), [strace(1)](https://man7.org/linux/man-pages/man1/strace.1.html), [capabilities(7)](https://man7.org/linux/man-pages/man7/capabilities.7.html)
- Brendan Gregg: [USE method](https://www.brendangregg.com/usemethod.html), [perf examples](https://www.brendangregg.com/perf.html), [eBPF tools](https://www.brendangregg.com/ebpf.html), [Linux performance](https://www.brendangregg.com/linuxperf.html)
- [bcc](https://github.com/iovisor/bcc) and [bpftrace](https://github.com/bpftrace/bpftrace)
- [LWN: TASK_KILLABLE](https://lwn.net/Articles/288056/)
