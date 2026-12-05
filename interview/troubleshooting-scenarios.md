# Troubleshooting scenario bank

Seventeen scenarios drawn from candidate reports and common interview prompts. Practise them with a partner: one person plays the system and gives command output; the other drives. The partner should invent the root cause before starting and only reveal what's asked for.

Each scenario has:

- **Ask first:** scoping questions.
- **Path:** a reasonable order of checks.
- **Watch for:** a red herring or a common wrong turn.
- **Mitigate:** what you'd do to stop the bleeding.
- **Say:** a line to say out loud that shows method.
- **Worked answer:** one example of how the scenario could play out, with a made-up root cause. It's folded so your partner can keep it hidden. Real interviews will pick a different cause, so practise the method, not the answer.

For the general method see [rounds/linux-troubleshooting.md](rounds/linux-troubleshooting.md). For commands see the [60-second checklist](cheatsheets/linux-60-seconds.md) and [Kubernetes first checks](cheatsheets/kubernetes-first-checks.md).

---

## 1. "The site is slow." You have SSH to one web host

- **Ask first:** All users or some? All pages or some? Since when? Any deploys or traffic changes? Is this host representative of the fleet?
- **Path:** `uptime` (load trend) → `dmesg -T | tail` (OOM, disk errors) → `vmstat 1` (run queue, swap, iowait) → `mpstat -P ALL 1` → `pidstat 1` → `iostat -xz 1` → `free -m` → `sar -n DEV,TCP,ETCP 1` → app and proxy logs for latency by endpoint.
- **Watch for:** a busy CPU might be normal for this host. Compare with a healthy host before blaming it.
- **Mitigate:** take the host out of the load balancer if it's the only bad one; roll back if it lines up with a deploy; scale out if it's load.
- **Say:** "Before I look at this box I want to know if it's representative. If every host is slow, the problem is probably shared: a dependency, the database, or traffic."

<details>
<summary>Worked answer</summary>

*Example root cause: the database, not this host.*

`uptime` shows load 3 on an 8-core box, steady. `vmstat 1`: low `r`, near-zero `wa`, no swap. `pidstat` shows the app using modest CPU. Nothing here is saturated. The app log shows p99 latency for `/search` went from 200 ms to 4 s at 14:05, and other endpoints are fine. A healthy host shows the same thing, so it's fleet-wide. Every slow request makes a database call; the database dashboard shows a query plan change after statistics were refreshed at 14:00.

Mitigation: kill the runaway queries, pin the old plan or roll back the stats change, and turn on the search feature flag's degraded mode. Follow-up: an alert on database query latency, and a plan-regression check before statistics jobs run in production.

What the interviewer is checking: that you didn't spend ten minutes tuning a host that wasn't the problem.

</details>

## 2. Checkout error rate jumped right after a deploy

- **Ask first:** Exactly when did errors start vs when the deploy finished? All regions? Which errors (5xx from the app, from the LB, timeouts)?
- **Path:** compare error rate by version (canary vs old), read the diff and config change, check new dependency calls, check logs for the new error.
- **Watch for:** a deploy that happened to coincide with a dependency failing. Check the dependency's own dashboards.
- **Mitigate:** roll back first. Investigate on the canary or in staging.
- **Say:** "The timing lines up with the deploy, so I'd roll back now and confirm the error rate drops. That also tells us whether the deploy was the cause."

<details>
<summary>Worked answer</summary>

*Example root cause: a new dependency without a timeout.*

Errors started at 10:42; the deploy finished at 10:40, canary first. The canary's error rate is 8% against 0.1% on the old version, so the deploy is implicated. Roll back now; errors drop within two minutes. Then on the canary in staging: the diff adds a call to a new fraud-scoring service with no client timeout. When that service is slow, checkout threads pile up and the load balancer returns 504s.

Follow-up: a default timeout in the shared HTTP client, a canary analysis step that would have halted at 8% errors, and a test that the fraud call fails open.

What they're checking: rollback before root cause, and that you compared the canary against the baseline rather than eyeballing a graph.

</details>

## 3. Disk is 100% full but `du` doesn't add up

- **Ask first:** Which filesystem? Did usage jump or creep?
- **Path:** `df -h` and `df -i` (space vs inodes) → `du -xh --max-depth=1 /` → `lsof +L1` (deleted but still open files) → check for files hidden under a mount point (something wrote to `/data` before the volume was mounted) → reserved blocks for root.
- **Watch for:** deleting more files won't help if a process is holding a deleted log open.
- **Mitigate:** truncate the open file via `/proc/<pid>/fd/<n>` or restart the process; fix log rotation (`copytruncate` or a reload signal).
- **Say:** "`df` counts blocks in use; `du` walks filenames. If they disagree, something is using space without a name, usually a deleted file that's still open."

<details>
<summary>Worked answer</summary>

*Example root cause: a deleted log held open.*

`df -h /var` 100%, `df -i` 12%, so it's blocks, not inodes. `du -xh --max-depth=1 /var` adds up to 40%. `lsof +L1` shows the app holding `/var/log/app/app.log.1 (deleted)` at 30 GB: logrotate renamed and deleted it, but the app was never told to reopen its log. `: > /proc/1234/fd/7` frees the space immediately, without a restart.

Follow-up: add `copytruncate` or a `postrotate` reload to the logrotate config, and alert at 80% disk with a growth-rate prediction. Practise this in [lab 02](../labs/02-disk-full-inodes/).

</details>

## 4. A process is stuck in D state

- **Ask first:** One process or many? What does it do (NFS, a block device, FUSE)?
- **Path:** `ps -eo pid,stat,wchan:32,cmd | awk '$2 ~ /D/'` → `cat /proc/<pid>/stack` (as root) → `dmesg` for I/O errors or hung task warnings → `iostat -xz 1` → check NFS server/mount health.
- **Watch for:** `kill -9` won't work. It's waiting in the kernel.
- **Mitigate:** fix the underlying I/O (bring back the NFS server, fail over the disk); otherwise reboot the host.
- **Say:** "D state means it's in an uninterruptible kernel wait, usually I/O. Signals queue up until it returns, so I need to find what it's waiting on."

<details>
<summary>Worked answer</summary>

*Example root cause: a hung NFS server.*

`ps` shows forty processes in `D` state, all with `wchan` in `nfs_*` or `rpc_wait_bit_killable`. `/proc/<pid>/stack` confirms they're waiting on NFS. `dmesg` has `nfs: server filer01 not responding, still trying`. The mount is `hard`, so processes wait forever rather than getting an error.

Mitigation: fix or fail over the NFS server, and the processes resume by themselves. If it can't come back, `kill -9` may clear some of them, because many NFS waits (like `rpc_wait_bit_killable`) are `TASK_KILLABLE` ([LWN](https://lwn.net/Articles/288056/)), but anything in a plain uninterruptible wait stays stuck. `umount -f` (or a lazy `umount -l`) can help; often the host needs a reboot. Follow-up: is a hard mount right for this workload? Add monitoring on NFS latency, and remove the NFS dependency from the request path if you can.

</details>

## 5. High load average, low CPU (and the variants)

- **Ask first:** How many CPUs? What's the load trend?
- **Path:** `uptime` vs `nproc` → `vmstat 1`: high `b` (blocked) and `wa` points at I/O; high `r` with high `us` is real CPU demand; high `st` is steal (noisy neighbour or throttled VM); high `sy` is kernel time (syscalls, interrupts, lock contention).
- **Watch for:** load average counts D-state tasks on Linux, so high load isn't always CPU.
- **Mitigate:** depends on which: I/O (find the process with `pidstat -d` or `iotop`), CPU (scale or profile), steal (move host or resize).
- **Say:** "Load on Linux includes tasks waiting on I/O, so the next thing I want is the CPU split and the blocked count from vmstat."

<details>
<summary>Worked answer</summary>

*Example root cause: I/O wait from a backup job.*

8 CPUs, load 24, but `top` shows CPUs 85% idle. `vmstat 1`: `b` column 15-20, `wa` 60%. `iostat -xz 1` shows `sda` at 100% `%util` with `await` of 400 ms. `iotop` points at a nightly backup that started at 02:00 and is reading the whole data disk.

Mitigation: `ionice -c3` the backup, or pause it. Follow-up: schedule it off-peak, rate-limit it, or take snapshots instead of copying the files.

Variant answers: high `st` means the hypervisor is taking time away (noisy neighbour or exhausted burst credits); high `sy` means kernel time (lots of small syscalls, softirqs or lock contention), so look at `perf top`.

</details>

## 6. One core at 100%, the others idle

- **Path:** `mpstat -P ALL 1` → `top -H -p <pid>` (which thread) → is it a single-threaded app, a lock, or interrupts pinned to one CPU (`/proc/interrupts`, `si` in top)?
- **Watch for:** average CPU across all cores looks fine and hides it.
- **Mitigate:** run more processes, fix the hot loop, spread network interrupts (RSS/RPS, irqbalance).
- **Say:** "Overall CPU looks fine because it's averaged. One saturated core means something single-threaded or interrupts on one CPU."

<details>
<summary>Worked answer</summary>

*Example root cause: network interrupts all on CPU 0.*

`mpstat -P ALL 1`: CPU0 at 100%, mostly `%soft`; the others idle. `/proc/interrupts` shows every queue of `eth0` landing on CPU0, and `irqbalance` isn't running. Throughput is capped and latency climbs at peak.

Mitigation: start irqbalance or set the IRQ affinity by hand, and enable RPS if the NIC has a single queue. If it had been `%usr` instead, `top -H -p <pid>` would have shown one hot thread: a single-threaded process, a global lock, or a busy loop, and the fix would be in the code or in running more processes.

</details>

## 7. SSH refused or hanging; you have console access only

- **Ask first:** Refused or hangs? Just you or everyone? Any recent change to firewall, keys, sshd config?
- **Path:** from console: `systemctl status sshd`, `journalctl -u sshd`, `ss -tlnp | grep :22`, `df -h` (full disk can break logins), `free -m`, firewall rules, `/etc/hosts.allow|deny`, PAM, DNS (reverse lookups with `UseDNS yes` cause slow logins).
- **Watch for:** "hangs" after the password is often DNS or a full disk, not the network.
- **Mitigate:** restart sshd, fix config with `sshd -t`, free disk.
- **Say:** "Refused means nothing's listening or a firewall rejected it; a hang means packets are being dropped or something is slow after connect. They point in different directions."

<details>
<summary>Worked answer</summary>

*Example root cause: a full root filesystem.*

SSH connects, takes the key, then hangs. From the console: sshd is running and listening on 22. `df -h /` is 100%. Login needs to write to `wtmp`/`lastlog` and PAM session modules can't, so they hang or fail. A runaway debug log filled the disk.

Mitigation: free space (truncate the log), confirm SSH works, then fix the logging level and add a disk alert. If it had been "connection refused", the next checks would have been `sshd -t` for a config error after a change, and the firewall.

</details>

Apple has asked a version of this with console access ([Blind](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp)).

## 8. Intermittent timeouts and TLS handshake failures

- **Ask first:** What percentage of requests? Which clients? One backend or all? Since a cert rotation or deploy?
- **Path:** `curl -v` and `curl -w` timings to see which phase is slow → `openssl s_client -connect host:443 -servername host` → check the cert chain and expiry on every backend (one backend with an old cert gives intermittent failures) → `ss -s`, `ulimit -n` and `/proc/<pid>/limits` (fd exhaustion) → packet loss with `mtr`.
- **Watch for:** "too many open files" shows up as connection failures, not as an obvious error, unless you read the app log.
- **Mitigate:** pull the bad backend; raise fd limits and fix the leak; roll back the cert.
- **Say:** "Intermittent usually means one of several backends is different. I'd test each backend directly instead of through the load balancer."

<details>
<summary>Worked answer</summary>

*Example root cause: one backend still serving an old certificate.*

About 1 in 6 requests fail. `curl -v` against the load balancer sometimes fails at the TLS step with "certificate has expired". Testing each of the six backends directly with `openssl s_client -connect 10.0.1.5:443 -servername api.example.com` shows five with the new cert and one with last year's: its nginx was never reloaded after the renewal.

Mitigation: take it out of the pool, reload nginx, put it back. Follow-up: monitor the served cert on every backend (not only through the load balancer), and make renewal include the reload. The timeout half of this scenario is often fd exhaustion: `/proc/<pid>/limits` shows 1024 open files and `ls /proc/<pid>/fd | wc -l` shows 1024, so new connections fail. [Lab 05](../labs/05-tls-cert-expiry/) covers the reload step.

</details>

PayPal has asked about timeouts, TLS handshakes and fd limits (LinkedIn post by Divya N).

## 9. DNS works on the host but not for some clients (or the reverse)

- **Path:** `dig` vs `getent hosts` (different resolution paths) → `/etc/nsswitch.conf`, `/etc/hosts` → which resolver each client uses → TTLs and negative caching after a recent change → split-horizon DNS → in Kubernetes, `ndots` and search domains, CoreDNS health.
- **Watch for:** `dig` bypasses `/etc/hosts` and nsswitch, so it can "work" when the app doesn't.
- **Mitigate:** fix the record and wait out (or flush) caches; point clients at a healthy resolver.
- **Say:** "dig talks to DNS directly; applications usually go through libc and nsswitch. I'd test with getent to see what the app sees."

<details>
<summary>Worked answer</summary>

*Example root cause: a stale `/etc/hosts` entry.*

`dig api.internal` returns the new address. The app still connects to the old one. `getent hosts api.internal` returns the old address, from an `/etc/hosts` line someone added during a migration. `nsswitch.conf` says `hosts: files dns`, so files win.

Mitigation: remove the line (and find whichever config management added it). In Kubernetes, the similar trap is `ndots:5`: a name like `api.partner.com` gets tried with every search domain first, which is slow and can hit a wildcard record. Use a trailing dot or lower `ndots`. [Lab 01](../labs/01-dns-failure/) has the CoreDNS side.

</details>

## 10. Thousands of TIME_WAIT or CLOSE_WAIT sockets

- **Path:** `ss -s`, `ss -tan state time-wait | wc -l`, `ss -tan state close-wait` → which side and which peer.
- **TIME_WAIT:** normal on the side that closes first. A problem when a client opens many short connections to one destination and runs out of ephemeral ports. Fix with connection reuse (keep-alive, pooling); widen `ip_local_port_range` as a stopgap.
- **CLOSE_WAIT:** the peer closed and your app didn't. It's an application bug (leaked connections). Find the code path that doesn't close.
- **Watch for:** reaching for `tcp_tw_recycle` (removed from Linux) or random sysctls before fixing reuse.
- **Say:** "TIME_WAIT is the kernel doing its job; CLOSE_WAIT is my application not doing its job."

<details>
<summary>Worked answer</summary>

*Example root cause: CLOSE_WAIT from a leaked HTTP client.*

`ss -s` shows 9,000 sockets in CLOSE_WAIT, all owned by the app process, all to the same downstream on port 443. The downstream closes idle connections after 60 seconds; the app never closes its side. The code creates a new HTTP client for each request and doesn't close the response body on the error path. File descriptors climb until "too many open files".

Mitigation: restart the app to buy time. Fix: one shared client with a connection pool, and always close response bodies. If it had been TIME_WAIT on the client side, the fix would be keep-alive and pooling, not sysctls.

</details>

## 11. CrashLoopBackOff, exit 137, failed liveness, Service with no endpoints

- **Path:** `kubectl get pods` → `describe pod` (Last State, reason, exit code, events) → `logs --previous` → exit 137 with `OOMKilled` means memory limit; 137 without it may be a liveness kill (SIGKILL after failed probes) → for no traffic: `kubectl get endpointslices -l kubernetes.io/service-name=<svc>` (plain `get endpoints` still works but is deprecated) and compare selector to pod labels; check readiness.
- **Watch for:** raising the memory limit without checking for a leak.
- **Mitigate:** roll back the deployment; temporarily relax the probe or raise the limit while you find the cause.
- **Say:** "137 is 128 plus 9, so something sent SIGKILL. Either the OOM killer or the kubelet after liveness failures. `describe` tells me which."

<details>
<summary>Worked answer</summary>

*Example root cause: a liveness probe that's too aggressive.*

`describe pod` shows exit 137 but `Reason: Error`, not OOMKilled. Events show `Liveness probe failed: timeout` every few minutes under load. The probe calls `/health`, which checks the database, and has a 1-second timeout. When the database is slow, every pod fails liveness at once and gets restarted, which makes things worse.

Mitigation: raise the probe timeout. Fix: liveness checks only that the process can respond; dependency checks belong in readiness, if anywhere. If the Service had no endpoints instead, compare `kubectl get svc -o yaml` selector to the pod labels. A one-character typo is common. [Lab 04](../labs/04-crashloopbackoff/) and [lab 03](../labs/03-memory-leak-oomkill/) are hands-on versions.

</details>

## 12. Node NotReady or MemoryPressure

- **NotReady first checks:** is kubelet running and posting status (`systemctl status kubelet`, `journalctl -u kubelet`)? Container runtime healthy? Node network to the API server? Certificate expiry?
- **MemoryPressure first checks:** which pods are using memory (`kubectl top pods --sort-by=memory` on that node), pods without limits, evictions in events.
- **DiskPressure:** image and log usage on the node, `crictl rmi --prune`, log rotation.
- **Mitigate:** cordon and drain the node; replace it if it's cloud-managed.
- **Say:** "NotReady means the control plane stopped hearing from the kubelet, so I start on the node. MemoryPressure means the kubelet is about to evict, so I find the pods using the memory."

<details>
<summary>Worked answer</summary>

*Example root cause: kubelet stopped by an expired client certificate.*

The node shows `NotReady` for 20 minutes; its pods are still running. On the node, `journalctl -u kubelet` shows `x509: certificate has expired or is not yet valid` talking to the API server. Client cert rotation was disabled in this cluster's config.

Mitigation: cordon and drain, renew the cert (or replace the node if it's managed), and turn on rotation. For MemoryPressure the story is usually a pod without limits on that node growing until the kubelet starts evicting: `kubectl describe node` shows the condition, and the events show which pods were evicted.

</details>

## 13. Apache/Nginx returning 400s and 500s at the same time

- **Path:** separate them. Group errors by status, endpoint, client and backend from the access log (`awk '{print $9}' | sort | uniq -c`). Read the error log for each type. 400s often mean bad requests (a client bug, an oversized header, a broken proxy in front); 500s mean the app or the server config.
- **Watch for:** assuming one cause. LinkedIn's version reportedly had two separate faults ([Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm)).
- **Mitigate:** depends on each cause; fix the one hurting most users first.
- **Say:** "Two status classes usually means two problems. I'll split them and work on whichever affects more users."

<details>
<summary>Worked answer</summary>

*Example root cause: two faults at once.*

Split the access log: the 400s all come from logged-in users of the web app, and nginx's error log says `client sent too long header line`. A frontend release started setting a large tracking cookie, and once it grows past nginx's `large_client_header_buffers` nginx answers `400 Request Header Or Cookie Too Large`. Separately, there are 502s on every endpoint at a low rate: the error log shows `upstream prematurely closed connection`, because the app's keep-alive timeout is shorter than nginx's, so nginx sometimes reuses a connection the app has just closed.

Fixes: shrink the cookie (raising the buffer is a stopgap), and make the app's keep-alive timeout longer than the proxy's idle timeout. Two classes of error, two causes.

</details>

## 14. "Everything on the host looks normal"

- **Path:** move outward: the app's own latency to its dependencies (database, cache, downstream APIs), connection pool saturation, DNS latency, the load balancer, network between zones, recent changes in a shared service.
- **Watch for:** staying on the host because it's the only thing you have access to. Say what you'd want to look at next.
- **Say:** "The host's resources are fine, so the time is being spent waiting on something else. I want latency broken down by dependency."

<details>
<summary>Worked answer</summary>

*Example root cause: connection pool exhaustion.*

CPU, memory, disk and network are all quiet, yet requests take 5 seconds. App metrics show the database connection pool is at its maximum of 20, with 200 requests waiting for a connection. The database itself is idle. A new report endpoint holds a connection while it calls a slow external API.

Mitigation: release the connection before the external call (or give the report its own pool), and raise the pool size temporarily. "Host looks normal" means the time is spent waiting. Find what it's waiting for.

</details>

## 15. Payment success rate dropped

- **Ask first:** Drop from what to what, over how long? All payment methods, banks, regions, merchants? Declines (business) or errors (technical)?
- **Path:** split by acquirer/bank, method, region and error code. Is it us (our errors, our latency) or a downstream bank (their declines or timeouts)? Recent deploys or config? Retry behaviour: are we retrying in a way that doubles load or risks double charges?
- **Watch for:** treating declines as outages, or retrying non-idempotent calls.
- **Mitigate:** route around the failing acquirer if you can; roll back; communicate to merchants.
- **Say:** "First I want to know if it's one bank or all of them. One bank means routing around it; all of them means it's probably us."

<details>
<summary>Worked answer</summary>

*Example root cause: one acquirer timing out.*

Success rate fell from 97% to 91% over 20 minutes. Splitting by acquirer: two are normal and one has gone from 2% to 30% failures, almost all timeouts rather than declines. Our latency to that acquirer went from 300 ms to 8 s. No deploy on our side. Their status page is green.

Mitigation: shift routing to the other acquirers for the card types they support, reduce timeouts to that acquirer so threads aren't held, and make sure retries reuse the same idempotency key so a timed-out charge that actually went through isn't charged twice. Tell support and affected merchants. Follow-up: per-acquirer success-rate alerting and automatic failover.

</details>

Versions of this appear in PayPal (LinkedIn post by Divya N) and Razorpay ([LinkedIn post](https://www.linkedin.com/posts/sauravstwt_senior-sre-interview-at-razorpay-round-activity-7525460054876110849-15Qs)) reports.

## 16. Kafka consumer lag is growing

- **Path:** lag per partition (one hot partition or all?), consumer group membership and rebalances, consumer processing time and errors, downstream that the consumer writes to, partition count vs consumer count (extra consumers beyond partitions sit idle).
- **Watch for:** adding consumers when partitions are the limit, or when the real bottleneck is the database the consumer writes to.
- **Mitigate:** scale consumers up to the partition count; fix the slow downstream; temporarily skip or park poison messages to a dead-letter topic.
- **Say:** "If lag is on one partition it's a hot key or a stuck consumer; if it's on all of them, consumers can't keep up overall."

<details>
<summary>Worked answer</summary>

*Example root cause: one hot partition.*

Lag is flat on 11 of 12 partitions and climbing on partition 7. That partition's consumer is healthy but slow: one merchant sending ten times its usual volume, and the producer keys by merchant ID. Adding consumers won't help, because one partition is consumed by one member of the group.

Mitigation: let the lag drain if the business can tolerate the delay; otherwise process that key's backlog separately. Fix: a better partition key (merchant ID plus a sub-key), or a separate topic for very large merchants. If lag had been growing on every partition, the next check would have been the database the consumers write to.

</details>

## 17. Three regions returning 500s, and dashboards are lagging

- **Path:** declare an incident and assign roles. Use whatever works (logs, synthetic checks, status of shared dependencies) while dashboards are behind. What do the three regions share: a global config push, a shared dependency, auth, DNS, a deploy?
- **Watch for:** waiting for perfect data before mitigating.
- **Mitigate:** roll back the most recent global change; fail over if one region is healthy; post comms on a schedule.
- **Say:** "Three regions at once means something global. I'd look for the most recent global change and roll it back while someone else works on getting the dashboards back."

<details>
<summary>Worked answer</summary>

*Example root cause: a global config push.*

Errors in all three regions began within the same minute. Dashboards are ten minutes behind because the metrics pipeline is overloaded by the error spike. Synthetic checks and the load balancer logs confirm about 40% 500s. The only global change in the last hour was a feature flag config push at 09:58. Roll it back and errors drop within three minutes. Then fix the config validation that let a malformed rule through, and stage config pushes by region.

On the way: name an incident commander, a communications lead and someone working on the dashboards, and post status updates every 15-30 minutes. The Cloudflare July 2019 outage is a real example of one global change hitting everything at once; see [postmortems to study](../path/3-advanced/postmortems-to-study.md).

</details>

A version of this is described for an Uber on-call round in a [Primly post](https://primly.io/c/uber/thread/primly-human-uber-sre-loop-breakdown-0) whose author can't be identified; see the [Uber page](../companies/uber.md).
