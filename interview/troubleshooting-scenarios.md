# Troubleshooting scenario bank

Seventeen scenarios drawn from candidate reports and common interview prompts. Practise them with a partner: one person plays the system and gives command output; the other drives. The partner should invent the root cause before starting and only reveal what's asked for.

Each scenario has:

- **Ask first:** scoping questions.
- **Path:** a reasonable order of checks.
- **Watch for:** a red herring or a common wrong turn.
- **Mitigate:** what you'd do to stop the bleeding.
- **Say:** a line to say out loud that shows method.

For the general method see [rounds/linux-troubleshooting.md](rounds/linux-troubleshooting.md). For commands see the [60-second checklist](cheatsheets/linux-60-seconds.md) and [Kubernetes first checks](cheatsheets/kubernetes-first-checks.md).

---

## 1. "The site is slow." You have SSH to one web host

- **Ask first:** All users or some? All pages or some? Since when? Any deploys or traffic changes? Is this host representative of the fleet?
- **Path:** `uptime` (load trend) → `dmesg -T | tail` (OOM, disk errors) → `vmstat 1` (run queue, swap, iowait) → `mpstat -P ALL 1` → `pidstat 1` → `iostat -xz 1` → `free -m` → `sar -n DEV,TCP,ETCP 1` → app and proxy logs for latency by endpoint.
- **Watch for:** a busy CPU might be normal for this host. Compare with a healthy host before blaming it.
- **Mitigate:** take the host out of the load balancer if it's the only bad one; roll back if it lines up with a deploy; scale out if it's load.
- **Say:** "Before I look at this box I want to know if it's representative. If every host is slow, the problem is probably shared: a dependency, the database, or traffic."

## 2. Checkout error rate jumped right after a deploy

- **Ask first:** Exactly when did errors start vs when the deploy finished? All regions? Which errors (5xx from the app, from the LB, timeouts)?
- **Path:** compare error rate by version (canary vs old), read the diff and config change, check new dependency calls, check logs for the new error.
- **Watch for:** a deploy that happened to coincide with a dependency failing. Check the dependency's own dashboards.
- **Mitigate:** roll back first. Investigate on the canary or in staging.
- **Say:** "The timing lines up with the deploy, so I'd roll back now and confirm the error rate drops. That also tells us whether the deploy was the cause."

## 3. Disk is 100% full but `du` doesn't add up

- **Ask first:** Which filesystem? Did usage jump or creep?
- **Path:** `df -h` and `df -i` (space vs inodes) → `du -xh --max-depth=1 /` → `lsof +L1` (deleted but still open files) → check for files hidden under a mount point (something wrote to `/data` before the volume was mounted) → reserved blocks for root.
- **Watch for:** deleting more files won't help if a process is holding a deleted log open.
- **Mitigate:** truncate the open file via `/proc/<pid>/fd/<n>` or restart the process; fix log rotation (`copytruncate` or a reload signal).
- **Say:** "`df` counts blocks in use; `du` walks filenames. If they disagree, something is using space without a name, usually a deleted file that's still open."

## 4. A process is stuck in D state

- **Ask first:** One process or many? What does it do (NFS, a block device, FUSE)?
- **Path:** `ps -eo pid,stat,wchan:32,cmd | awk '$2 ~ /D/'` → `cat /proc/<pid>/stack` (as root) → `dmesg` for I/O errors or hung task warnings → `iostat -xz 1` → check NFS server/mount health.
- **Watch for:** `kill -9` won't work. It's waiting in the kernel.
- **Mitigate:** fix the underlying I/O (bring back the NFS server, fail over the disk); otherwise reboot the host.
- **Say:** "D state means it's in an uninterruptible kernel wait, usually I/O. Signals queue up until it returns, so I need to find what it's waiting on."

## 5. High load average, low CPU (and the variants)

- **Ask first:** How many CPUs? What's the load trend?
- **Path:** `uptime` vs `nproc` → `vmstat 1`: high `b` (blocked) and `wa` points at I/O; high `r` with high `us` is real CPU demand; high `st` is steal (noisy neighbour or throttled VM); high `sy` is kernel time (syscalls, interrupts, lock contention).
- **Watch for:** load average counts D-state tasks on Linux, so high load isn't always CPU.
- **Mitigate:** depends on which: I/O (find the process with `pidstat -d` or `iotop`), CPU (scale or profile), steal (move host or resize).
- **Say:** "Load on Linux includes tasks waiting on I/O, so the next thing I want is the CPU split and the blocked count from vmstat."

## 6. One core at 100%, the others idle

- **Path:** `mpstat -P ALL 1` → `top -H -p <pid>` (which thread) → is it a single-threaded app, a lock, or interrupts pinned to one CPU (`/proc/interrupts`, `si` in top)?
- **Watch for:** average CPU across all cores looks fine and hides it.
- **Mitigate:** run more processes, fix the hot loop, spread network interrupts (RSS/RPS, irqbalance).
- **Say:** "Overall CPU looks fine because it's averaged. One saturated core means something single-threaded or interrupts on one CPU."

## 7. SSH refused or hanging; you have console access only

- **Ask first:** Refused or hangs? Just you or everyone? Any recent change to firewall, keys, sshd config?
- **Path:** from console: `systemctl status sshd`, `journalctl -u sshd`, `ss -tlnp | grep :22`, `df -h` (full disk can break logins), `free -m`, firewall rules, `/etc/hosts.allow|deny`, PAM, DNS (reverse lookups with `UseDNS yes` cause slow logins).
- **Watch for:** "hangs" after the password is often DNS or a full disk, not the network.
- **Mitigate:** restart sshd, fix config with `sshd -t`, free disk.
- **Say:** "Refused means nothing's listening or a firewall rejected it; a hang means packets are being dropped or something is slow after connect. They point in different directions."

Apple has asked a version of this with console access ([Blind](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp)).

## 8. Intermittent timeouts and TLS handshake failures

- **Ask first:** What percentage of requests? Which clients? One backend or all? Since a cert rotation or deploy?
- **Path:** `curl -v` and `curl -w` timings to see which phase is slow → `openssl s_client -connect host:443 -servername host` → check the cert chain and expiry on every backend (one backend with an old cert gives intermittent failures) → `ss -s`, `ulimit -n` and `/proc/<pid>/limits` (fd exhaustion) → packet loss with `mtr`.
- **Watch for:** "too many open files" shows up as connection failures, not as an obvious error, unless you read the app log.
- **Mitigate:** pull the bad backend; raise fd limits and fix the leak; roll back the cert.
- **Say:** "Intermittent usually means one of several backends is different. I'd test each backend directly instead of through the load balancer."

PayPal has asked about timeouts, TLS handshakes and fd limits (LinkedIn post by Divya N).

## 9. DNS works on the host but not for some clients (or the reverse)

- **Path:** `dig` vs `getent hosts` (different resolution paths) → `/etc/nsswitch.conf`, `/etc/hosts` → which resolver each client uses → TTLs and negative caching after a recent change → split-horizon DNS → in Kubernetes, `ndots` and search domains, CoreDNS health.
- **Watch for:** `dig` bypasses `/etc/hosts` and nsswitch, so it can "work" when the app doesn't.
- **Mitigate:** fix the record and wait out (or flush) caches; point clients at a healthy resolver.
- **Say:** "dig talks to DNS directly; applications usually go through libc and nsswitch. I'd test with getent to see what the app sees."

## 10. Thousands of TIME_WAIT or CLOSE_WAIT sockets

- **Path:** `ss -s`, `ss -tan state time-wait | wc -l`, `ss -tan state close-wait` → which side and which peer.
- **TIME_WAIT:** normal on the side that closes first. A problem when a client opens many short connections to one destination and runs out of ephemeral ports. Fix with connection reuse (keep-alive, pooling); widen `ip_local_port_range` as a stopgap.
- **CLOSE_WAIT:** the peer closed and your app didn't. It's an application bug (leaked connections). Find the code path that doesn't close.
- **Watch for:** reaching for `tcp_tw_recycle` (removed from Linux) or random sysctls before fixing reuse.
- **Say:** "TIME_WAIT is the kernel doing its job; CLOSE_WAIT is my application not doing its job."

## 11. CrashLoopBackOff, exit 137, failed liveness, Service with no endpoints

- **Path:** `kubectl get pods` → `describe pod` (Last State, reason, exit code, events) → `logs --previous` → exit 137 with `OOMKilled` means memory limit; 137 without it may be a liveness kill (SIGKILL after failed probes) → for no traffic: `kubectl get endpoints` and compare selector to pod labels; check readiness.
- **Watch for:** raising the memory limit without checking for a leak.
- **Mitigate:** roll back the deployment; temporarily relax the probe or raise the limit while you find the cause.
- **Say:** "137 is 128 plus 9, so something sent SIGKILL. Either the OOM killer or the kubelet after liveness failures. `describe` tells me which."

## 12. Node NotReady or MemoryPressure

- **NotReady first checks:** is kubelet running and posting status (`systemctl status kubelet`, `journalctl -u kubelet`)? Container runtime healthy? Node network to the API server? Certificate expiry?
- **MemoryPressure first checks:** which pods are using memory (`kubectl top pods --sort-by=memory` on that node), pods without limits, evictions in events.
- **DiskPressure:** image and log usage on the node, `crictl rmi --prune`, log rotation.
- **Mitigate:** cordon and drain the node; replace it if it's cloud-managed.
- **Say:** "NotReady means the control plane stopped hearing from the kubelet, so I start on the node. MemoryPressure means the kubelet is about to evict, so I find the pods using the memory."

## 13. Apache/Nginx returning 400s and 500s at the same time

- **Path:** separate them. Group errors by status, endpoint, client and backend from the access log (`awk '{print $9}' | sort | uniq -c`). Read the error log for each type. 400s often mean bad requests (a client bug, an oversized header, a broken proxy in front); 500s mean the app or the server config.
- **Watch for:** assuming one cause. LinkedIn's version reportedly had two separate faults ([Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm)).
- **Mitigate:** depends on each cause; fix the one hurting most users first.
- **Say:** "Two status classes usually means two problems. I'll split them and work on whichever affects more users."

## 14. "Everything on the host looks normal"

- **Path:** move outward: the app's own latency to its dependencies (database, cache, downstream APIs), connection pool saturation, DNS latency, the load balancer, network between zones, recent changes in a shared service.
- **Watch for:** staying on the host because it's the only thing you have access to. Say what you'd want to look at next.
- **Say:** "The host's resources are fine, so the time is being spent waiting on something else. I want latency broken down by dependency."

## 15. Payment success rate dropped

- **Ask first:** Drop from what to what, over how long? All payment methods, banks, regions, merchants? Declines (business) or errors (technical)?
- **Path:** split by acquirer/bank, method, region and error code. Is it us (our errors, our latency) or a downstream bank (their declines or timeouts)? Recent deploys or config? Retry behaviour: are we retrying in a way that doubles load or risks double charges?
- **Watch for:** treating declines as outages, or retrying non-idempotent calls.
- **Mitigate:** route around the failing acquirer if you can; roll back; communicate to merchants.
- **Say:** "First I want to know if it's one bank or all of them. One bank means routing around it; all of them means it's probably us."

Versions of this appear in PayPal (LinkedIn post by Divya N) and Razorpay ([LinkedIn post](https://www.linkedin.com/posts/sauravstwt_senior-sre-interview-at-razorpay-round-activity-7525460054876110849-15Qs)) reports.

## 16. Kafka consumer lag is growing

- **Path:** lag per partition (one hot partition or all?), consumer group membership and rebalances, consumer processing time and errors, downstream that the consumer writes to, partition count vs consumer count (extra consumers beyond partitions sit idle).
- **Watch for:** adding consumers when partitions are the limit, or when the real bottleneck is the database the consumer writes to.
- **Mitigate:** scale consumers up to the partition count; fix the slow downstream; temporarily skip or park poison messages to a dead-letter topic.
- **Say:** "If lag is on one partition it's a hot key or a stuck consumer; if it's on all of them, consumers can't keep up overall."

## 17. Three regions returning 500s, and dashboards are lagging

- **Path:** declare an incident and assign roles. Use whatever works (logs, synthetic checks, status of shared dependencies) while dashboards are behind. What do the three regions share: a global config push, a shared dependency, auth, DNS, a deploy?
- **Watch for:** waiting for perfect data before mitigating.
- **Mitigate:** roll back the most recent global change; fail over if one region is healthy; post comms on a schedule.
- **Say:** "Three regions at once means something global. I'd look for the most recent global change and roll it back while someone else works on getting the dashboards back."

A version of this is described for an Uber on-call round in a [Primly post](https://primly.io/c/uber/thread/primly-human-uber-sre-loop-breakdown-0) whose author can't be identified; see the [Uber page](../companies/uber.md).
