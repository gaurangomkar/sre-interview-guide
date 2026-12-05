# Programming

Pick Python first. Go is a good second language for infrastructure work, but Python gets you through more interviews and more day-to-day automation. Both are safe choices in SRE coding rounds ([TechScreen 2026](https://techscreen.app/articles/site-reliability-engineer-interview-guide-2026)).

SRE coding rounds come in two flavours (see [interview/rounds/coding.md](../../interview/rounds/coding.md)): practical scripting (parse logs, merge files, rate limiters) and LeetCode-style DSA. This stage is about the first. You need to write small programs that are correct, readable and safe to run in production.

## What to understand

- Core types: strings, lists, dicts, sets. Dicts and `collections.Counter`/`defaultdict` solve half of all log-parsing problems.
- Reading files line by line (don't load a 10 GB log into memory). Generators.
- Parsing: `str.split`, regex (`re`), `csv`, `json`.
- Errors: exceptions, `try/except`, failing loudly vs carrying on.
- HTTP: `urllib.request` or `requests`. Timeouts on every network call. Retries with backoff (Stage 3 goes deeper).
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

## Self-check questions

1. How do you process a file bigger than RAM?
2. Why does every network call need a timeout?
3. What makes a script idempotent? Give an example of one that isn't.
4. Dict vs list lookup cost?
5. When would you not use Bash for something?

## Links

- [Automate the Boring Stuff with Python](https://automatetheboringstuff.com/) (free online).
- [Python tutorial](https://docs.python.org/3/tutorial/).
- [A Tour of Go](https://go.dev/tour/).
- [School of SRE: Python and the web](https://linkedin.github.io/school-of-sre/).
