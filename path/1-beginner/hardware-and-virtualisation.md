# Hardware and virtualisation from zero

Part of the [Linux track](../../tracks/linux.md), alongside [Linux fundamentals](linux.md). **Prerequisites:** the first four Linux steps, enough to run commands and read their output. **Time:** 3-4 hours.

Almost every server you'll look after is a virtual machine on someone else's hardware, and most performance problems come down to which part of the machine ran out first. This page names the parts, shows you how to read them on a real machine, explains what a VM and a hypervisor are, and gives you the handful of numbers that explain "why is it slow". The [staff-level version](../4-staff/linux-internals.md#virtualisation-and-the-hardware-underneath) goes deeper on KVM, Nitro, NUMA and steal time once you've finished here.

Every output below was captured on one machine on 6 December 2026 (an 8-vCPU virtual machine with 15 GiB of memory). Yours will differ; the commands are what matter.

## The four resources

| Part | What it does | Fast or slow | When it's the bottleneck |
|---|---|---|---|
| CPU (cores, threads) | Runs instructions | Nanoseconds per instruction | Run queue longer than the core count; high `us`/`sy` in `vmstat` |
| RAM | Holds running programs and the page cache | Roughly a hundred nanoseconds to reach | Swapping, OOM kills, page cache too small |
| Disk (HDD, SSD, NVMe) | Keeps data across reboots | Microseconds for SSD and NVMe, milliseconds for spinning disks | High `wa` in `vmstat`, long `await` in `iostat` (from the sysstat package) |
| Network card | Moves bytes to other machines | Microseconds inside a data centre, milliseconds between regions | Retransmits, full bandwidth, packet drops |

The gap between the rows is the point. Memory is orders of magnitude faster than a disk or a network round trip, which is why caches exist at every layer and why "it was fast on my laptop" so often fails in production.

A few terms you'll meet:

- A **core** is one independent processor. **Hyper-threading** (SMT) lets one core run two threads, which the OS shows as two CPUs. Cloud providers call each of these a **vCPU**.
- **Cache** is small, very fast memory on the CPU (L1, L2, L3). Programs that touch memory in order run faster than programs that jump around, because the cache loads neighbouring data for free.
- A **socket** is a physical CPU package. Servers have one or two. With two, each socket has its own memory, so a thread reading the other socket's memory is slower. That's **NUMA**; you only need the word for now.
- **SSD** and **NVMe** are flash storage with no moving parts; **HDD** spins platters and is slow at random access. NVMe is the protocol modern flash disks use over PCIe.

## Read the machine you're on

Four commands tell you most of what you need.

```text
$ lscpu | grep -E "^(CPU\(s\)|Model name|Thread|Core|Socket|L1d|L2|L3|NUMA node\(s\)|Hypervisor)"
CPU(s):                                  8
Model name:                              Intel(R) Xeon(R) Processor
Thread(s) per core:                      1
Core(s) per socket:                      8
Socket(s):                               1
Hypervisor vendor:                       KVM
L1d cache:                               384 KiB (8 instances)
L2 cache:                                16 MiB (8 instances)
L3 cache:                                320 MiB (1 instance)
NUMA node(s):                            1
```

Eight CPUs, one thread per core, one socket. The `Hypervisor vendor` line only appears inside a VM, and we'll come back to it. Note the L3 figure: in a VM, cache sizes describe the host's chip, shared with whoever else lives there ([lscpu(1)](https://man7.org/linux/man-pages/man1/lscpu.1.html)).

```text
$ free -h
               total        used        free      shared  buff/cache   available
Mem:            15Gi       6.4Gi       2.5Gi        26Mi       7.1Gi       9.2Gi
Swap:             0B          0B          0B
```

Read `available`, not `free`. Linux uses spare memory as page cache (`buff/cache`) and gives it back when programs need it, so 2.5 GiB "free" with 9.2 GiB available is a healthy machine. There's no swap here, so if memory does run out the kernel's OOM killer picks a victim. See [Linux fundamentals](linux.md) for that.

```text
$ lsblk
NAME MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
vda  254:0    0  128G  0 disk
vdb  254:16   0  128G  0 disk /workspace
vdc  254:32   0  128G  0 disk /
```

Three virtual disks. The `vd` prefix means **virtio**, a paravirtual disk driver made for VMs; a physical SATA disk would be `sda` and an NVMe disk `nvme0n1`. The name alone tells you whether you're on a VM.

```text
$ nproc
8
$ uname -r
6.18.66+
```

`nproc` is the number the scheduler will use; `uname -r` is the kernel version. Container limits can make `nproc` honest or misleading depending on the runtime, so check it where your program actually runs.

## Why memory and disk feel so different

Two small experiments on the same machine show the gap. The first writes 8 MB in 4 KiB blocks and lets the kernel buffer it. The second asks for each block to reach storage before continuing (`oflag=dsync`).

```text
$ dd if=/dev/zero of=ddtest bs=4k count=2000
8192000 bytes (8.2 MB, 7.8 MiB) copied, 0.0115772 s, 708 MB/s
$ dd if=/dev/zero of=ddtest bs=4k count=2000 oflag=dsync
8192000 bytes (8.2 MB, 7.8 MiB) copied, 0.434929 s, 18.8 MB/s
```

The same data, about 38 times slower, because the first run only wrote into the page cache and the second waited for the disk 2,000 times. This one run isn't a benchmark, but the shape is general: databases make you pay for durability with `fsync`, and that cost is why they batch writes (group commit) and why a fast fsync is the main thing you buy with an expensive disk.

## Virtual machines

A **virtual machine** is a whole computer simulated in software. Programs inside it see a CPU, memory, disks and a network card, and run their own kernel, but the "hardware" is provided by a **hypervisor** running on a real machine (the **host**). The VM is the **guest**.

- Most of a guest's instructions run directly on the host CPU at full speed. The CPU has hardware support for this (Intel VT-x, AMD-V), and the hypervisor steps in only for privileged operations.
- On Linux the hypervisor is usually **KVM**, a part of the kernel. A user-space program such as QEMU creates the VM through `/dev/kvm`, and each of the guest's vCPUs is an ordinary thread on the host ([KVM API](https://docs.kernel.org/virt/kvm/api.html)).
- Guests talk to disks and networks through **virtio** devices, designed to be cheap to emulate, instead of pretending to be a specific real card.
- Cloud instances (EC2, Compute Engine, Azure VMs) are VMs, bare-metal instance types aside. You rent a slice of a host, and other customers' VMs run on the same host.

You can tell from inside whether you're in one:

```text
$ grep -m1 -o -w hypervisor /proc/cpuinfo
hypervisor
```

The `hypervisor` CPU flag is set when the CPU is being virtualised, and `lscpu` reported `Hypervisor vendor: KVM` above. On a physical server neither appears.

`systemd-detect-virt` is a third check, and on this machine it printed `container-other`. That isn't a contradiction: the shell here runs inside a sandbox container, which itself runs in a KVM virtual machine, and `systemd-detect-virt` reports the innermost layer. When you debug, ask which layer each tool is describing.

### VM or container?

| | Virtual machine | Container |
|---|---|---|
| What's isolated | Hardware, so a whole separate kernel | Processes, using namespaces and cgroups on the host's kernel |
| Start time | Typically tens of seconds | Typically under a second |
| Overhead | A kernel and OS per VM | Almost none |
| Isolation strength | Strong: a guest kernel bug stays in the guest | Weaker: all containers share one kernel |
| Typical use | The machines you rent; Kubernetes nodes | The applications that run on those machines |

On a Kubernetes cluster you usually have both: containers inside pods on nodes that are VMs on cloud hosts. When something is slow, you can be looking at the wrong layer; the [staff internals page](../4-staff/container-runtime-internals.md) shows how to tell.

## Steal time: the cost of sharing

The host's CPUs are shared among many guests. If your vCPU is ready to run but the host is busy with someone else's, the lost time shows up in your guest as **steal**, the `st` column of `vmstat` (the [vmstat man page](https://man7.org/linux/man-pages/man8/vmstat.8.html) calls it "time stolen from a virtual machine").

```text
$ vmstat 1 3
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 3  0      0 2443788 613800 6894908    0    0 11093 31157 13031   25  6  4 88  1  1  0
 6  0      0 2299044 613884 6990412    0    0 83488     4 47544 91419 14  7 77  2  0  0
 5  0      0 1656912 614012 7447692    0    0 457340     0 23635 44543 35 12 42 11  0  0
```

Read it left to right. `r` is how many processes want a CPU (compare with the 8 cores: 3 to 6 is fine). `si`/`so` are swap in and out (zero, healthy). `us`, `sy`, `id`, `wa`, `st` are percentages of CPU time: user code, kernel, idle, waiting for disk I/O, and stolen. The first line of `vmstat` is an average since boot, so ignore it. In the third row the machine was reading from disk (`bi` 457,340 blocks per second) and `wa` rose to 11%.

Here `st` is 0 to 1. A steady 5-10% or more means you're sharing a busy host. Tuning inside the guest won't help; the fixes are a different instance type or host, or fewer noisy neighbours. On burstable instance types, high steal can also mean the instance has used up its CPU credits and is being held to its baseline ([burstable instances](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances.html)), which is a billing setting and not a bug.

## Don't trust what a VM tells you about hardware

```text
$ cat /sys/block/vda/queue/rotational
1
```

This virtual disk claims to be a spinning disk. I can't see what storage the provider uses underneath, but virtual devices report whatever the hypervisor configures, and this one reports `1`. Tools that choose behaviour from this flag, such as I/O schedulers and some database auto-tuning, can pick the wrong settings. The same goes for `lscpu` cache sizes and core counts: they tell you what you've been given access to, not what's underneath. Measure instead of assuming.

## Exercises

1. Run `lscpu`, `free -h`, `lsblk`, `nproc` and `vmstat 1 5` on a machine you have. Write down: how many vCPUs, how much memory, whether it's a VM, and how much CPU is idle.

   <details>
   <summary>Solution</summary>

   The VM check is the `Hypervisor vendor` line in `lscpu`, or the `hypervisor` flag in `/proc/cpuinfo`, or `systemd-detect-virt` where it exists. Idle is the `id` column of `vmstat`, ignoring the first line. If you run these inside a container instead of a VM, `lscpu` and `free` usually show the host's numbers, not the container's limit. Look at the cgroup files for that.

   </details>

2. Your service is slow and `top` shows 30% idle, 0% `wa`, but 20% `st`. Is adding more vCPUs the right fix? What do you try?

   <details>
   <summary>Solution</summary>

   No. A fifth of the CPU time is being taken by the hypervisor, so the machine is waiting for the host, and more vCPUs on the same busy host won't help much. Check whether the instance is burstable and out of credits, then try a different instance type, a dedicated or less crowded host, or moving to another availability zone. Confirm with a before-and-after `vmstat` that `st` falls.

   </details>

3. Run the two `dd` commands from this page on your machine. How much slower is the `dsync` version, and what does the ratio tell you about the storage?

   <details>
   <summary>Solution</summary>

   The ratio varies widely between local flash, network-attached cloud disks and spinning disks, so measure yours. The `dsync` figure is roughly the number of durable writes per second the disk allows, times 4 KiB. A database doing one `fsync` per transaction can't commit faster than that rate unless it batches commits.

   </details>

4. `free -h` shows 200 MiB free and 6 GiB in `buff/cache`. A colleague says the machine is out of memory. Who's right, and what would change your mind?

   <details>
   <summary>Solution</summary>

   Probably not out of memory: page cache is reclaimable. Look at `available`, and at swap activity (`si`/`so` in `vmstat`) and OOM kills in `dmesg` or the journal. If `available` is small, `so` is non-zero and processes are being killed, then it's real.

   </details>

5. A container reports `nproc` as 64, but the pod has a CPU limit of 2. Why can that hurt, and where do you find the real limit?

   <details>
   <summary>Solution</summary>

   The program may start 64 worker threads from `nproc`, then be throttled because the cgroup only allows two CPUs' worth of time per period. The limit is in the cgroup file `cpu.max` (cgroup v2) or in the pod spec, and the damage shows in `cpu.stat` as growing `nr_throttled`. Many runtimes now read the cgroup limit, but check yours instead of assuming. The [staff Linux page](../4-staff/linux-internals.md) covers the throttling maths.

   </details>

## Self-check questions

1. How can you tell from a shell whether you're inside a virtual machine? `easy`

   <details>
   <summary>Answer</summary>

   Look for the `hypervisor` flag in `/proc/cpuinfo`, `Hypervisor vendor` in `lscpu`, or run `systemd-detect-virt`. Virtio disk names (`vda`) and network devices are another hint. None of this is proof of what the provider runs underneath.

   </details>

2. What's the difference between a VM and a container? `easy`

   <details>
   <summary>Answer</summary>

   A VM has its own kernel on virtual hardware provided by a hypervisor. A container is a set of ordinary processes isolated by namespaces and limited by cgroups, sharing the host's kernel. VMs isolate more strongly and cost more to start; containers are lighter and share fate with the host kernel.

   </details>

3. What is steal time, and what do you do about it? `medium`

   <details>
   <summary>Answer</summary>

   CPU time your vCPU was ready to use but the host gave to something else, shown as `st` in `vmstat` or `top`. Sustained steal means contention on the host or exhausted burst credits. Changing the application doesn't help: change the instance type, host or zone, and confirm that steal drops.

   </details>

4. Why can a database be much slower with `fsync` on, and what do databases do to cope? `medium`

   <details>
   <summary>Answer</summary>

   Without `fsync` writes land in the page cache and return at memory speed; with it each commit waits for the storage device to confirm the write. To cope, databases batch many transactions into one flush (group commit), write sequentially to a log, and run on storage with low flush latency.

   </details>

5. `lscpu` shows a 320 MiB L3 cache inside your VM. Should you size your application's cache using it? `hard`

   <details>
   <summary>Answer</summary>

   No. In a VM, that's the host chip's cache, shared with other guests, and you can't count on any of it. Size from measurements of your own workload on that instance type, and re-measure when the instance type changes.

   </details>

## Checkpoint: you can now

- Name the four resources and say which command shows saturation in each.
- Read `lscpu`, `free`, `lsblk` and `vmstat` output, including `available` memory, `wa` and `st`.
- Say what a hypervisor and a vCPU are, and how a VM differs from a container.
- Explain steal time and what to do about it.
- Explain why the hardware a VM reports isn't always the hardware it gets.

**Next:** go back to the [Linux track](../../tracks/linux.md). The staff-level [virtualisation and hardware section](../4-staff/linux-internals.md#virtualisation-and-the-hardware-underneath) is waiting at step 10.
