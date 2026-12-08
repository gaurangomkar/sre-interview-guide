# Branching troubleshooting walk-throughs

Five simulated incidents, run the way Google's troubleshooting round is reported to work: a vague report, then you ask for things and the interviewer gives you output. At each step you choose what to do next, and the folded answers say what happens if you do.

A Dec 2025 SWE III (SRE) candidate in EMEA described the round as "a real incident simulation": a vague post-deploy outage in a shared doc, the interviewer giving expected command output instead of a live machine, and a "why are you checking that next?" every time a hypothesis was ruled out ([toptechtransition](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)). The 2015 description of Systems Engineering at Google puts the same skill in three steps: break the problem into smaller parts, test your assumptions about each, and keep going until you reach the root cause ([Hixson and Beyer, ;login: June 2015](https://www.usenix.org/publications/login/june15/hixson)).

For more scenarios in the older, linear format, see the [scenario bank](../troubleshooting-scenarios.md) and the [Kubernetes scenarios](../kubernetes-scenarios.md). The method is in [rounds/linux-troubleshooting.md](../rounds/linux-troubleshooting.md).

## How to use this page

**On your own.** Read the step, decide what you'd do and why, and say it out loud. Then open the option you picked, and only that one. If it was a wrong turn, go back and pick again. Count your wrong turns.

**With a partner.** The partner reads the page and plays the system. You don't see it. The partner gives you the output in each step only when you ask for something that would produce it, and answers "nothing unusual" for anything not on the page.

**Scoring.** After each scenario, fill in the rubric at the bottom. Two wrong turns in a row without saying what you learned is the pattern that fails people.

## The loop to follow

```mermaid
flowchart TD
    A["Report comes in"] --> B["Scope: who, what, since when,<br>what changed?"]
    B --> C{"Users hurting now?"}
    C -->|yes| D["Mitigate first:<br>roll back, drain, fail over"]
    C -->|no| E["Form a hypothesis"]
    D --> E
    E --> F["Pick the check that<br>best splits the possibilities"]
    F --> G{"Result"}
    G -->|"rules it out"| H["Say what it ruled out"] --> E
    G -->|"confirms it"| I["Fix, verify with a<br>specific check"]
    I --> J["Prevent: alert, guardrail, test.<br>Tell people."]
```

---

## Scenario 1: errors and timeouts after a deploy

**Opening line (read out):** "The checkout service started returning errors and timing out about ten minutes ago. What do you do?"

### Step 1: what do you ask first?

<details>
<summary>Answer</summary>

Good questions, and the answers the interviewer gives:

| You ask | They say |
|---|---|
| How bad? Which users? | About 12% of checkout requests fail, all regions. Normally 0.1%. |
| What do the errors look like? | Mostly HTTP 503 after exactly 5 seconds. |
| Since when, exactly? | 14:05. |
| What changed? | Release v2.31 finished rolling out to all 40 servers at 14:02. |
| What does the service depend on? | An orders database (PostgreSQL) and a payments API. |
| Is latency up for the requests that succeed? | p50 is fine at 80 ms; p99 is 5 s, which is the timeout. |

"Exactly 5 seconds" is a timeout firing somewhere. "Three minutes after a release" is the strongest clue you'll get.

</details>

### Step 2: what now?

Choose one:

<details>
<summary>A. Roll back to v2.30 now, then investigate</summary>

**Best choice.** 12% of checkouts are failing, and the start time lines up with a release. Rolling back is safe, quick and reversible. You don't need to know the cause to do it. Say so: "I'll roll back first, because it's the fastest way to stop the bleeding, and keep v2.31 on one canary server so we can still debug it."

The interviewer says: rollback finished at 14:16; errors are back to 0.1%. "Now find out why, because the team needs to ship v2.31." Go to step 3.

</details>

<details>
<summary>B. Check the database's CPU and slow-query log</summary>

Reasonable, but not first. The database dashboard shows CPU at 15% and no slow queries. You've spent three minutes while 12% of checkouts kept failing. The interviewer asks: "Customers are still affected. Anything you'd do in the meantime?" Go back and pick again.

</details>

<details>
<summary>C. Restart all 40 servers</summary>

Wrong turn. The errors come back within a minute of the restart; the new version is still running. You've caused a brief full outage too. Restarting only helps when the problem is state that builds up over time, and nothing so far points to that.

</details>

### Step 3: you have one canary on v2.31. What do you look at?

<details>
<summary>Answer</summary>

The canary's application log, filtered to errors:

```text
2026-11-03T14:06:11Z ERROR checkout: timeout after 5000ms waiting for connection from pool "orders-db" (active=10, idle=0, waiting=187)
2026-11-03T14:06:11Z ERROR checkout: timeout after 5000ms waiting for connection from pool "orders-db" (active=10, idle=0, waiting=188)
```

So requests wait 5 seconds for a database connection and give up. The pool has 10 connections, all busy, with 187 requests queued behind them. The database isn't slow; the service can't get to it.

What would you check next? Think about it before opening the options.

</details>

### Step 4: why does the pool only have 10 connections?

<details>
<summary>A. Look at the startup log of the canary</summary>

**Best choice.** It shows:

```text
2026-11-03T14:01:58Z WARN  config: unknown key "db.pool.maxSize" (ignored)
2026-11-03T14:01:58Z INFO  orders-db: pool started (max_size=10)
```

And the release diff shows v2.31 upgraded the database client library. The new version renamed the setting to `db.pool.max_size` and defaults it to 10. The service's config still says `db.pool.maxSize: 50`, which is now ignored. Under load, 10 connections per server isn't enough.

Go to step 5.

</details>

<details>
<summary>B. Count connections on the database</summary>

Useful confirmation. `SELECT count(*) FROM pg_stat_activity WHERE usename = 'checkout';` returns 10 for the canary (and was about 2,000 across 40 servers before the rollback). It confirms the pool is smaller than before, but not why. Keep going.

</details>

<details>
<summary>C. Raise the database's max_connections</summary>

Wrong turn. The database was never refusing connections; the client was choosing not to open more. Changing the database affects every other service that uses it, for no gain.

</details>

### Step 5: fix and prevent

<details>
<summary>Answer</summary>

- **Fix:** rename the key in config, or set it explicitly with the new name, and roll v2.31 out again through a canary.
- **Verify:** on the canary, the startup log says `max_size=50`, the pool-wait metric stays near zero at peak, and the error rate matches the old version.
- **Prevent:**
  - Fail the service at startup on unknown config keys instead of warning.
  - Export pool size, active, idle and waiting as metrics, and alert on wait time.
  - Make the canary stage compare error rate against the old version under real traffic long enough to see it, and stop automatically.
- **Say:** the root cause is a renamed setting plus a changed default, not "someone forgot". The system let a bad config through without complaint.

</details>

---

## Scenario 2: you can't SSH to a machine

**Opening line:** "You can't SSH to `web-17`. Other machines are fine. What do you do?"

A 2026 summary of reported Google SRE questions included "You can't SSH into a remote machine. What do you do?" and "A system is running out of PIDs. How would you detect it and stop it?". The original post can no longer be opened, so treat those as unverified. This scenario combines the two.

### Step 1: what's the first thing you want to know?

<details>
<summary>Answer</summary>

What exactly happens when you try. The failure mode tells you which layer to look at:

| What you see | Likely layer |
|---|---|
| `No route to host`, or a timeout with no response | network, firewall, the host is down |
| `Connection refused` | the host is up but nothing listens on port 22 |
| Connects, then closes before any login prompt | sshd accepted the connection but couldn't handle it |
| `Permission denied (publickey)` | authentication |
| Logs in, then hangs or closes | the shell, PAM, the home directory, the session |

The interviewer gives you `ssh -v web-17`:

```text
debug1: Connecting to web-17 [10.2.3.17] port 22.
debug1: Connection established.
debug1: Local version string SSH-2.0-OpenSSH_9.6
kex_exchange_identification: Connection closed by remote host
Connection closed by 10.2.3.17 port 22
```

TCP connected, so the network and the listener are fine. sshd closed the connection before it even sent its version string.

</details>

### Step 2: what next?

<details>
<summary>A. Check whether it's a firewall</summary>

Wrong turn. A firewall would drop or reject the SYN; the connection was established. Say what the output already ruled out, then pick again.

</details>

<details>
<summary>B. Get on the machine another way and read sshd's log</summary>

**Best choice.** You have a serial console. The journal for sshd shows:

```text
Nov 03 14:22:07 web-17 sshd[812]: error: fork: Resource temporarily unavailable
Nov 03 14:22:09 web-17 sshd[812]: error: fork: Resource temporarily unavailable
```

sshd forks a child for each new connection, and the fork is failing with `EAGAIN`. Go to step 3.

</details>

<details>
<summary>C. Reboot it from the cloud console</summary>

It would probably bring SSH back, and you'd lose all evidence of the cause, which would come back. Reasonable as a last resort if the machine is serving traffic badly and you can't get on it, but you can: there's a console. Pick again.

</details>

### Step 3: `fork` returns EAGAIN. What are the possible causes?

<details>
<summary>Answer</summary>

`fork()` fails with `EAGAIN` when a limit on processes or threads is hit, or (more rarely) when the kernel can't get memory for the new task. Candidates, cheapest to check first:

- System-wide PID limit: `/proc/sys/kernel/pid_max` versus the number of tasks in use. Threads count; every thread takes a PID.
- `kernel.threads-max`.
- A cgroup's `pids.max` (systemd `TasksMax=` for a service, or a container's limit). This one usually takes down only that service, not sshd.
- `RLIMIT_NPROC` for the user (`ulimit -u`).
- Memory: check `free` and `dmesg` for allocation failures.

On the console, some commands fail too:

```text
$ ps -eLf | wc -l
-bash: fork: retry: Resource temporarily unavailable
```

Tip: shell builtins like `echo`, `read`, `kill` and `ulimit` don't fork. Retry a few times, or use an already-open root shell.

After a few retries:

```text
$ cat /proc/sys/kernel/pid_max
32768
$ ls -d /proc/[0-9]*/task/* | wc -l
32741
```

32,741 tasks out of 32,768. The machine has run out of PIDs.

</details>

### Step 4: what's using them?

<details>
<summary>Answer</summary>

```text
$ ps -eo pid,user,nlwp,etime,comm --sort=-nlwp | head -4
    PID USER      NLWP     ELAPSED COMMAND
   2231 reports  31502  6-02:11:40 java
    655 root        18 41-03:12:09 containerd
    812 root         1 41-03:12:10 sshd
```

One Java process has 31,502 threads. That's the leak. `NLWP` is the number of threads.

</details>

### Step 5: mitigate

<details>
<summary>A. kill -9 2231</summary>

It works, but think first: is this process serving anything important? If the answer is "it's the nightly report generator", fine. The PIDs come back immediately and SSH works. Take a thread dump first if you can (`jstack` needs to fork, so it may not work; `kill -3 2231` asks the JVM to print a thread dump to its stdout without forking anything).

</details>

<details>
<summary>B. Raise pid_max to 4194304</summary>

Buys time without killing anything, and it's a legitimate first move if the process is important: `echo 4194304 > /proc/sys/kernel/pid_max` (`echo` is a builtin, so it works). But the leak keeps going. You've moved the wall, not removed it. Then do A in a controlled way, or restart the service.

</details>

### Step 6: prevent

<details>
<summary>Answer</summary>

- Put a cap on the service: `TasksMax=` in its systemd unit (or `pids.max` for a container). Then the leak kills only that service, not SSH and everything else.
- Alert on threads per process and on the host's task count as a fraction of `pid_max`.
- Fix the code. A thread dump showed a new thread pool created per report request and never shut down.
- Check the rest of the fleet: this host had the old kernel default of 32,768. Most current systemd-based distributions raise it much higher at boot.
- The general lesson for the interviewer: shared limits (PIDs, file descriptors, ports, conntrack entries) let one bad process break unrelated ones.

</details>

---

## Scenario 3: latency is high, but CPU and memory look fine

**Opening line:** "An internal API's p99 latency went from 40 ms to over a second at about 09:30. p50 is fine. Where do you start?"

### Step 1: questions

<details>
<summary>Answer</summary>

| You ask | They say |
|---|---|
| All clients or some? | All clients, all endpoints. |
| Any change? | No deploys. Traffic went up about 3× at 09:30 for a marketing campaign. |
| What does the latency distribution look like? | Most requests take 40 ms. A small group takes just over 1 s, and a smaller group just over 3 s. |
| Server CPU and memory? | CPU 35%, memory fine. |

The distribution is the clue. Latency clustered at about 1 s and about 3 s, rather than spread out, is a retransmission timer. On Linux the initial SYN retransmission timeout is 1 second, and it doubles: a SYN lost once costs 1 s, lost twice costs 1 + 2 = 3 s.

</details>

### Step 2: how do you test the "lost SYNs" idea?

<details>
<summary>A. Look at TCP counters on the server</summary>

**Good choice.** Run `nstat -az` twice, a few seconds apart, and compare. Listen-queue overflows are zero. That rules out a full accept queue. But the server's kernel log has something:

```text
$ dmesg -T | tail -3
[Tue Nov  3 09:31:02 2026] nf_conntrack: nf_conntrack: table full, dropping packet
[Tue Nov  3 09:31:02 2026] nf_conntrack: nf_conntrack: table full, dropping packet
[Tue Nov  3 09:31:07 2026] nf_conntrack: nf_conntrack: table full, dropping packet
```

Go to step 3.

</details>

<details>
<summary>B. Capture packets on the client</summary>

Also good. `tcpdump -nn 'tcp[tcpflags] & tcp-syn != 0' and host api-1` shows some SYNs repeated exactly 1 s later, and some repeated again 2 s after that, with no SYN-ACK in between. The packets leave the client and get no answer. So they're being dropped on the way to the server or on it. Next: check the server. (Pick A.)

</details>

<details>
<summary>C. Add more servers</summary>

It might help by accident, because each server then tracks fewer connections. But you don't know why, so you can't say it's fixed. Pick again.

</details>

### Step 3: confirm and mitigate

<details>
<summary>Answer</summary>

```text
$ sysctl net.netfilter.nf_conntrack_count net.netfilter.nf_conntrack_max
net.netfilter.nf_conntrack_count = 262144
net.netfilter.nf_conntrack_max = 262144
```

The connection-tracking table is full. The server's firewall uses conntrack, so every connection gets an entry, and closed connections stay in it for a while (in `TIME_WAIT`, two minutes by default). The campaign tripled traffic, and clients open a new connection per request, so the table filled. New SYNs that can't get an entry are dropped.

Mitigate: raise the limit now. Each entry is a few hundred bytes of kernel memory, so 1 million entries is a few hundred MB.

```bash
sysctl -w net.netfilter.nf_conntrack_max=1048576
```

Verify: `dmesg` stops logging drops, and the 1 s and 3 s groups disappear from the latency distribution.

</details>

### Step 4: prevent

<details>
<summary>Answer</summary>

- Clients should reuse connections (keep-alive, pooling, HTTP/2). One connection per request is the real cause.
- Alert on `nf_conntrack_count / nf_conntrack_max` above 80%.
- If the firewall doesn't need to track this traffic, exempt it (a `notrack` rule for the service port).
- Lower `nf_conntrack_tcp_timeout_time_wait` if the table is full of `TIME_WAIT` entries.
- Remember for later: latency bunched at 1 s and 3 s almost always means lost SYNs.

</details>

---

## Scenario 4: users see stale data

**Opening line:** "Users say that after they change their display name, the profile page sometimes still shows the old name for several minutes. Sometimes it flips between old and new on refresh."

A Sep 2025 Google SRE candidate reported a question about data inconsistency in a distributed database, with an answer covering replication lag, leader election, clock skew and network partitions ([PracHub](https://prachub.com/interview-experiences/google-sre-interview-experience-coding-networking-and-a-distributed-rate-limiter)).

### Step 1: list the hypotheses

Before you ask for anything, list what could cause "flips between old and new on refresh". Then open.

<details>
<summary>Answer</summary>

- **Reads go to replicas, and one is behind.** Different refreshes hit different replicas, so you see different answers. "Flips" points strongly here.
- **A cache** with a long TTL that isn't invalidated on write. That would show old data consistently, not flipping, unless there are several cache nodes with different contents.
- **Clock skew** with last-writer-wins conflict resolution: a write from a node with a slow clock looks older and loses.
- **A failover** that lost recent writes or left two primaries (split brain).
- **The client** caching the page.

The interviewer: "The app writes to a PostgreSQL primary and reads from three streaming replicas behind a load balancer. There's no cache."

</details>

### Step 2: which do you check first?

<details>
<summary>A. Replication lag on each replica</summary>

**Best choice**, because it's the most likely and the quickest to check.

```text
replica-1: replay lag 0.3 s
replica-2: replay lag 0.2 s
replica-3: replay lag 241 s and growing
```

(Measured on each replica with `SELECT now() - pg_last_xact_replay_timestamp();`. On a quiet database this number grows even when nothing is wrong, because there's nothing to replay. Here writes are constant, so it's meaningful.)

One replica is four minutes behind. A third of reads go to it. Go to step 3.

</details>

<details>
<summary>B. Clock skew between database hosts</summary>

Fair hypothesis, but PostgreSQL streaming replication doesn't resolve conflicts by timestamp: replicas apply the primary's log in order. `chronyc tracking` on all four hosts shows offsets under 1 ms anyway. Ruled out. Say so and pick again.

</details>

<details>
<summary>C. Check for a recent failover</summary>

The primary has been up for 40 days and there was no failover. Ruled out. Pick again.

</details>

### Step 3: why is replica-3 behind?

<details>
<summary>Answer</summary>

On replica-3:

```text
=> SELECT pid, now() - query_start AS runtime, left(query, 50)
   FROM pg_stat_activity WHERE state = 'active' ORDER BY runtime DESC LIMIT 1;
  pid  | runtime  | left
-------+----------+--------------------------------------------------
 48211 | 00:04:12 | SELECT user_id, count(*) FROM events JOIN users
```

An analytics query has been running on replica-3 for four minutes. A long query on a hot standby can conflict with changes the replica needs to apply (for example, the primary vacuumed rows the query still needs). PostgreSQL then pauses replay so the query can finish, for up to `max_standby_streaming_delay`. This replica has it set to `-1`, which means wait forever.

</details>

### Step 4: mitigate and fix

<details>
<summary>Answer</summary>

- **Mitigate now:** take replica-3 out of the read pool. Stale reads stop immediately. Then cancel the query (`SELECT pg_cancel_backend(48211);`), and replay catches up.
- **Fix:**
  - The load balancer should remove replicas whose lag exceeds a threshold (say 5 seconds) automatically.
  - Analytics queries go to a separate replica that isn't in the user-facing pool.
  - Set `max_standby_streaming_delay` to something finite on user-facing replicas.
- **Read-your-writes:** a user who just changed their own name should read from the primary, or from a replica that has reached the write's log position, for a short time afterwards.
- **What the interviewer listens for:** that you separated "is data lost?" (no) from "is data visible?" (not everywhere yet), and that the fix is in routing, not in "make the replica faster".

</details>

---

## Scenario 5: intermittent 502s from the load balancer

**Opening line:** "Since the backend team moved their service to a new framework yesterday, about 0.5% of requests through the load balancer get a 502. They can't reproduce it."

A "troubleshooting a 502" round is listed among the 2024 reports on the [Google company page](../../companies/google.md). I couldn't re-check that report, but 502s from a proxy are a staple of these rounds anyway.

### Step 1: what do you ask?

<details>
<summary>Answer</summary>

| You ask | They say |
|---|---|
| Which requests? | Spread across all endpoints, mostly at quiet times of day. |
| What does the load balancer log say? | `upstream prematurely closed connection while reading response header from upstream` |
| What's the load balancer? | nginx, with upstream keep-alive turned on. |
| What did the new framework change? | It's a Node.js service now. |

"Mostly at quiet times" is odd: overload would be worse at busy times. It points at something that happens to idle connections.

</details>

### Step 2: hypothesis

<details>
<summary>Answer</summary>

The load balancer keeps idle connections to backends open to reuse them. If the backend closes an idle connection at the same moment the load balancer sends a new request on it, the request hits a closed socket and the load balancer returns 502.

That needs the backend's idle timeout to be shorter than the load balancer's. Check both:

- nginx `keepalive_timeout` in the upstream block isn't set, so it's the default, 60 seconds ([nginx docs](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#keepalive_timeout)).
- Node.js `server.keepAliveTimeout` defaults to 5 seconds ([Node.js docs](https://nodejs.org/api/http.html#serverkeepalivetimeout)).

So the backend closes idle connections after 5 seconds, and the load balancer will reuse them for up to 60. Quiet times have more connections sitting idle for about 5 seconds, which is why it's worse then.

</details>

### Step 3: how would you prove it?

<details>
<summary>Answer</summary>

Capture on the load balancer, for one backend:

```bash
tcpdump -i any -nn 'host 10.4.0.12 and port 8080 and (tcp[tcpflags] & (tcp-fin|tcp-rst) != 0)'
```

You see the backend send a FIN after exactly 5 seconds of idle, then within a millisecond the load balancer's next request on the same connection, then a RST from the backend. The timestamps of the 502s in the nginx log line up with those RSTs.

</details>

### Step 4: fix

<details>
<summary>Answer</summary>

- **The rule:** the side that's further from the client should keep idle connections open longer. Set the backend's keep-alive timeout above the load balancer's: `server.keepAliveTimeout = 65000` in Node.js (and `headersTimeout` a little higher than that), or set nginx's upstream `keepalive_timeout` to 4 seconds.
- **Defence in depth:** let the load balancer retry idempotent requests on another connection when the upstream connection fails before any response bytes arrive. nginx does this by default for `error` and `timeout` (`proxy_next_upstream`), but not for non-idempotent methods such as POST, which is correct.
- **Prevent:** a checklist for framework changes that includes timeouts at every hop, and a load-balancer 502 rate alert per backend pool.

</details>

---

## Score yourself

Fill this in after each scenario.

| | 1 | 3 | 5 |
|---|---|---|---|
| Scoping | asked nothing | asked some questions | asked who, what, since when and what changed before any command |
| Mitigation | never | after finding the cause | as soon as there was a safe option |
| Hypotheses | none stated | stated sometimes | stated before every check, and each check chosen to split them |
| Reading output | missed the clue | found it when prompted | found it unprompted (the 5 s timeout, the 1 s/3 s clusters, "quiet times") |
| Wrong turns | three or more, didn't learn from them | one or two | none, or one with a clear reason |
| Close | stopped at the cause | fix and verify | fix, verify, prevent, and who to tell |

Anything at 1: do the matching [lab](../../labs/README.md), then come back to the scenario a week later.

## Self-check

<details>
<summary>1. A client sees requests take either 40 ms, just over 1 s, or just over 3 s. What does that pattern suggest?</summary>

Lost SYNs: Linux retransmits a SYN after 1 s, then after 2 s more. Look for drops on the path or on the server: conntrack table full, a full SYN or accept queue, or a firewall.

</details>

<details>
<summary>2. sshd logs "fork: Resource temporarily unavailable". Name three limits to check.</summary>

`kernel.pid_max` against the number of tasks (threads count), `kernel.threads-max`, and the per-user `RLIMIT_NPROC`. If it's a service rather than sshd, also its cgroup `pids.max` (`TasksMax=` in systemd).

</details>

<details>
<summary>3. Why does "flips between old and new on refresh" point to replicas rather than a cache?</summary>

A single stale cache gives the same stale answer every time. Flipping means different requests are reaching different copies of the data, some current and some behind, as with load-balanced replicas where one lags.

</details>

<details>
<summary>4. Which side should have the longer keep-alive idle timeout, the load balancer or the backend?</summary>

The backend. If the backend closes first, the load balancer can send a request on a connection that's just been closed and get a reset, which becomes a 502.

</details>

<details>
<summary>5. Why roll back before you know the cause?</summary>

Because it's quick, reversible and stops the user impact, and the timing already points at the change. You can keep the new version on one canary to keep debugging it.

</details>

## Sources

- [toptechtransition: Google SRE interview, Dec 2025](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)
- [PracHub: Google SRE interview, Sep 2025](https://prachub.com/interview-experiences/google-sre-interview-experience-coding-networking-and-a-distributed-rate-limiter)
- [The Systems Engineering Side of Site Reliability Engineering, ;login: June 2015](https://www.usenix.org/publications/login/june15/hixson)
- [SRE book, chapter 12: Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/)
- [nginx upstream module](https://nginx.org/en/docs/http/ngx_http_upstream_module.html), [Node.js http server](https://nodejs.org/api/http.html#serverkeepalivetimeout)
- [PostgreSQL: hot standby](https://www.postgresql.org/docs/current/hot-standby.html)
