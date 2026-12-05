# Linux: the first 60 seconds

Based on Brendan Gregg's [60-second checklist](https://netflixtechblog.com/linux-performance-analysis-in-60-000-milliseconds-accc10403c55) and [USE method](https://www.brendangregg.com/USEmethod/use-linux.html). Say what you're looking for before you run each one.

| Command | Look for |
|---|---|
| `uptime` | load average trend (1/5/15 min) vs `nproc` |
| `dmesg -T \| tail` | OOM kills, disk/NIC errors, hung tasks, TCP drops |
| `vmstat 1` | `r` (run queue), `b` (blocked), `si`/`so` (swapping), `us`/`sy`/`wa`/`st` |
| `mpstat -P ALL 1` | one hot core vs all busy |
| `pidstat 1` | which process is using CPU |
| `iostat -xz 1` | `%util`, `await`, queue size per device |
| `free -m` | `available`, swap use |
| `sar -n DEV 1` | network throughput vs NIC capacity |
| `sar -n TCP,ETCP 1` | connection rate, retransmits |
| `top` | sanity check of all of the above |

Then, depending on what you saw:

| Suspect | Next |
|---|---|
| a process | `strace -p`, `lsof -p`, `/proc/<pid>/status`, `/proc/<pid>/limits` |
| disk space | `df -h`, `df -i`, `du -xh --max-depth=1`, `lsof +L1` |
| network | `ss -s`, `ss -tanp`, `ip -s link`, `tcpdump`, `mtr` |
| DNS | `getent hosts`, `dig`, `/etc/resolv.conf` |
| service | `systemctl status`, `journalctl -u <unit> --since "10 min ago"` |
| kernel waits | `cat /proc/<pid>/stack`, `/proc/pressure/{cpu,memory,io}` |

## Decision shortcuts

- High load, low CPU → I/O or D-state tasks (`vmstat` `b` and `wa`).
- High `st` → steal: noisy neighbour or throttled VM.
- `df` full, `du` not → deleted-but-open file, or files under a mount point.
- Exit 137 → SIGKILL, usually OOM.
- Refused → nothing listening or reject rule. Timeout → drop or routing.
- Host looks fine → move outward to dependencies.
