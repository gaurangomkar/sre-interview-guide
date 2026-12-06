# Python from zero for SREs

Part of the [programming and coding track](../../tracks/programming.md). **Prerequisites:** [the shell and the filesystem](linux-command-line.md). No programming experience needed. **Time:** 15-20 hours with the exercises.

This page takes you from nothing to a small, tested command-line tool that parses an access log, which is the kind of program SRE coding rounds and day-to-day automation both ask for. It covers only the parts of Python you need for that. [Programming](programming.md) picks up from here with the topics interviews go deeper on.

Every output below is real, from Python 3.13. Install Python 3.9 or newer (`python3 --version`), and type the examples yourself rather than copying them.

## Running Python

Two ways:

- **Interactively:** type `python3` and you get a `>>>` prompt. Good for trying things. Leave with `exit()` or Ctrl-D.
- **As a script:** put code in a file, say `hello.py`, and run `python3 hello.py`.

```python
print("hello")
```

Indentation matters in Python: it's how the language knows which lines belong to an `if`, a loop or a function. Use four spaces, never tabs.

## Values, variables and types

```python
service = "orders"        # str: text
replicas = 3              # int: whole number
latency = 0.041           # float: decimal
healthy = True            # bool: True or False
nothing = None            # None: "no value"
```

A **variable** is a name for a value. `type(replicas)` tells you what kind of value it is. Converting between types is explicit: `int("500")` gives `500`, `str(3)` gives `"3"`, `float("1.204")` gives `1.204`, and `int("abc")` raises a `ValueError`.

**f-strings** put values into text:

```python
print(f"{service} has {replicas} replicas, p50 {latency * 1000:.0f} ms")
# orders has 3 replicas, p50 41 ms
```

## Lists and dicts

A **list** is an ordered sequence. Splitting a log line gives you one:

```text
>>> line = '10.0.0.5 - - [06/Dec/2026:10:00:02 +0000] "POST /api/checkout HTTP/1.1" 500 87 1.204'
>>> parts = line.split()
>>> parts
['10.0.0.5', '-', '-', '[06/Dec/2026:10:00:02', '+0000]', '"POST', '/api/checkout', 'HTTP/1.1"', '500', '87', '1.204']
>>> print(parts[0], parts[5].strip('"'), parts[6], int(parts[8]), float(parts[10]))
10.0.0.5 POST /api/checkout 500 1.204
```

Indexes start at 0. `parts[-1]` is the last item, `parts[1:3]` is a slice of items 1 and 2, `len(parts)` is 11. `.append(x)` adds to the end.

A **dict** maps keys to values. It's the most useful data structure for operations work, because most questions are "how many of each?":

```text
>>> counts = {}
>>> for code in ["200", "500", "200", "503"]:
...     counts[code] = counts.get(code, 0) + 1
...
>>> counts
{'200': 2, '500': 1, '503': 1}
```

`counts.get(code, 0)` returns the current count or 0 if the key isn't there yet. The standard library has a dict built for exactly this:

```text
>>> from collections import Counter
>>> Counter(["200", "500", "200", "503"]).most_common(2)
[('200', 2), ('500', 1)]
```

A **set** holds unique values with fast membership checks: `seen = set()`, `seen.add(ip)`, `if ip in seen:`. Checking `x in some_list` scans the whole list; `x in some_set` or `x in some_dict` is a hash lookup and stays fast however big it gets.

## Conditions and loops

```python
status = 503
if status >= 500:
    print("server error")
elif status >= 400:
    print("client error")
else:
    print("ok")

for code, n in counts.items():   # loop over a dict's keys and values
    print(code, n)

attempt = 0
while attempt < 3:               # loop until a condition is false
    attempt += 1
```

`break` leaves a loop early and `continue` skips to the next iteration. Comparisons: `==`, `!=`, `<`, `>=`; combine with `and`, `or`, `not`.

## Functions

A **function** names a piece of logic so you can reuse and test it:

```python
def valid_port(value):
    """Return True if value is a TCP port number from 1 to 65535."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return False
    return 1 <= n <= 65535
```

```text
>>> [valid_port(v) for v in ["80", "0", "65536", "http", None, 443]]
[True, False, False, False, False, True]
```

That last line is a **list comprehension**: a loop that builds a list in one expression. Read it as "valid_port of v, for each v in the list".

## Errors and exceptions

When something goes wrong, Python raises an **exception**. If nothing catches it, the program stops and prints a traceback, which is often exactly right: a script that can't read its config should fail loudly, not carry on with defaults nobody chose.

Catch an exception only when you know what to do about it:

```python
try:
    with open("access.log") as f:
        first = f.readline()
except FileNotFoundError:
    print("no log yet; nothing to do")
```

Catch specific exceptions (`FileNotFoundError`, `ValueError`), never a bare `except:`, which also hides typos and Ctrl-C.

## Files

`with open(...)` opens a file and closes it when the block ends, even if an exception happens. Looping over the file object reads one line at a time, so a 50 GB log uses almost no memory:

```python
with open("access.log") as f:
    for line in f:
        ...
```

`f.read()` would load the whole file into memory. Fine for a config file, a mistake for a log. Write with `open(path, "w")` (replaces the file) or `"a"` (appends).

## A real tool, step by step

Here's a sample access log, `access.log`. Each line has the client IP, time, request, status, bytes and response time in seconds. One line is broken on purpose, because real logs always have one:

```text
10.0.0.5 - - [06/Dec/2026:10:00:01 +0000] "GET /api/orders HTTP/1.1" 200 512 0.041
10.0.0.7 - - [06/Dec/2026:10:00:02 +0000] "GET /api/orders HTTP/1.1" 200 498 0.038
10.0.0.5 - - [06/Dec/2026:10:00:02 +0000] "POST /api/checkout HTTP/1.1" 500 87 1.204
10.0.0.9 - - [06/Dec/2026:10:00:03 +0000] "GET /health HTTP/1.1" 200 2 0.001
10.0.0.7 - - [06/Dec/2026:10:01:04 +0000] "POST /api/checkout HTTP/1.1" 200 143 0.310
10.0.0.5 - - [06/Dec/2026:10:01:05 +0000] "GET /api/orders HTTP/1.1" 503 0 0.002
this line is garbage
10.0.0.8 - - [06/Dec/2026:10:01:09 +0000] "GET /api/orders HTTP/1.1" 200 530 0.044
```

The tool counts status codes, reports the error rate and slow paths, skips lines it can't parse (and says how many), and exits non-zero if more than 5% of requests failed, so cron or CI can act on it. `status_counts.py`:

```python
"""Count HTTP status codes and slow requests in an access log."""
import argparse
import sys
from collections import Counter


def parse(line):
    """Return (path, status, seconds) or None if the line doesn't parse."""
    parts = line.split()
    try:
        return parts[6], int(parts[8]), float(parts[10])
    except (IndexError, ValueError):
        return None


def summarise(lines, slow=1.0):
    statuses, slow_paths, bad = Counter(), Counter(), 0
    for line in lines:
        parsed = parse(line)
        if parsed is None:
            bad += 1
            continue
        path, status, seconds = parsed
        statuses[status] += 1
        if seconds >= slow:
            slow_paths[path] += 1
    return statuses, slow_paths, bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("logfile")
    ap.add_argument("--slow", type=float, default=1.0, help="seconds (default 1.0)")
    args = ap.parse_args(argv)
    try:
        with open(args.logfile) as f:
            statuses, slow_paths, bad = summarise(f, args.slow)
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    total = sum(statuses.values())
    errors = sum(n for code, n in statuses.items() if code >= 500)
    for code, n in sorted(statuses.items()):
        print(f"{code} {n}")
    print(f"error rate {errors / total:.1%} ({errors}/{total}), unparsed lines {bad}")
    for path, n in slow_paths.most_common(3):
        print(f"slow: {path} {n}")
    return 1 if errors / total > 0.05 else 0


if __name__ == "__main__":
    sys.exit(main())
```

What each piece is for:

- **`parse` returns `None` for bad lines** instead of crashing on them, and `summarise` counts them. Silently skipping would hide a format change; crashing would make one bad line stop the report.
- **`summarise` takes any iterable of lines**, not a filename. That makes it easy to test with a list, and lets `main` pass an open file so lines stream.
- **`argparse`** gives you `--help`, argument checking and defaults for free.
- **Errors go to `sys.stderr`**, results to standard output, so `> report.txt` captures only the report.
- **Exit codes:** 0 for fine, 1 for "the log shows a problem", 2 for "couldn't run". `sys.exit(main())` passes it to the shell.
- **`if __name__ == "__main__":`** runs `main` only when the file is executed, not when a test imports it.

Running it:

```text
$ python3 status_counts.py access.log
200 5
500 1
503 1
error rate 28.6% (2/7), unparsed lines 1
slow: /api/checkout 1
$ echo $?
1
$ python3 status_counts.py nope.log
error: [Errno 2] No such file or directory: 'nope.log'
$ echo $?
2
$ python3 status_counts.py --help
usage: status_counts.py [-h] [--slow SLOW] logfile

Count HTTP status codes and slow requests in an access log.

positional arguments:
  logfile

options:
  -h, --help   show this help message and exit
  --slow SLOW  seconds (default 1.0)
```

### Testing it

A test is code that runs your code with known input and checks the output. `test_status_counts.py`, using the standard library's `unittest`:

```python
import unittest

from status_counts import parse, summarise


class TestParse(unittest.TestCase):
    def test_good_line(self):
        line = '10.0.0.5 - - [06/Dec/2026:10:00:02 +0000] "POST /api/checkout HTTP/1.1" 500 87 1.204'
        self.assertEqual(parse(line), ("/api/checkout", 500, 1.204))

    def test_garbage(self):
        self.assertIsNone(parse("this line is garbage"))

    def test_summary(self):
        lines = [
            '1 - - [x +0] "GET /a HTTP/1.1" 200 1 0.1',
            '1 - - [x +0] "GET /b HTTP/1.1" 500 1 2.0',
            "junk",
        ]
        statuses, slow, bad = summarise(lines)
        self.assertEqual(statuses[200], 1)
        self.assertEqual(slow["/b"], 1)
        self.assertEqual(bad, 1)


if __name__ == "__main__":
    unittest.main()
```

```text
$ python3 -m unittest -v test_status_counts
test_garbage (test_status_counts.TestParse.test_garbage) ... ok
test_good_line (test_status_counts.TestParse.test_good_line) ... ok
test_summary (test_status_counts.TestParse.test_summary) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.000s

OK
```

Test the edge cases, not only the happy path: an empty file, a garbage line, a status of exactly 500. In an interview, writing two or three tests unprompted is one of the clearest signals that you write production code. Many teams use [pytest](https://docs.pytest.org/), which runs `unittest` tests too and needs less boilerplate.

## Talking to the outside world

**HTTP with a timeout.** Every network call needs one, or a hung server hangs your script forever:

```python
import socket
import urllib.error
import urllib.request


def fetch(url, timeout=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status, len(resp.read())
    except urllib.error.HTTPError as e:          # the server answered with 4xx or 5xx
        return e.code, 0
    except (urllib.error.URLError, TimeoutError, socket.timeout) as e:  # no answer
        return None, str(e)
```

Against a local `python3 -m http.server 18765`:

```text
>>> fetch("http://127.0.0.1:18765/access.log")
(200, 599)
>>> fetch("http://127.0.0.1:18765/missing")
(404, 0)
>>> fetch("http://127.0.0.1:18766/")
(None, '<urlopen error [Errno 111] Connection refused>')
```

The third-party `requests` library is nicer to use and very common; the timeout rule is the same (`requests.get(url, timeout=3)`).

**JSON**, the format of almost every API and many config files:

```text
>>> import json
>>> data = json.loads('{"service": "orders", "replicas": 3, "regions": ["eu-west-1", "us-east-1"]}')
>>> data["regions"][0], type(data["replicas"]).__name__
('eu-west-1', 'int')
```

`json.load(f)` reads from a file; `json.dumps(obj, indent=2)` turns Python data back into text.

**Running commands** with `subprocess`:

```text
>>> import subprocess
>>> r = subprocess.run(["df", "-P", "/"], capture_output=True, text=True, check=True)
>>> r.returncode, r.stdout.splitlines()[1].split()[4]
(0, '12%')
```

Pass the command as a list. `check=True` raises an exception if the command fails, so failures can't go unnoticed. Never build a command string from user input with `shell=True`; that's command injection ([security basics](../2-intermediate/security-basics.md) shows why).

## Exercises

Use the sample `access.log` above.

1. Print the three client IPs with the most requests.

   <details>
   <summary>Solution</summary>

   ```python
   from collections import Counter

   ips = Counter()
   with open("access.log") as f:
       for line in f:
           parts = line.split()
           if len(parts) >= 11:
               ips[parts[0]] += 1
   print(ips.most_common(3))
   ```

   Output: `[('10.0.0.5', 3), ('10.0.0.7', 2), ('10.0.0.9', 1)]`. `10.0.0.8` also has one request; `most_common` breaks ties by first appearance.

   </details>

2. Print the number of requests per minute.

   <details>
   <summary>Solution</summary>

   The timestamp is `parts[3]`, like `[06/Dec/2026:10:00:02`. Characters 1 to 17 are the date, hour and minute:

   ```python
   per_min = Counter()
   # inside the same loop:
   per_min[parts[3][1:18]] += 1
   for minute, n in sorted(per_min.items()):
       print(minute, n)
   ```

   Output: `06/Dec/2026:10:00 4` and `06/Dec/2026:10:01 3`. For real work, parse it properly with `datetime.strptime(parts[3][1:], "%d/%b/%Y:%H:%M:%S")`.

   </details>

3. Write a function `disk_ok(path, limit)` that prints the percentage used and returns False if it's at or above `limit`. Then make a script that exits 1 if `/` is at or above 80%.

   <details>
   <summary>Solution</summary>

   ```python
   import shutil
   import sys


   def disk_ok(path="/", limit=80):
       usage = shutil.disk_usage(path)
       pct = usage.used / usage.total * 100
       print(f"{path} {pct:.0f}% used")
       return pct < limit


   if __name__ == "__main__":
       sys.exit(0 if disk_ok("/", 80) else 1)
   ```

   On the machine used for this page it printed `/ 12% used` and returned True; with `limit=5` it returned False. Note that `df` reports a slightly different percentage, because it excludes blocks reserved for root.

   </details>

4. Add a `--top N` option to `status_counts.py` that controls how many slow paths it prints, defaulting to 3. Add a test for `summarise` with `slow=0.0`.

   <details>
   <summary>Solution</summary>

   Add `ap.add_argument("--top", type=int, default=3)` and change the loop to `slow_paths.most_common(args.top)`. The test: with `slow=0.0` every parsed line counts as slow, so for the three-line list in the existing test, `slow` should contain `/a` and `/b` once each and `bad` should still be 1.

   </details>

5. What's wrong with this, and how do you fix it?

   ```python
   def count_errors(path):
       lines = open(path).read().split("\n")
       errors = []
       for line in lines:
           if " 500 " in line and line not in errors:
               errors.append(line)
       return len(errors)
   ```

   <details>
   <summary>Solution</summary>

   It reads the whole file into memory; it never closes the file; `line not in errors` scans a list, so it's O(n²) on a big log; and `" 500 "` also matches a response of 500 bytes. Fix: stream with `with open(path) as f: for line in f:`, parse the status field instead of substring matching, and use a set if you need uniqueness (or just count, if you don't).

   </details>

6. Write a function that calls `fetch` up to three times, waiting 1, 2 and 4 seconds between attempts, and only retries when there was no answer or a 5xx.

   <details>
   <summary>Solution</summary>

   ```python
   import time


   def fetch_with_retry(url, attempts=3):
       for i in range(attempts):
           status, body = fetch(url)
           if status is not None and status < 500:
               return status, body          # success or a 4xx: retrying won't help
           if i < attempts - 1:
               time.sleep(2 ** i)           # 1, 2, 4 ...
       return status, body
   ```

   A 404 won't fix itself, so it isn't retried. Production retries also add random jitter and an overall deadline; [the worked retry solution](../../coding/solutions/retry.py) has both, with tests.

   </details>

## Checkpoint: you can now

- Use strings, numbers, lists, dicts, sets, loops, conditions and functions.
- Read a large file line by line and aggregate it with `Counter`.
- Handle errors deliberately and use exit codes and stderr like a Unix tool.
- Write a command-line tool with `argparse` and test it with `unittest`.
- Make HTTP calls with timeouts, parse JSON and run commands safely.

**Next:** [programming](programming.md) for what interviews dig into, then [data structures and algorithms](../2-intermediate/algorithms.md).
