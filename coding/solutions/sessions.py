"""Count sessions per user in a log of "timestamp,user,action" lines.

A session is a run of one user's events with no gap longer than `gap`
seconds. This is the "grouping plus sliding window" style of question a
Sep 2025 Google SRE candidate reported.

Two versions:
- sessions_per_user: any order, holds every user's last timestamp. O(n log n)
  if it has to sort.
- stream_sessions: input already sorted by time, constant memory per active
  user, and it can expire idle users, so it works on an endless stream.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone


def parse(line: str):
    """Return (epoch seconds, user, action) or None for a malformed line."""
    parts = [p.strip() for p in line.split(",")]
    if len(parts) != 3 or not all(parts):
        return None
    ts, user, action = parts
    try:
        if ts.isdigit():
            t = float(ts)
        else:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))  # noqa: FURB162 - Python < 3.11 rejects "Z"
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)  # noqa: UP017 - datetime.UTC needs 3.11
            t = dt.timestamp()
    except ValueError:
        return None
    return t, user, action


def sessions_per_user(lines, gap: float = 1800):
    """Return ({user: session count}, malformed line count). Lines may be in any order."""
    events = defaultdict(list)
    bad = 0
    for line in lines:
        if not line.strip():
            continue
        rec = parse(line)
        if rec is None:
            bad += 1
            continue
        events[rec[1]].append(rec[0])
    counts = {}
    for user, times in events.items():
        times.sort()
        n = 1
        for prev, cur in zip(times, times[1:]):  # noqa: RUF007 - itertools.pairwise needs 3.10
            if cur - prev > gap:
                n += 1
        counts[user] = n
    return counts, bad


def stream_sessions(lines, gap: float = 1800):
    """Yield (user, start, end, events) for each finished session.

    Lines must be sorted by timestamp. A session is emitted once no event for
    that user can extend it, so memory holds only users active within `gap`.
    Out-of-order lines raise ValueError rather than silently miscounting.
    """
    open_sessions = {}  # user -> [start, last, count]
    last_t = None
    for line in lines:
        rec = parse(line)
        if rec is None:
            continue
        t, user, _ = rec
        if last_t is not None and t < last_t:
            raise ValueError(f"out of order: {line.strip()!r}")
        last_t = t
        # Expire anyone idle for longer than gap. A linear scan is fine for an
        # interview; a heap keyed by last-seen time scales better.
        for u in [u for u, s in open_sessions.items() if t - s[1] > gap]:
            start, last, count = open_sessions.pop(u)
            yield u, start, last, count
        s = open_sessions.get(user)
        if s is None:
            open_sessions[user] = [t, t, 1]
        else:
            s[1] = t
            s[2] += 1
    for u, (start, last, count) in sorted(open_sessions.items(), key=lambda kv: kv[1][0]):
        yield u, start, last, count
