# Coding solutions, worked through

Nine of the practical problems from the [coding round](rounds/coding.md), solved in Python with tests. The full code is in [coding/](../coding/README.md); this page explains how to get there in an interview: what to ask first, the simple version, the better version, how to test it and the follow-ups interviewers tend to add.

These are example solutions written for this guide. They are not answers from any company's interview, and an interviewer may want something different. Try each problem for 30 to 45 minutes before reading the walk-through.

Run the tests:

```bash
cd coding
python3 -m unittest discover -s tests -v
```

## How to use this page

1. Read only the problem statement and the clarifying questions.
2. Write your own solution with at least three tests: a normal case, an edge case and bad input.
3. Compare with the walk-through. Note anything you missed.
4. Do the follow-ups out loud, as if an interviewer just asked.

A habit that applies to every problem: say the plan before you type, keep functions small so a late requirement is a small change, and run your tests before you say you're done.

## 1. Count HTTP status codes in an access log

**Problem.** Given an nginx or Apache access log in combined format, print how many requests returned each status code.

**Ask first.** How big is the file? Is it local or remote? What happens to lines that don't parse? Do you want the output sorted?

**Simple version.** `line.split()[8]` gives the status in the combined format. It's fine for a first pass, and worth saying out loud, but it breaks on a request line with extra spaces or a malformed line.

**Better version** ([log_status.py](../coding/solutions/log_status.py)):

- A regex anchored on the structure: IP, `[time]`, `"request"`, three-digit status. Lines that don't match are counted as malformed, not fatal.
- Iterate the file object (`for line in f`) so memory stays flat however big the file is. Never `f.read()` or `readlines()` on a log.
- `collections.Counter` for the counts and `most_common()` for sorted output.

```python
def count_status(lines):
    counts, bad = Counter(), 0
    for line in lines:
        rec = parse(line)
        if rec is None:
            bad += 1
            continue
        counts[rec["status"]] += 1
    return counts, bad
```

Taking any iterable of lines (not a filename) makes it testable and lets the same function read stdin, a file or an HTTP stream.

**Complexity.** O(n) time in the number of lines, O(k) memory for k distinct status codes.

**Tests.** Normal lines, a garbage line, a blank line, and a generator of thousands of lines to show it streams.

**Follow-ups.**

- *The file is on another server.* `stream_url()` iterates the `urllib` response line by line, so it still never holds the whole file. Mention timeouts and that a dropped connection mid-file means partial counts.
- *Top N paths per minute.* A dict of minute to Counter, then `most_common(n)` for each minute. Memory now grows with minutes times distinct paths; for a long log you'd emit and drop each minute once it's over, since logs are close to time-ordered.
- *Make it production-ready.* Exit non-zero on failure, write the malformed count to stderr, take the path as an argument, handle non-UTF-8 bytes (`errors="replace"`), and add a `--json` output for other tools.
- *Do it in shell.* `awk '{print $9}' access.log | sort | uniq -c | sort -rn` (see [text processing](../path/1-beginner/text-processing.md)). Say when you'd stop using shell: once you need malformed-line handling or time windows.

## 2. Merge two CSVs on a key

**Problem.** Two CSV exports share an `id` column. Merge them into one file. The interviewer gives rules, typically: the right-hand file wins, an empty value never overwrites a real one, report conflicts, sort by a computed total.

**Ask first.** Which side wins? Are keys unique within a file? What about rows with no key? Do both files have the same columns? Is quoting possible (commas inside fields)?

**Approach** ([csv_merge.py](../coding/solutions/csv_merge.py)):

- Use the `csv` module, never `split(",")`: quoted fields with commas break hand-rolled parsing.
- Load each file into a dict keyed by `id`. Skip rows with no key and say so.
- Walk the union of keys. Copy the left row, then apply right-hand values that aren't empty. When both are non-empty and different, record a conflict.
- Compute `total = qty * price` with a fallback to 0 for bad numbers, then sort by `(-total, id)`. The second key makes the order deterministic, which makes it testable.

**Complexity.** O(n + m) to merge, O(k log k) to sort.

**Follow-ups.**

- *The files don't fit in memory.* Sort both files by key on disk (`sort -t, -k1,1`, or an external merge sort), then walk them together like the merge step of merge sort. Memory is O(1) rows.
- *Duplicate keys within one file.* Decide with the interviewer: last wins, first wins, or an error. Then write a test for it.
- *Columns differ.* The output header is the union of columns, which the solution already does.

## 3. Rate limiter

**Problem.** Implement `allow()` that returns True if a request may go ahead, allowing N requests per second with some burst.

**Ask first.** Per user, per IP or global? Is a burst allowed? Single process or many hosts? What should happen to rejected requests (drop, queue, 429)?

**Token bucket** ([rate_limiter.py](../coding/solutions/rate_limiter.py)). A bucket holds up to `capacity` tokens and refills at `rate` per second. Each request takes a token. You don't need a background refill thread: on each call, add `elapsed * rate` tokens, capped at capacity.

```python
def allow(self, cost=1.0):
    with self.lock:
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False
```

Two details that interviewers look for: use a monotonic clock (wall-clock time can jump backwards with NTP), and make the clock injectable so tests don't sleep. The lock matters once several threads share a bucket; there's a test with eight threads that checks exactly `capacity` requests get through.

**Per-user.** A dict of key to bucket. Say the catch: the dict grows with every distinct key, so production code evicts idle buckets (LRU or TTL).

**Sliding-window log.** Keep timestamps of accepted requests in a deque, drop those older than the window, allow if fewer than the limit remain. It's exact but uses memory per request. A sliding-window counter (two fixed windows, weighted) is the cheap approximation.

**Follow-up: many hosts.** Per-host buckets let through N times the limit with N hosts. Options, worst to best for accuracy:

1. Divide the limit by the number of hosts. Cheap, wrong when traffic is uneven.
2. A shared counter in Redis. The Redis docs show the pattern with `INCR` plus `EXPIRE` on a per-second key ([Redis INCR](https://redis.io/docs/latest/commands/incr/)). Do the check-and-increment in one Lua script or `MULTI` so two hosts can't both read "9" and both allow.
3. Say what happens when Redis is down: fail open (allow all, protect availability) or fail closed (reject all, protect the backend). Most public APIs fail open.

## 4. Retry wrapper

**Problem.** Write `retry(fn)` that calls `fn` and retries on failure.

**Ask first.** Which errors are worth retrying? Is the call safe to repeat? Is there an overall time budget?

**Approach** ([retry.py](../coding/solutions/retry.py)):

- Only retry errors that might go away: connection errors and timeouts. A `ValueError` or a 400 won't fix itself, so raise it at once.
- Exponential backoff with **full jitter**: sleep a random time between 0 and `min(cap, base * 2**attempt)`. AWS's analysis found jitter cuts both total work and completion time compared with plain exponential backoff, because clients stop retrying in sync ([AWS Architecture Blog](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)).
- An overall deadline: stop if the next sleep would pass it. Without one, retries in a deep call chain multiply and a user waits minutes.
- Refuse to retry non-idempotent calls. Retrying a POST that timed out after the server processed it charges the customer twice. Problem 5 is the fix.
- Raise a wrapper error with the last exception chained (`raise ... from last`) so the root cause stays in the traceback.

**Tests.** Succeeds on the third try with the expected sleeps; gives up after N; non-retryable error raised at once; non-idempotent gets one attempt; deadline stops early; sleeps never exceed the cap. Inject `sleep`, `clock` and `rand` so every test is deterministic and instant.

**Follow-ups.**

- *Retry storms.* Retries at every layer multiply load during an outage. Retry at one layer only, and use a retry budget (for example, retries may be at most 10% of requests) or a circuit breaker.
- *Respect the server.* Honour a `Retry-After` header on 429 and 503.

## 5. Idempotent payment handler

**Problem.** A client may send the same charge request twice (a retry after a timeout). Make sure the customer is charged once.

**Ask first.** Does the client send an idempotency key? What should a duplicate get back? What if the same key arrives with a different amount? How long must keys be remembered?

**Approach** ([idempotency.py](../coding/solutions/idempotency.py)):

1. Look up the key. If there's a finished record, return the stored result without charging.
2. If the same key comes with a different request body (compare a hash), reject it: it's a client bug.
3. If no record exists, insert one in state `running` **before** calling the payment provider. This is what stops two concurrent duplicates both charging.
4. Make the slow external call outside the lock.
5. On success, store the result. On failure, delete the record so a retry can try again cleanly.
6. Expire finished records after a retention period. Stripe's docs say its keys can be removed once they're at least 24 hours old ([Stripe idempotent requests](https://docs.stripe.com/api/idempotent_requests)).

A duplicate that arrives while the first is still running either waits (the default here) or gets an "in progress" error to retry later (`wait=False`). Stripe's docs describe the second behaviour for concurrent requests with the same key.

**Tests.** Ten threads send the same key at once; the charge function runs once and all ten get the same result. A failed charge can be retried. A reused key with a different body raises. An expired key charges again.

**Follow-up: production.** The dict becomes a table with a unique constraint on the key, so the database decides who inserted first even across many hosts. Ask what happens if the process crashes after charging but before saving the result: the record is stuck `running`. You need a timeout on `running` records and a way to ask the payment provider whether the charge happened (pass the key through to them too).

## 6. Buffered writer and ring buffer

**Problem.** Write a class that batches small writes and passes them to a sink (a file or socket) when the buffer reaches a size, or when `flush()` is called. Follow-up: a fixed-size circular buffer.

**Ask first.** Should a single write bigger than the buffer be split? Must `close()` flush? Thread-safe?

**Approach** ([buffered_writer.py](../coding/solutions/buffered_writer.py)):

- Append to a `bytearray`. While it holds at least `max_bytes`, send exactly `max_bytes` and drop them from the front.
- `flush()` sends whatever is left; an empty flush sends nothing.
- `close()` flushes and then rejects further writes. Support `with` so callers can't forget.

**Ring buffer.** A list of fixed size, a `start` index and a `size`. Appending when full overwrites the oldest item and moves `start` forward. This is how "keep the last 1,000 log lines for a crash dump" works without unbounded memory.

**Follow-ups.**

- *Lose nothing on crash.* Anything still in the buffer is gone. Trade-off: flush more often (slower) or accept the window. For durability you'd also need `fsync`, not only `write`.
- *Flush on time as well as size,* so a quiet stream doesn't sit in memory for hours. A timer or a check on each write.
- *Thread safety.* One lock around write and flush.

## 7. Log-query matcher

**Problem.** A stream mixes query registrations (`Q: database timeout`) and log lines. Acknowledge each query with an id. For each log line, print the ids of every query whose words all appear in the line.

**Ask first.** Case-sensitive? Whole words or substrings? Can a query repeat a word? How many queries and lines per second?

**Simple version.** For each line, test every query: `all(w in words for w in query)`. O(queries x words per query) per line. Fine for ten queries, too slow for ten thousand.

**Better version** ([log_query.py](../coding/solutions/log_query.py)): an inverted index from word to query ids. For a line, look up each distinct word, count hits per query, and a query matches when its hit count equals its number of distinct words. Only queries sharing a word with the line are touched.

The edge case worth a test: a line that repeats one word of a two-word query (`a a a` against `a b`) must not match. Using `set(line.split())` handles it.

**Follow-ups.** Removing queries (delete from the index). Phrase matching (store positions). Very hot words like "error" that are in most queries: the index gives little benefit for them, so mention it.

## 8. URL router with wildcards

**Problem.** Register routes like `/users/:id`, `/users/me` and `/static/*`, and dispatch a path to the right handler. Then add middleware.

**Ask first.** What wins when two routes match? Does `*` match one segment or the rest of the path? Are query strings part of matching?

**Approach** ([router.py](../coding/solutions/router.py)): a trie of path segments. Each node has literal children, at most one parameter child and an optional wildcard handler. Matching tries literal, then parameter, then wildcard, backtracking if a branch dead-ends. That order gives the usual precedence for free: `/users/me` beats `/users/:id`, which beats `/*`.

Backtracking matters: `/users/42/other` goes down `/users/:id`, finds no `other` child, and falls back to the catch-all instead of returning 404.

Reject bad patterns at registration: a `*` that isn't last, or two parameter names at the same position (`/users/:id` and `/users/:name`), which would be ambiguous.

**Middleware.** Each middleware is `fn(request, next)`. Wrap the handler from the inside out so the first registered middleware runs first. The tests check that a logging middleware sees every request (404s too) and an uppercase middleware changes the response.

**Complexity.** O(path segments) for a typical match; backtracking can cost more with many overlapping parameter routes.

## 9. Find the bugs in a log parser

**Problem.** You're handed this function and told it sometimes crashes and sometimes gives wrong counts. Find the bugs.

```python
def errors_per_service_buggy(path, counts={}):
    f = open(path)
    for line in f.readlines():
        parts = line.split(" ")
        if parts[1] == "ERROR":
            counts[parts[2]] = counts[parts[2]] + 1
    return counts
```

Read it slowly, line by line, and say what each line assumes. Then list the bugs, most serious first:

1. `counts={}` is a mutable default. It's created once, so counts from one call leak into the next. Wrong numbers, no crash, the worst kind.
2. `counts[parts[2]] + 1` raises `KeyError` the first time a service is seen. Use `counts.get(k, 0) + 1` or a `Counter`.
3. A blank or short line makes `parts[1]` raise `IndexError`. Check the length first.
4. `split(" ")` gives empty strings for runs of spaces, so the fields shift. `split()` with no argument splits on any whitespace.
5. `open()` without `with` leaks the file handle; with many files you hit the open-file limit.
6. `readlines()` loads the whole file. Iterate the file object instead.

The fix is `errors_per_service()` in [buggy_parser.py](../coding/solutions/buggy_parser.py). The tests show the buggy version crashing and the fixed version returning the same result on two calls in a row, which catches bug 1.

In a code-review round, also say what you'd add: a test file with these edge cases, and a note on what "ERROR" means if levels can be lowercase.

## What to practise next

- Redo two of these in Go if that's your interview language.
- The [Linux troubleshooting round](rounds/linux-troubleshooting.md) often turns into scripting; the [shell scripting section](../path/1-beginner/shell.md) covers the Bash side.
- For DSA-heavy loops, see the DSA section of the [coding round page](rounds/coding.md#dsa-if-you-need-it).
