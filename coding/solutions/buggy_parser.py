# ruff: noqa
# (the bugs in the first function are the point of the exercise)
"""Find-the-bugs exercise: a log parser with bugs, and the fixed version.

The task: given log lines like
    2026-12-06T10:00:01Z ERROR payments timeout after 30s
return the count of ERROR lines per service, ignoring blank lines.
"""


def errors_per_service_buggy(path, counts={}):        # BUG 1: mutable default
    f = open(path)                                    # BUG 2: never closed
    for line in f.readlines():                        # BUG 3: loads whole file
        parts = line.split(" ")                       # BUG 4: breaks on runs of spaces
        if parts[1] == "ERROR":                       # BUG 5: IndexError on blank line
            counts[parts[2]] = counts[parts[2]] + 1   # BUG 6: KeyError on first sighting
    return counts


def errors_per_service(path):
    counts = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.split()
            if len(parts) < 3:
                continue
            if parts[1] == "ERROR":
                counts[parts[2]] = counts.get(parts[2], 0) + 1
    return counts
