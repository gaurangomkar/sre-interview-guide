# Programming and coding track: zero to staff

From your first line of Python to passing SRE coding rounds, practical and LeetCode-style, and writing code other engineers trust in production. Python is the main language here; Go is a good second.

**Total time:** roughly 3-4 months part-time from zero; 4-6 weeks for steps 4-8 if you already code.
**You need:** Python 3.9 or newer. Everything else is in the standard library.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [The shell and the filesystem](../path/1-beginner/linux-command-line.md) | 1 | 6-10 h |
| 2 | [Python from zero](../path/1-beginner/python-from-zero.md) | 1 | 15-20 h |
| 3 | [Programming: what interviews dig into](../path/1-beginner/programming.md) | 1 | 10-15 h |
| 4 | [Data structures and algorithms](../path/2-intermediate/algorithms.md) | 2 | 20-30 h |
| 5 | [The coding round](../interview/rounds/coding.md) and [worked practical problems](../interview/coding-solutions.md), with [code and tests](../coding/README.md) | 2-3 | 20-30 h |
| 6 | [Distributed systems: timeouts, retries, idempotency](../path/3-advanced/distributed-systems.md) | 3 | 8-10 h |
| 7 | [Lab 11: retry storm](../labs/11-retry-storm/README.md) | 4 | 1 h |
| 8 | [Toil and automation](../path/3-advanced/toil-and-automation.md) and [AI in operations](../path/3-advanced/ai-ops.md) | 3 | 4-6 h |

## Step by step

### 1. The shell

- **Prerequisites:** none.
- **You'll learn:** enough command line to run Python, tests and Git.
- **Checkpoint:** the checkpoint on that page.

### 2. Python from zero

- **Prerequisites:** step 1.
- **You'll learn:** values, lists, dicts, sets, loops, functions, exceptions, files; a tested command-line log tool with argparse and exit codes; HTTP with timeouts, JSON, subprocess.
- **Checkpoint:** the page's six exercises, and the log tool's tests passing.

### 3. Programming

- **Prerequisites:** step 2.
- **You'll learn:** streaming large files, generators, parsing, error handling, CLIs, subprocess safety, testing, idempotency, practical Big-O, the language questions some screens ask.
- **Checkpoint:** the page's labs 1, 3 and 4: a log parser, a CSV merge, a concurrent health checker.

### 4. Data structures and algorithms

- **Prerequisites:** step 3.
- **You'll learn:** Big-O, hash maps, sliding windows, two pointers, heaps, stacks, binary search, graphs and topological sort, intervals, an LRU cache.
- **Checkpoint:** the page's exercises, plus 40-60 practice problems across the patterns, solving mediums in 30-40 minutes while talking.

### 5. The coding round

- **Prerequisites:** step 4.
- **You'll practise:** the practical problems SRE loops actually ask (log parsing, CSV merge, rate limiters, retries, idempotency, buffered writers, routers, find-the-bug), with follow-ups.
- **Checkpoint:** each problem solved from scratch in 45 minutes with tests, then compared with the worked solution; `python3 -m unittest discover -s tests` passes in `coding/`.

### 6. Distributed systems for coders

- **Prerequisites:** step 5.
- **You'll learn:** timeouts, retries with backoff and jitter, idempotency keys, queues, consistency, overload.
- **Checkpoint:** you can explain why your retry code from step 5 needs a budget and a deadline in a real system.

### 7. Lab 11

- **Prerequisites:** step 6.
- **You'll practise:** a retry storm that keeps a system down after the original fault is gone.
- **Checkpoint:** `check.sh` passes, and you can explain metastable failure.

### 8. Automation that lasts

- **Prerequisites:** step 5.
- **You'll learn:** choosing what to automate, and where AI tools help or hurt in operations.
- **Checkpoint:** one piece of your own toil replaced by tested code with a runbook.

## You've finished the track when

- You can write a correct, tested, production-safe tool in Python under interview time pressure.
- You can solve medium algorithm problems and state their complexity.
- You can explain retries, timeouts and idempotency in code and in systems.
