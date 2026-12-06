# Programming

Part of the [programming and coding track](../../tracks/programming.md). **Prerequisites:** [Python from zero](python-from-zero.md), or equivalent experience in any language. **Time:** 10-15 hours with the labs.

Pick Python first. Go is a good second language for infrastructure work, but Python gets you through more interviews and more day-to-day automation. Both are safe choices in SRE coding rounds ([TechScreen 2026](https://techscreen.app/articles/site-reliability-engineer-interview-guide-2026)).

SRE coding rounds come in two flavours (see [interview/rounds/coding.md](../../interview/rounds/coding.md)): practical scripting (parse logs, merge files, rate limiters) and LeetCode-style DSA. This stage is about the first. You need to write small programs that are correct, readable and safe to run in production.

## What to understand

- Core types: strings, lists, dicts, sets. Dicts and `collections.Counter`/`defaultdict` solve half of all log-parsing problems.
- Reading files line by line (don't load a 10 GB log into memory). Generators.
- Parsing: `str.split`, regex (`re`), `csv`, `json`.
- Errors: exceptions, `try/except`, failing loudly vs carrying on.
- HTTP: `urllib.request` or `requests`. Timeouts on every network call. Retries with backoff (the advanced tier goes deeper).
- CLI: `argparse`, exit codes, writing to stderr.
- Subprocess: `subprocess.run([...], check=True)`. Never `shell=True` with user input.
- Testing: `pytest`, a couple of tests per function, including an edge case.
- Idempotency: running the script twice shouldn't send two emails or create two records.
- Big-O at a practical level: know when something is O(n²) and why that matters on a big file.

Bloomberg's screen has asked Python internals (lists vs dicts, `collections`, `.pyc` files) ([Reliability Whisperer, 2025](https://reliabilitywhisperer.substack.com/p/2025-bloomberg-senior-swesre-interview)), so understand the language, not just the syntax.

## Labs

1. **Log parser:** read an Nginx access log, print status-code counts, top 10 paths, and requests per minute. Stream the file; don't read it all at once. Add tests.
2. **Log over the network:** fetch the log from a URL, then handle a timeout, a 500, and a partial download. This is close to the "real world" coding a Google SRE-SE interviewer described on [r/sre](https://www.reddit.com/r/sre/comments/1hzm5s3/sre_se_google/).
3. **CSV merge:** merge two CSVs on a key with some rules (conflicts, missing rows), sort the output. Meta PE and Confluent have both asked versions of this.
4. **Health checker:** a CLI that checks a list of URLs concurrently, with timeouts, and exits non-zero if any fail.
5. **Idempotent job:** a script that creates a record via an API only if it doesn't already exist, safe to run from cron every minute.
6. Optional: rewrite the health checker in Go.

When you've tried labs 1 and 3, compare with the worked versions in [coding solutions](../../interview/coding-solutions.md), which come with tests you can run.

## Self-check questions

1. How do you process a file bigger than RAM? `medium`

   <details>
   <summary>Answer</summary>

   Stream it: read line by line or in fixed-size chunks rather than loading it all. Keep only aggregates in memory (counts, sums, a bounded heap for top-K). If the aggregate itself is too big, split the input by hash into smaller files and process each, or use external sort. For many files, run it in parallel and merge. Command-line tools like `sort`, `awk` and `uniq` already stream.

   </details>

2. Why does every network call need a timeout? `easy`

   <details>
   <summary>Answer</summary>

   Without one, a call to a hung server can wait forever, holding a thread, a connection and memory. Enough of those and your service stops serving even though it's "up": that's how one slow dependency takes down its callers. Set connect and read timeouts, make them shorter than your own caller's timeout, and pair them with bounded retries.

   </details>

3. What makes a script idempotent? Give an example of one that isn't. `easy`

   <details>
   <summary>Answer</summary>

   Running it again leaves the system in the same state as running it once. You get there by checking state before acting ("create if missing"), by using operations that are naturally idempotent (setting a value instead of incrementing it, `mkdir -p`, `PUT`), and by keying side effects with an ID so repeats are ignored. Not idempotent: `echo "line" >> config` (appends a duplicate every time), or a script that charges a card or sends an email with no record of having done it.

   </details>

4. Dict vs list lookup cost? `easy`

   <details>
   <summary>Answer</summary>

   Membership checks on a list are O(n): Python scans every element. A dict (or set) lookup is O(1) on average, because it's a hash table. For a million items checked a million times, that's the difference between seconds and hours. A list is fine for ordered data you iterate over.

   </details>

5. When would you not use Bash for something? `easy`

   <details>
   <summary>Answer</summary>

   When it needs real data structures, error handling or tests; when it handles JSON or APIs (more than a little `jq`); when it's longer than a page or two; when it needs to be maintained by other people; when it needs concurrency or retries with backoff. Bash is great as glue for a few commands, and a poor programming language.

   </details>

## Checkpoint: you can now

- Process files larger than memory and aggregate them correctly.
- Write CLIs with argparse, exit codes, stderr and safe subprocess calls.
- Make network calls with timeouts and bounded retries, and make scripts idempotent.
- Test your code, including edge cases, and reason about its cost.

**Next:** [data structures and algorithms](../2-intermediate/algorithms.md), then the [coding round](../../interview/rounds/coding.md).

## Links

- [Automate the Boring Stuff with Python](https://automatetheboringstuff.com/) (free online).
- [Python tutorial](https://docs.python.org/3/tutorial/).
- [A Tour of Go](https://go.dev/tour/).
- [School of SRE: Python and the web](https://linkedin.github.io/school-of-sre/).
