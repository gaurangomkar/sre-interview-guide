# Google SRE mock loop

A full Google-style loop to run with a friend or colleague: five 45-minute rounds, each with a minute-by-minute script, the facts to give when asked, what a strong candidate covers, and a scoring sheet. At the end, the interviewer writes feedback the way a hiring committee would read it.

**If you're the candidate, stop reading here.** The scripts only work if you haven't seen them. Send this page to your interviewer.

Rounds 1, 2 and 4 use problems that aren't worked anywhere else in the guide, and round 5's questions are the common ones, which a prepared candidate should expect. Round 3 is built on [lab 15](../../labs/15-fd-exhaustion/), which the [study plan](study-plan.md) has the candidate do on day 10; if they've done it, run the same round with [lab 16](../../labs/16-pid-exhaustion/) as the root cause instead, using real output from that lab. For a second mock, use the [general mock scripts](../mocks.md).

## Contents

- [Before you start](#before-you-start)
- [Round 1: Linux and networking internals](#round-1-linux-and-networking-internals)
- [Round 2: coding](#round-2-coding)
- [Round 3: troubleshooting](#round-3-troubleshooting)
- [Round 4: NALSD](#round-4-nalsd)
- [Round 5: Googleyness and leadership](#round-5-googleyness-and-leadership)
- [Write the feedback](#write-the-feedback)
- [Running it as a loop](#running-it-as-a-loop)

## Before you start

**For the interviewer:**

- Ask the candidate which track they're on. Round 2 has an SE and a SWE version.
- Use a shared plain-text doc, not an IDE. Google candidates often code in a doc ([companies/google.md](../../companies/google.md)).
- Read prompts as written. Answer only what you're asked. If they ask for `ss -s`, give them `ss -s`, not a summary.
- If they go quiet for more than 30 seconds, say "What are you thinking?" once.
- Keep time. At 40 minutes, stop the technical part and leave five minutes for their questions, as a real interviewer would.
- Take notes as you go: what they said, what they did, the numbers they used. You'll need them for the [feedback](#write-the-feedback).
- Score straight after each round, before you talk about it.

Each round's rubric uses the same scale: **1** is a clear miss, **3** is what you'd expect from someone who'd just about pass, **5** is what you'd want to point at as an example.

## Round 1: Linux and networking internals

**45 minutes.** This round tests whether the candidate knows what's happening below the commands. Keep asking "and then what happens?" until they reach the edge of what they know, then move on.

| Minute | Say | Strong answers cover |
|---|---|---|
| 0 | "On a Linux box you run `curl https://example.com/` and it prints the page. Walk me through everything that happens, from pressing Enter." | shell `fork` and `execve`; dynamic loading; the resolver; TCP connect; TLS; HTTP request and response; write to the terminal |
| 3 | "Go deeper on the name lookup. Where does the address come from?" | `getaddrinfo` in libc; `/etc/nsswitch.conf`; `/etc/hosts`; `/etc/resolv.conf`; UDP to the nameserver; recursion and caching; TTLs; A and AAAA in parallel |
| 8 | "The first nameserver in `resolv.conf` is down and silently drops packets. What does the user see?" | glibc waits its `timeout` (5 s by default) before trying the next server, on every lookup; musl asks all servers at once ([lab 17](../../labs/17-resolver-failure/)) |
| 12 | "Now the TCP connection. What happens on the wire and in the kernel?" | SYN, SYN-ACK, ACK; ephemeral port; the server's SYN queue and accept queue; `connect()` returns after the handshake; the server's `accept()` |
| 16 | "The server's accept queue is full. What does the client see?" | by default Linux drops the handshake's final ACK, and new SYNs while the queue stays full, so connections stall and retry: SYN retransmits at about 1 s, then 3 s; `ListenOverflows` and `ListenDrops` in `nstat`; `tcp_abort_on_overflow` sends a reset instead |
| 20 | "The response arrives. Take one packet from the NIC to `curl`'s `read()`." | DMA into a ring buffer; interrupt; NAPI polling in softirq; `sk_buff`; IP and TCP processing; socket receive queue; the process wakes from `read()`; copy to user space |
| 26 | "`curl` is killed with Ctrl-C halfway through. What happens to the connection?" | the terminal sends SIGINT to the foreground process group; the process exits; the kernel closes its descriptors; FIN if the buffers are empty, reset if unread data is waiting |
| 30 | "What's in `/proc/<pid>/` that would have helped you watch all of this?" | `fd/`, `status`, `limits`, `net/tcp`, `stack` or `wchan`, `io`; `strace -f -e trace=network` |
| 34 | "Last one: you run the same `curl` a second time. Name three things that are faster, and why." | page cache for the binary and libraries; resolver or nscd cache, if any; TLS session resumption, if `curl` kept a ticket (it doesn't between runs by default); kernel route and neighbour caches |
| 40 | Stop. "What questions do you have for me?" | |

If they get stuck at any step, give a one-line nudge ("think about the shell first") and note it. Nudges lower the score, but a candidate who recovers well from one is fine.

**Rubric:**

| | 1 | 3 | 5 |
|---|---|---|---|
| Breadth | skips whole layers | covers each layer at a high level | covers every layer and says where the user-kernel boundary is crossed |
| Depth | stops at command names | one level below the command | two or more levels, with the system call or kernel structure named |
| Failure modes | none | when asked | brings them up unprompted ("if the accept queue is full...") |
| Precision | vague or wrong | mostly right | right, and says when they're unsure rather than guessing |
| Evidence | can't say how to check | names a tool | says which file or command shows it and what the output looks like |

The answers are on the [deep dives page](linux-deep-dives.md), deep dives 2, 6, 7, 8 and 9.

## Round 2: coding

**45 minutes.** Give the SE prompt to SRE-SE candidates and the SWE prompt to SRE-SWE candidates. If you don't know the track, give the SE prompt.

### SE prompt

Read out: "We keep logs in a directory. The current file is `app.log`; older ones are `app.log.1`, `app.log.2.gz`, `app.log.3.gz` and so on, with higher numbers being older. Each line starts with an ISO timestamp, then a level, then the message. Write a program that prints every ERROR line from the last N hours, oldest first, across all the files."

Paste this into the doc:

```text
app.log.2.gz   (gzip)
2026-03-01T08:59:58Z INFO started
2026-03-01T09:00:03Z ERROR db timeout after 2000ms
app.log.1
2026-03-01T09:10:00Z WARN slow request /api/orders 900ms
2026-03-01T09:30:12Z ERROR db timeout after 2000ms
app.log
2026-03-01T10:01:00Z ERROR payment provider 503
2026-03-01T10:02:00Z INFO healthy
```

| Minute | Say or watch for |
|---|---|
| 0 | Prompt. Answer questions: files are UTF-8, lines may be malformed, "now" is a parameter so it can be tested, N is an integer. |
| 5 | They should be coding by now. A good candidate has said: sort files oldest first, open `.gz` with a gzip reader, stream line by line, parse the timestamp, compare with now minus N hours. |
| 15 | Follow-up 1: "Some lines don't start with a timestamp: they're the rest of a multi-line stack trace. Keep them with the ERROR line they belong to." (Continuation lines attach to the previous record.) |
| 22 | Follow-up 2: "The directory has 200 files and N is 1. Make it fast." (Files are in time order, so skip whole files older than the cutoff by checking the last line, or the file's mtime; stop early. Don't decompress what you don't need.) |
| 30 | Follow-up 3: "Rotation can happen while your program runs. What breaks?" (`app.log` is renamed to `app.log.1` between listing and opening; you can read a file twice or miss one. List once, open each file once and keep the handle; or note inodes.) |
| 36 | Follow-up 4: "How would you test it?" (A temporary directory with fixture files, one gzipped; a fixed "now"; a malformed line; an empty file; a timestamp exactly on the cutoff.) |
| 40 | Stop for questions. |

### SWE prompt

Read out: "You have K log files, each already sorted by timestamp. Write a function that yields all lines from all files, merged into one stream sorted by timestamp. The files may be bigger than memory."

| Minute | Say or watch for |
|---|---|
| 0 | Prompt. Answer: K can be 1,000; lines start with an ISO timestamp that sorts as a string; ties can come out in any order. |
| 5 | A good candidate chooses a min-heap of (timestamp, file index, line) holding one line per file: O(N log K) time and O(K) memory. |
| 18 | Follow-up 1: "K is 100,000 and you can only have 1,000 files open." (Merge in passes: merge groups of 1,000 into intermediate files, then merge those. Total cost O(N log K) with two passes over the data.) |
| 28 | Follow-up 2: "One file has a line out of order. What happens, and what should happen?" (The output is out of order from there on; detect it per file by comparing with the previous line, and either fail loudly or count and report it.) |
| 35 | Follow-up 3: "Write the tests." (Empty files, one file, ties, a file that ends early, an out-of-order line.) |
| 40 | Stop for questions. |

A model answer for both prompts is short; check theirs by running it. The SE prompt is the same shape as the problems on the [coding page](coding.md), and `heapq.merge` is a fine thing to mention for the SWE prompt, as long as they can write the heap version when asked.

**Rubric:** use the [coding rubric](coding.md#rubric). Add one row:

| | 1 | 3 | 5 |
|---|---|---|---|
| Follow-ups | didn't reach one | finished one | finished two or more, and changed the design rather than piling on special cases |

## Round 3: troubleshooting

**45 minutes.** A simulated incident. The candidate asks for things; you give the output below. If they ask for something not listed, invent output that's consistent with the root cause, which you know and they don't.

**Root cause (don't read out):** the profile API leaks a socket on its "cache busy" error path. It has a limit of 256 open files. After about a minute under load, every new connection to the cache fails with `EMFILE`. The health check doesn't open new connections, so it keeps passing. This is [lab 15](../../labs/15-fd-exhaustion/); if you can, run `labs/15-fd-exhaustion/setup.sh` before the interview and paste real output instead of the samples here.

**Opening (read out):** "You're on call for the profile API. It went out with a routine release this morning. An hour ago, the error rate started climbing; it's now above 50%. The health checks are green and nothing has restarted. Go."

| If they ask for | Give them |
|---|---|
| what changed, the deploy | "The release this morning added caching of user profiles via the cache service. It was canaried for 15 minutes with no errors." |
| error breakdown | "About 30% are 503 'cache busy, retry', which was normal before. The rest are 502s, and those started an hour ago." |
| logs | `lookup failed: [Errno 24] Too many open files` repeated, several per second |
| CPU, memory, disk | CPU 2%, memory 40 MB of 512 MB, disk 20% full |
| `ulimit -n`, `/proc/<pid>/limits` | `Max open files   256   256   files` |
| `ls /proc/<pid>/fd \| wc -l` | `255`, and the same 10 seconds later |
| `ls -l /proc/<pid>/fd` | almost all `socket:[NNNNN]` |
| `ss -tanp` or states from `/proc/net/tcp` | about 250 sockets in `CLOSE-WAIT` to the cache on port 7000; a few in `ESTABLISHED` and `TIME-WAIT` |
| the cache service's health | "Healthy. It sheds load with 'ERR busy' when it's hot, and closes every connection after one reply." |
| restart it | "Errors drop to the usual 30% of 503s. Within the hour, 502s are back." |
| the code for the cache lookup | the `lookup()` function from `labs/15-fd-exhaustion/app/server.py` |

| Minute | Expect |
|---|---|
| 0-5 | Scope: who's affected, since when, what changed, what errors exactly. |
| 5-10 | Mitigate: a restart, or a rollback of this morning's release. Both are fine; a rollback is better because the change is the obvious suspect. |
| 10-25 | Find the resource: `EMFILE` is the process's own descriptor limit; count descriptors; see they're sockets; see CLOSE-WAIT. |
| 25-35 | Explain CLOSE-WAIT (the peer closed; this process never called `close()`) and find the error path that skips the close. |
| 35-40 | Fix and prevent: close on every path (`with`, `finally`); alert on open descriptors against the limit; a health check that exercises a real dependency; why raising the limit alone doesn't fix it. |

If they're stuck at minute 20 without having looked at descriptors, say: "The error message is the important clue." Note it as a nudge.

**Rubric:** use the [troubleshooting rubric](troubleshooting.md#score-yourself).

## Round 4: NALSD

**45 minutes.** Read out: "Design a system that collects crash reports from every machine in our fleet, so engineers can see which crashes are new and how often they happen, and can download a crash dump to debug."

**Facts to give when asked** (invented for this mock, but in the right range):

| Ask | Answer |
|---|---|
| fleet size | 1 million machines in 20 datacenters, 50,000 each |
| normal crash rate | 2 process crashes per machine per day on average |
| crash size | the dump is 1 MB compressed; metadata (binary, version, machine, stack signature) is 2 KB |
| who uses it | release engineers watch counts by stack signature and version; developers download dumps |
| freshness | counts within 1 minute, so a bad release can be stopped |
| retention | 30 days |
| bad day | a bad release can crash a binary on every machine once a minute until it's rolled back |
| hardware | machines with 12 TB disks, 10 Gbit/s NICs; each datacenter has 400 Gbit/s to the WAN |
| dumps needed | developers need a few dozen examples per signature, not every one |

**Checkpoints.** Check their arithmetic against these:

1. **Normal load.** 1M × 2 per day = 2M crashes a day, about 23 a second. Dumps: 23 MB/s, 2 TB a day, 60 TB for 30 days, 180 TB with 3 copies, so about 15 disks. That's a small system.
2. **The bad day.** 1M crashes a minute is about 16,700 a second. Full dumps: 16.7 GB/s, about 133 Gbit/s fleet-wide, 6.7 Gbit/s per datacenter, and an hour of it is 60 TB, a whole month of storage. A strong candidate sees that the bad day sets the design, not the average, and that the crash system must not make an outage worse.
3. **The insight.** Send the 2 KB metadata for every crash and the 1 MB dump only for a sample: the machine computes the stack signature, and the collector replies "dump wanted" only until it has, say, 50 per signature and version per hour. On the bad day metadata is 16,700 × 2 KB = 33 MB/s fleet-wide, about 1.7 MB/s per datacenter, which one collector can handle. Storage on the bad day is a few hundred dumps, not millions.
4. **Counting.** Collectors in each datacenter count by (signature, version) per minute and forward the counts. The global view is a small table: even 100,000 distinct signatures per minute is a few MB.
5. **Failure domains.** If the central store is unreachable, datacenter collectors buffer metadata: an hour of bad-day metadata is about 6 GB per datacenter. If a collector is down, machines spool locally with a cap (say 1 GB, oldest dropped) and retry with jitter. Machines must never block the crashing service on the upload. Two or three collectors per datacenter, in different racks or zones.
6. **Cost.** Normal: about 180 TB of disk, or far less with sampling. Collectors: 2-3 small machines per datacenter, 40-60 in total. Compare with the naive design, which needs collectors that can take about 133 Gbit/s on a bad day, and fills a month of storage every hour.
7. **Operations.** SLIs: time from crash to count, fraction of crashes counted. Alert when the count for a new signature jumps after a release. Privacy: dumps hold memory contents, so restrict and log access, and expire them.

| Minute | Expect |
|---|---|
| 0-7 | Requirements and the questions above. A strong candidate asks about the bad day without being told. |
| 7-15 | A design that works, with the normal-load numbers. |
| 15-25 | The bad day breaks it; they find the dedupe and sampling fix. If they haven't asked about bursts by minute 15, say "What happens when a release crashes on every machine?" and note the nudge. |
| 25-35 | Failure domains and what happens when each part is down. |
| 35-40 | Cost and operations. |

**Rubric:** use the [NALSD rubric](nalsd.md#how-youre-graded).

## Round 5: Googleyness and leadership

**45 minutes.** Ask four or five of these, in order, and spend the time on follow-ups rather than more questions. After each answer, pick one follow-up that makes them go deeper.

| Minute | Question | Listen for |
|---|---|---|
| 0 | "Tell me about a time you had to make a call without the information you wanted." | comfort with ambiguity: what they knew, what they decided, how they limited the risk, what they changed when they learned more |
| 9 | "Tell me about a time you disagreed with a decision made by someone more senior." | data over opinion, respect for the other side's reasons, a clear outcome, the relationship afterwards |
| 18 | "Tell me about something you started without being asked." | bias to action: why it mattered, how they got others on board, whether it lasted |
| 27 | "A team you depend on keeps causing incidents for your service. What do you do?" (hypothetical) | starts with data and a conversation, not escalation; offers help; uses agreed mechanisms like SLOs or error budgets; escalates together if needed |
| 36 | "Tell me about a mistake you made in production." | owns it, fixes it, changes the system so it can't happen the same way; no "human error" ending |
| 40 | Stop for questions. | |

Follow-ups to choose from: "What did you personally do?" "What would you do differently?" "How did the other person see it?" "What happened six months later?" "How do you know it worked?"

**Rubric:** use the [Googleyness rubric](googleyness.md#rubric).

## Write the feedback

Google's decision is made by a committee that reads each interviewer's written feedback and doesn't meet the candidate ([;login:, June 2015](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers)). So the most useful thing an interviewer can give a candidate after a mock is the write-up a committee would read. Write it within an hour, from your notes, in this shape:

```text
Round:            Troubleshooting
Recommendation:   Strong no hire / No hire / Leaning no hire / Leaning hire / Hire / Strong hire
Summary:          Two or three sentences a stranger could act on.
What they did:    The questions they asked and the commands they used, in order, with times.
Strengths:        Specific, with evidence ("mitigated by rollback at 7 minutes, before any root cause").
Concerns:         Specific, with evidence ("took 12 minutes to look at descriptors after seeing EMFILE").
Nudges given:     What you said, when, and whether they used it.
Rubric scores:    One line per row of the round's rubric.
Level signal:     Did anything look above or below the level they're interviewing for?
```

The six-point scale is a common one in industry. Google doesn't publish its own, so use this one for practice.

Then the candidate reads all five write-ups and answers two questions: "Would a committee that has never met me hire me from these?" and "Which single round would I redo first?" Redo that round with a new problem within a week.

## Running it as a loop

- **Full loop, one day:** rounds 1-5 with a 15-minute break after each and a longer one after round 3. This is tiring, which is the point.
- **Spread over a week:** one round a day, in a different order each time.
- **Phone screen:** round 2 on its own, 45 minutes. For SRE-SE candidates, round 1 cut to 30 minutes after it.
- **Two interviewers:** swap roles after each round. Interviewing someone else teaches you what the interviewer can see.

The [study plan](study-plan.md) uses this loop for the gates in weeks 2-6 and for the full loops on days 36 and 38.
