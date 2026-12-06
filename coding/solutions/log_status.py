"""Count HTTP status codes in an access log, streaming.

Handles files bigger than RAM (reads line by line), malformed lines
(counted, not fatal) and a top-N-per-minute follow-up.
"""
import re
import sys
from collections import Counter, defaultdict

# combined log format: IP - user [time] "request" status bytes ...
LINE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<req>[^"]*)" (?P<status>\d{3}) (?P<bytes>\S+)'
)


def parse(line):
    """Return a dict for a valid line, or None for a malformed one."""
    m = LINE.match(line)
    return m.groupdict() if m else None


def count_status(lines):
    """Return (Counter of status codes, number of malformed lines)."""
    counts = Counter()
    bad = 0
    for line in lines:
        rec = parse(line)
        if rec is None:
            bad += 1
            continue
        counts[rec["status"]] += 1
    return counts, bad


def top_paths_per_minute(lines, n=3):
    """Follow-up: the n most requested paths for each minute."""
    per_minute = defaultdict(Counter)
    for line in lines:
        rec = parse(line)
        if rec is None:
            continue
        minute = rec["time"][:17]          # 06/Dec/2026:10:00
        parts = rec["req"].split()
        path = parts[1] if len(parts) >= 2 else "-"
        per_minute[minute][path] += 1
    return {m: c.most_common(n) for m, c in per_minute.items()}


def stream_url(url, timeout=10):
    """Follow-up: read a log over HTTP without loading it all into memory."""
    from urllib.request import urlopen
    with urlopen(url, timeout=timeout) as resp:
        for raw in resp:                     # the response is iterated line by line
            yield raw.decode("utf-8", errors="replace")


def main(argv):
    path = argv[1] if len(argv) > 1 else "-"
    if path == "-":
        counts, bad = count_status(sys.stdin)
    else:
        with open(path, encoding="utf-8", errors="replace") as f:
            counts, bad = count_status(f)
    for status, c in counts.most_common():
        print(f"{status} {c}")
    if bad:
        print(f"malformed {bad}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
