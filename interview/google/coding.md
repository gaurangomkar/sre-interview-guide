# Google SRE coding practice

Six problems in the style reported for Google's SRE coding rounds, each in levels: get it working, then make it harder, then make it production-ready. The solutions are in [coding/solutions/](../../coding/README.md) with tests that run in CI.

## Which coding round you'll get

It depends on the track. Ask your recruiter.

- **SRE-SE (Systems Engineer):** usually practical coding. A Staff SRE-SE interviewer at Google described it as "real world" scenarios, such as a script that parses a log over the network and does more with it, "with multiple levels to the question, each adding difficulty". Talking about data structures and time complexity "earns you extra points but is not at all required, especially at the lower levels (L3/4)". Candidates between SE and SWE may get data structures and algorithms instead ([r/sre, Jan 2025](https://www.reddit.com/r/sre/comments/1hzm5s3/sre_se_google/); the post has since been removed by moderators; I read the comment through search results).
- **SRE-SWE (Software Engineer):** the same coding bar as Google's SWE loop, so LeetCode-style data structures and algorithms. One L3 SRE-SWE report had three coding rounds ([r/leetcode, Aug 2026](https://www.reddit.com/r/leetcode/comments/1w0czfm/l3_sre_at_google/)). Use the [algorithms page](../../path/2-intermediate/algorithms.md) and LeetCode mediums, and still do the problems here, because SRE interviewers like an operational twist.

Reported SE-style prompts include: parse a file, then productionise the script ([toptechtransition, Dec 2025](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)); count sessions per user from a "timestamp, user, action" log ([PracHub, Sep 2025](https://prachub.com/interview-experiences/google-sre-interview-experience-coding-networking-and-a-distributed-rate-limiter)); and, second-hand, scripting on parent and child processes and converting human-readable sizes to bytes (a LinkedIn post retelling a friend's loop; no stable link). Building tools like `ps` or `find` appears in a 2026 summary of reports that can no longer be opened.

The 2015 article on Google's SRE hiring says at least one interview involves programming in the candidate's preferred language ([;login: June 2015](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers)). Coding is often in a shared document with no IDE and no way to run the code, so practise writing it in a plain editor and tracing it by hand.

## How to practise

1. Read the level 1 prompt only. Ask your clarifying questions out loud and write down the answers you'd assume.
2. Write the code in a plain text editor, 20 minutes for level 1. Don't run it until you've traced it by hand on a small input.
3. Then read level 2 and extend your own code, without starting again. Interviewers watch how well your first version takes change.
4. Compare with the solution and run the tests against your code if you've kept the same function names.

```bash
cd coding
python3 -m unittest tests.test_google -v
```

## Rubric

| | 1 | 3 | 5 |
|---|---|---|---|
| Clarifying | starts typing | asks about input format | asks about format, size, bad input, units and output before coding |
| Correctness | doesn't work on the example | works on the example | works, and handles the edge cases they named |
| Code | one long function | some structure | small functions, clear names, easy to extend at level 2 |
| Production | none | "add logging" | streaming, errors reported with context, timeouts, exit codes, tests |
| Complexity | can't say | rough | states time and memory, and what grows with input |
| Talking | silent | some | explains each decision as it's made |

---

## 1. Human-readable sizes

**Level 1.** Write `parse_size("1.5K")` that returns bytes. Then `format_size(1536)` that returns `"1.5K"`.

**Level 2.** A file has one size per line, as written by `du -h`. Print the total in human-readable form.

**Level 3.** It's a column in a 10 GB report and some lines are bad. Report which.

<details>
<summary>Clarifying questions to ask</summary>

- Does `K` mean 1,000 or 1,024? (`ls -h` and `du -h` use 1,024; disk vendors use 1,000; `KiB` is unambiguously 1,024.)
- Lowercase `k`? Spaces between number and unit? Decimals?
- What should happen on bad input: skip, or stop?
- Do I round or truncate fractional bytes?

</details>

<details>
<summary>Walk-through</summary>

One regular expression splits the number, the prefix and the suffix. The base comes from the suffix: `iB` means 1,024, a prefix followed by `B` means 1,000, and a bare prefix follows whatever you agreed (1,024 here, as `du` does). Compute with integers where you can: `float("0.1") * 1024` is fine here, but money and byte counts are places where float rounding bites, and saying so scores a point.

Formatting divides by the base until the value is below it, then prints one decimal below 10 and none above, as `ls -h` does.

Level 2 is a loop that sums `parse_size` over lines. Level 3: stream the file (don't read it into memory), and report the line number of the first bad line, or count and skip bad lines, depending on what they said. Code: [human_size.py](../../coding/solutions/human_size.py).

</details>

<details>
<summary>Follow-ups</summary>

- "Why might this total differ from `du -sh` of the whole tree?" Each line was rounded when printed, so the sum of rounded values drifts. And hard links are counted once by `du` but once per path in a list of sizes.
- "How do you test it?" A table of inputs and expected outputs, including the boundaries (1023, 1024), each unit, bad inputs, and a round trip.

</details>

---

## 2. Sessions per user

**Level 1.** Lines look like `2026-11-03T10:00:00Z,alice,login`. A session is a run of one user's events with no gap longer than 30 minutes. Print the number of sessions per user.

**Level 2.** The file isn't sorted.

**Level 3.** It's an endless stream, sorted by time, with millions of users. Print each session when it ends.

<details>
<summary>Clarifying questions to ask</summary>

- Is the file sorted by time? Globally or per user?
- Is a gap of exactly 30 minutes the same session?
- Timestamp formats? Time zones?
- How many users and lines: does it fit in memory?
- What to do with malformed lines?

</details>

<details>
<summary>Walk-through</summary>

Unsorted (level 2): group timestamps by user, sort each user's list, count gaps over 30 minutes, plus one. Time O(n log n), memory O(n).

Streaming and sorted (level 3): keep, for each user, the start, last-seen time and event count of their open session. On each event, expire every user whose last event is more than 30 minutes older than the current time, emitting their session. Memory is only the users active in the last 30 minutes. The simple version scans all open sessions on every event; say that a heap keyed by last-seen time makes expiry O(log n). Reject out-of-order input loudly; silently miscounting is worse. Code: [sessions.py](../../coding/solutions/sessions.py).

</details>

<details>
<summary>Follow-ups</summary>

- "Events arrive up to a minute late." Hold sessions open for the gap plus the allowed lateness before emitting, and accept events within that lateness out of order.
- "Run it across 100 machines." Shard by user ID so each user's events land on one machine; then each shard runs the same code.

</details>

---

## 3. Build a small ps

**Level 1.** Without calling `ps`, print PID, parent PID, state and command for every process, by reading `/proc`.

**Level 2.** Add thread count and RSS, and sort by thread count.

**Level 3.** Make it reliable on a busy machine.

<details>
<summary>Walk-through</summary>

List the numeric directories in `/proc`. For each: `/proc/<pid>/stat` has the state and parent PID; `/proc/<pid>/status` has `Threads:` and `VmRSS:`; `/proc/<pid>/cmdline` has the arguments separated by NUL bytes (empty for kernel threads, which `ps` shows in brackets).

The two traps, and they're why this is a good interview question:

1. **The command name in `stat` is in parentheses and can contain spaces and parentheses.** A process can name itself `my (odd) app`. Splitting `stat` on spaces gives the wrong fields. Take the text between the first `(` and the last `)`, and split what comes after.
2. **Processes exit while you read them.** Between listing `/proc` and opening `/proc/<pid>/stat`, the process can be gone. Catch `FileNotFoundError` (and `ProcessLookupError`) and skip it. A tool that crashes on a busy machine is useless exactly when you need it.

The tests use a fake `/proc` directory, so they're deterministic, and one test reads the real `/proc` to find its own process. Code: [unix_tools.py](../../coding/solutions/unix_tools.py) (`ps`).

</details>

<details>
<summary>Follow-ups</summary>

- "Show the process tree." Build a map of parent to children from the PPIDs and print it depth first from PID 1.
- "Find processes with more than 10,000 threads." Filter on the thread count; that's how you'd find the leak in [troubleshooting scenario 2](troubleshooting.md#scenario-2-you-cant-ssh-to-a-machine).
- "What's the difference between RSS and the memory a process really uses?" RSS counts shared pages (libraries) in every process that maps them. PSS (in `/proc/<pid>/smaps_rollup`) divides shared pages among their users.

</details>

---

## 4. du and find

**Level 1.** Write `du`: total disk usage of each directory under a path.

**Level 2.** Write `find` with `-name`, `-type`, `-size +N` and `-mtime -N`.

**Level 3.** Make `du` correct, not just plausible.

<details>
<summary>Walk-through</summary>

`os.walk(topdown=False)` visits children before parents, so each directory can add its children's totals to its own files.

What makes it correct (level 3), each one a question to ask the interviewer:

- **Allocated size or apparent size?** `du` reports blocks allocated (`st_blocks * 512`), so a sparse file counts for less than its length and a 1-byte file for a whole block. `du --apparent-size` reports lengths.
- **Hard links:** a file with two names should count once. Track `(st_dev, st_ino)` for files with `st_nlink > 1`.
- **Symlinks:** don't follow them (use `lstat`), or you can count things twice or loop forever.
- **Permission errors:** report and carry on; don't crash halfway through a 10 TB tree.
- **Other filesystems:** `du -x` stays on one filesystem; compare `st_dev` with the starting directory's.

`find` is a walk plus a predicate per entry, using `lstat`. Code: [unix_tools.py](../../coding/solutions/unix_tools.py) (`du`, `find`).

</details>

<details>
<summary>Follow-ups</summary>

- "Your du and the real du disagree with df." Deleted files still held open are counted by `df` but invisible to both. See [Linux deep dives](linux-deep-dives.md#5-read-the-same-file-twice-write-and-crash).
- "The tree has 50 million files." It's dominated by one `lstat` per file. Parallelise per top-level directory, and note that the metadata may not be in cache, so it's disk seeks, not CPU.

</details>

---

## 5. tail -F

**Level 1.** Print new lines as they're appended to a log file.

**Level 2.** Keep working when the log is rotated.

**Level 3.** Then count 5xx per minute from the stream and print a line each minute.

<details>
<summary>Walk-through</summary>

Open the file, seek to the end, read in a loop, sleep briefly when there's nothing new. Keep a partial-line buffer: a read can end in the middle of a line.

Rotation is the real question. Log rotators either **rename** the file and create a new one (the old inode keeps the old name; your open file descriptor still points at it), or **truncate** it in place (`copytruncate`). Detect the first by comparing the inode of the path with the inode of your open file, and reopen. Before reopening, finish reading the old file, or you lose its last lines. Detect the second by the file size dropping below your read position, and seek back to the start. That's the difference between `tail -f` (follows the file descriptor) and `tail -F` (follows the name).

The test drives a write, a partial line, a rename-and-create and a truncate, and checks every line comes out once. Code: [unix_tools.py](../../coding/solutions/unix_tools.py) (`tail_follow`).

</details>

<details>
<summary>Follow-ups</summary>

- "Polling is wasteful." Use inotify (Linux) to wake on changes, and keep a slow poll as a fallback, because inotify misses some cases (network filesystems).
- "The process restarts. Don't reprocess or skip lines." Save the inode and offset to a state file periodically, as log shippers do.

</details>

---

## 6. Concurrency: health-check 500 endpoints

**Level 1.** You have a list of 500 URLs. Check each one and report which are down. A check can hang.

**Level 2.** The whole report must finish within 10 seconds, and never more than 20 checks at a time.

**Level 3.** A check that fails once should be retried once. Results must be in input order.

<details>
<summary>Walk-through</summary>

This is I/O waiting, so threads are fine in Python (the GIL is released while waiting on the network). Use a pool of 20 workers.

- **Per-call timeout:** pass it to the HTTP client. A thread can't be killed from outside, so a call that ignores its timeout keeps a worker busy.
- **Overall deadline:** wait on the set of pending futures with a timeout equal to the time left; when it runs out, report everything unfinished as "deadline exceeded" and return without waiting for the stragglers.
- **Retries:** when a future fails and its target has retries left, submit it again.
- **Order:** collect results in a dict keyed by target, then build the output list from the input order.

Code: [concurrency.py](../../coding/solutions/concurrency.py) (`fetch_all`). Its tests check order, retry, the deadline (a hanging fetch must not hold up the result) and that no more than the allowed number of checks run at once.

Two more concurrency patterns are in the same file:

- **A bounded producer-consumer pipeline** (`Pipeline`): a queue with a maximum size, so a slow consumer blocks the producer instead of filling memory, and one stop sentinel per worker for a clean shutdown.
- **Parallel counting** (`parallel_count`): each worker counts into its own `Counter`, merged at the end. A shared counter behind one lock turns every increment into contention.

</details>

<details>
<summary>Follow-ups</summary>

- "Threads or processes?" Threads for waiting on I/O. For CPU-bound work in CPython, processes, because of the GIL. Say what you'd use in Go: goroutines with a semaphore channel and `context.WithTimeout`.
- "What if all 500 are behind one load balancer?" 20 concurrent checks can still be a lot for a small service. Add jitter and a rate limit.
- "How do you test the deadline without making the test slow?" Use a fake fetch that sleeps longer than a short deadline, and assert the call returns well before the fetch would have finished.

</details>

---

## 7. Bonus: run a command with a timeout

**Level 1.** Run a shell command and return its exit code and output. Kill it if it takes longer than N seconds.

**Level 2.** The command starts background children. Make sure the timeout kills them too.

<details>
<summary>Walk-through</summary>

The traps:

- **Killing only the child.** `sh -c "worker & sleep 30"` has a grandchild. Killing `sh` leaves `worker` running, reparented to PID 1. Start the child in a new session (`start_new_session=True`, which calls `setsid`), so it leads its own process group, and send signals to the group with `os.killpg`.
- **Deadlock on output.** If you wait for the child to exit and only then read its output, a child that writes more than the pipe buffer (64 KB on Linux) blocks forever waiting for you to read. `communicate()` reads both pipes while waiting.
- **SIGTERM, then SIGKILL.** Give the child a grace period to clean up; then kill it.
- **Zombies:** always wait for the child. `subprocess` does.

The tests check that a grandchild doesn't survive the timeout, that a child ignoring SIGTERM gets SIGKILL, and that 1 MB of output doesn't deadlock. Code: [processes.py](../../coding/solutions/processes.py).

</details>

---

## Self-check

<details>
<summary>1. Why is splitting /proc/PID/stat on spaces wrong?</summary>

The second field is the command name in parentheses, and it can contain spaces and parentheses. Take the text between the first `(` and the last `)`, then split the rest.

</details>

<details>
<summary>2. How does tail -F notice a log was rotated by rename?</summary>

The path's inode no longer matches the inode of the file it has open. It finishes reading the old file, then opens the new one from the start.

</details>

<details>
<summary>3. Why does du count st_blocks rather than st_size?</summary>

`du` reports space allocated on disk. Sparse files use less than their size; small files use at least a block.

</details>

<details>
<summary>4. Why can reading a child's output only after it exits hang forever?</summary>

The pipe has a fixed buffer. A child writing more than that blocks until someone reads, and the parent is waiting for it to exit: a deadlock. Read while waiting (`communicate()`).

</details>

<details>
<summary>5. In Python, threads or processes for checking 500 URLs? For hashing 500 large files?</summary>

Threads for the URLs (waiting on the network releases the GIL). Processes for hashing, which is CPU-bound, unless the hash library releases the GIL (CPython's `hashlib` does for large inputs, which is worth knowing).

</details>
