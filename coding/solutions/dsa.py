"""Data structure and algorithm patterns that come up in SRE coding rounds.

Each function is small on purpose. The walk-through is in
path/2-intermediate/algorithms.md.
"""

import bisect
import heapq
from collections import OrderedDict, defaultdict, deque


def two_sum(nums, target):
    """Indexes of two numbers that add up to target, or None. O(n) with a dict."""
    seen = {}
    for i, n in enumerate(nums):
        if target - n in seen:
            return seen[target - n], i
        seen[n] = i
    return None


def max_in_window(timestamps, window):
    """Largest number of events inside any window of `window` seconds.

    timestamps must be sorted. Sliding window with two pointers, O(n).
    """
    best, start = 0, 0
    for end, t in enumerate(timestamps):
        while t - timestamps[start] >= window:
            start += 1
        best = max(best, end - start + 1)
    return best


def merge_sorted(a, b):
    """Merge two sorted lists. Two pointers, O(len(a) + len(b))."""
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            out.append(a[i])
            i += 1
        else:
            out.append(b[j])
            j += 1
    out.extend(a[i:])
    out.extend(b[j:])
    return out


def merge_k_sorted(streams):
    """Merge k sorted iterables (say, log files sorted by time) with a heap.

    O(n log k) time, O(k) memory: only one item per stream is held at once.
    """
    return list(heapq.merge(*streams))


def top_k(counts, k):
    """The k keys with the highest counts, using a heap. O(n log k)."""
    return [key for key, _ in heapq.nlargest(k, counts.items(), key=lambda kv: kv[1])]


def balanced(text):
    """True if (), [] and {} in text are balanced. Stack, O(n)."""
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in text:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs and (not stack or stack.pop() != pairs[ch]):
            return False
    return not stack


def first_bad(versions, is_bad):
    """Index of the first version for which is_bad() is True, or None.

    Assumes every version after the first bad one is also bad (like git bisect).
    Binary search, O(log n) calls to is_bad.
    """
    lo, hi = 0, len(versions)
    while lo < hi:
        mid = (lo + hi) // 2
        if is_bad(versions[mid]):
            hi = mid
        else:
            lo = mid + 1
    return lo if lo < len(versions) else None


def count_in_range(sorted_times, start, end):
    """How many sorted timestamps fall in [start, end). Two binary searches."""
    return bisect.bisect_left(sorted_times, end) - bisect.bisect_left(
        sorted_times, start
    )


def start_order(deps):
    """Order to start services so each starts after its dependencies.

    deps maps a service to the services it needs. Kahn's topological sort, O(V + E).
    Raises ValueError on a cycle.
    """
    nodes = set(deps) | {d for ds in deps.values() for d in ds}
    needed_by = defaultdict(list)
    waiting = {n: 0 for n in nodes}
    for svc, ds in deps.items():
        for d in ds:
            needed_by[d].append(svc)
            waiting[svc] += 1
    ready = deque(sorted(n for n in nodes if waiting[n] == 0))
    order = []
    while ready:
        n = ready.popleft()
        order.append(n)
        for svc in sorted(needed_by[n]):
            waiting[svc] -= 1
            if waiting[svc] == 0:
                ready.append(svc)
    if len(order) != len(nodes):
        raise ValueError("dependency cycle")
    return order


def blast_radius(deps, failed):
    """Every service that depends on `failed`, directly or indirectly. BFS."""
    needed_by = defaultdict(set)
    for svc, ds in deps.items():
        for d in ds:
            needed_by[d].add(svc)
    seen, queue = set(), deque([failed])
    while queue:
        for svc in needed_by[queue.popleft()]:
            if svc not in seen:
                seen.add(svc)
                queue.append(svc)
    return seen


def merge_intervals(intervals):
    """Merge overlapping [start, end] intervals, such as maintenance windows."""
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out


class LRUCache:
    """Least-recently-used cache with O(1) get and put."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)
