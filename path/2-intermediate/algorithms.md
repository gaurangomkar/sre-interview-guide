# Data structures and algorithms for SRE interviews

Part of the [programming and coding track](../../tracks/programming.md). **Prerequisites:** [Python from zero](../1-beginner/python-from-zero.md) and [programming](../1-beginner/programming.md). **Time:** 20-30 hours, mostly practice.

Some SRE loops are practical scripting only; others include a LeetCode-style round, especially on software-leaning tracks (see the [coding round](../../interview/rounds/coding.md)). Either way, you need to recognise when a problem needs a hash map instead of a nested loop, and to say what your solution costs. This page covers the handful of patterns that solve most interview problems, each with an operations-flavoured example. Every function shown is in [coding/solutions/dsa.py](../../coding/solutions/dsa.py) with tests in [coding/tests/test_dsa.py](../../coding/tests/test_dsa.py); run them with `cd coding && python3 -m unittest discover -s tests`.

## Big-O: how cost grows

Big-O describes how time or memory grows as the input grows, ignoring constants. The ones you'll use:

| Big-O | Name | Example | 1 million items |
|---|---|---|---|
| O(1) | constant | dict or set lookup | one step |
| O(log n) | logarithmic | binary search | about 20 steps |
| O(n) | linear | one pass over a log | a million steps |
| O(n log n) | linearithmic | sorting | about 20 million steps |
| O(n²) | quadratic | comparing every pair; `x in list` inside a loop | a trillion steps |

The difference is not academic. Checking whether each of 1,000 values is in a collection of 100,000, timed in Python 3.13 on the machine used for this guide:

```text
list: 473.1 ms  set: 0.057 ms  ratio 8258x
```

A list membership check scans every element; a set hashes the value and jumps to it. That's the most common performance bug in interview code and in real scripts: a `list` where a `set` or `dict` belongs.

State the complexity of your solution without being asked: "this is O(n) time and O(k) memory, where k is the number of distinct paths". Then say what dominates in practice; for a log parser it's usually reading the file.

## The core data structures

| Structure | Python | Fast at | Slow at |
|---|---|---|---|
| Array / list | `list` | index access, append at the end | search, insert at the front |
| Hash map | `dict`, `Counter`, `defaultdict` | lookup, insert, count by key | ordering |
| Set | `set` | membership, deduplication | ordering |
| Queue / deque | `collections.deque` | add and remove at both ends | middle access |
| Heap | `heapq` on a list | smallest item, top k, merging sorted streams | search |
| Stack | `list` with `append`/`pop` | last in, first out | anything else |

## Patterns

### Hash map: remember what you've seen

Find two numbers that add up to a target. The nested loop is O(n²); a dict of values already seen makes it O(n):

```python
def two_sum(nums, target):
    seen = {}
    for i, n in enumerate(nums):
        if target - n in seen:
            return seen[target - n], i
        seen[n] = i
    return None
```

`two_sum([3, 9, 4, 7], 11)` returns `(2, 3)`. The same idea answers "have I seen this request ID before?" (idempotency), "which IPs appear in both logs?" (set intersection) and every "count by key" question.

### Sliding window: the busiest minute

Given sorted request timestamps in seconds, what's the most requests in any 60-second window? Keep two pointers; move the start forward whenever the window is too wide:

```python
def max_in_window(timestamps, window):
    best, start = 0, 0
    for end, t in enumerate(timestamps):
        while t - timestamps[start] >= window:
            start += 1
        best = max(best, end - start + 1)
    return best
```

For `[0, 10, 20, 59, 60, 61, 62, 200]` and a 60-second window the answer is 6 (from 10 to 62). Each pointer only moves forward, so it's O(n). Rate limiters and "alert if more than N errors in M minutes" are the same shape.

### Two pointers: merge sorted streams

Merging two sorted lists is a walk with one pointer in each:

```python
def merge_sorted(a, b):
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
```

### Heap: top k and merging many streams

A heap gives you the smallest item in O(1) and adds or removes in O(log n). Two uses come up constantly:

- **Top k** of n items in O(n log k): `heapq.nlargest(k, counts.items(), key=lambda kv: kv[1])`. With 10 million distinct paths and k = 10, that's much cheaper than sorting everything.
- **Merging k sorted files** (logs from k servers, each sorted by time) in O(n log k) with only k lines in memory: `heapq.merge(*streams)`. This is the classic "merge logs from 100 hosts that don't fit in memory" question.

### Stack: matching and nesting

Check whether brackets in a config are balanced. Push openers; on a closer, the top of the stack must be its partner:

```python
def balanced(text):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in text:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs and (not stack or stack.pop() != pairs[ch]):
            return False
    return not stack
```

`balanced('{"a": [1, (2)]}')` is True; `balanced("([)]")` is False.

### Binary search: halve the problem

Binary search finds a boundary in sorted data in O(log n). The SRE version is `git bisect`: versions are ordered, everything after the first bad one is bad, and you want the first bad one with as few (slow) tests as possible:

```python
def first_bad(versions, is_bad):
    lo, hi = 0, len(versions)
    while lo < hi:
        mid = (lo + hi) // 2
        if is_bad(versions[mid]):
            hi = mid
        else:
            lo = mid + 1
    return lo if lo < len(versions) else None
```

The test checks that finding version 613 among 1,000 takes at most 10 calls. For sorted timestamps, the standard library's `bisect` does the searching: `bisect_left(times, end) - bisect_left(times, start)` counts events in `[start, end)` in O(log n).

Off-by-one errors live here. Decide whether `hi` is inclusive or exclusive, write it in a comment, and test the edges: an empty list, all good, all bad.

### Graphs: dependencies and blast radius

Services and their dependencies form a **graph**. Two questions interviewers like:

**In what order should services start?** That's a topological sort. Kahn's algorithm: start with services that depend on nothing, and each time one starts, reduce the count of unmet dependencies for whatever needs it:

```python
def start_order(deps):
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
```

If some services never become ready, there's a cycle: `a` needs `b` and `b` needs `a`, which is also a real outage pattern (two services that can't cold-start because each waits for the other).

**If the database fails, what's affected?** That's a breadth-first search over the reversed edges ("who needs me?"), in `blast_radius` in the solutions file. BFS uses a queue and visits nearest neighbours first; depth-first search uses a stack (or recursion) and goes deep first. Either finds everything reachable; BFS also gives shortest paths in hops.

### Intervals: overlapping windows

Merge maintenance windows or outage periods: sort by start, then extend the last merged interval while the next one overlaps.

```python
def merge_intervals(intervals):
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out
```

`[[5, 8], [1, 3], [2, 4], [8, 9]]` becomes `[[1, 4], [5, 9]]`. O(n log n) for the sort. "Total minutes of downtime this month from overlapping incident records" is the same code plus a sum.

### Design a data structure: LRU cache

"Implement a cache with a size limit that evicts the least recently used item, with O(1) get and put." The classic answer is a hash map plus a doubly linked list; in Python, `OrderedDict` is exactly that:

```python
class LRUCache:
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
```

Be ready to explain the linked-list version if the interviewer says "without OrderedDict", and to discuss what changes with concurrency (a lock) or expiry (store a timestamp).

## How to practise

1. Learn one pattern at a time from this page, then do 5-10 problems that use it. [NeetCode's roadmap](https://neetcode.io/roadmap) groups problems by pattern; the "arrays and hashing", "two pointers", "sliding window", "stack", "binary search", "heap" and "graphs" sections cover most of what SRE loops ask.
2. Time-box each problem to 30-40 minutes. If you're stuck, read a solution, then redo it from scratch the next day.
3. Talk out loud as you go, as you would in the interview: restate the problem, give a brute force and its cost, then improve it.
4. Mix in the [practical problems](../../interview/coding-solutions.md); for many SRE roles they matter more.

## Exercises

1. Given a list of request IDs, return the first one that appears twice. What's the complexity of your solution?

   <details>
   <summary>Solution</summary>

   ```python
   def first_duplicate(ids):
       seen = set()
       for i in ids:
           if i in seen:
               return i
           seen.add(i)
       return None
   ```

   O(n) time and O(n) memory. The nested-loop version is O(n²) time and O(1) memory; sorting first is O(n log n) but loses "first".

   </details>

2. Find the 10 most frequent error messages in a log too big for memory, when the number of distinct messages does fit.

   <details>
   <summary>Solution</summary>

   Stream the file once into a `Counter` (O(n) time, O(d) memory for d distinct messages), then `counter.most_common(10)` or `heapq.nlargest`. If the distinct messages don't fit either, partition: hash each message to one of, say, 100 files, count each file separately (all copies of a message land in the same file), keep the top 10 from each and merge.

   </details>

3. You have 50 log files, each sorted by timestamp, totalling 200 GB. Produce one sorted file. Memory is 2 GB.

   <details>
   <summary>Solution</summary>

   A k-way merge with a heap: open all 50 files, push the first line of each onto a heap keyed by timestamp, repeatedly pop the smallest, write it, and push the next line from that file. Memory holds 50 lines plus I/O buffers; time is O(n log 50). `heapq.merge` does exactly this over file iterators, and `sort -m` does it on the command line.

   </details>

4. A deploy pipeline has stages with dependencies: `test` needs `build`, `deploy-eu` and `deploy-us` need `test`, `smoke` needs both deploys. Give a valid order and say which stages could run in parallel.

   <details>
   <summary>Solution</summary>

   `start_order({"test": ["build"], "deploy-eu": ["test"], "deploy-us": ["test"], "smoke": ["deploy-eu", "deploy-us"]})` gives `build, test, deploy-eu, deploy-us, smoke`. Stages that become ready at the same time can run in parallel: the two deploys. Processing Kahn's algorithm level by level (all currently ready nodes at once) gives the parallel groups.

   </details>

5. Write `count_in_range` without `bisect`, and test it on an empty list.

   <details>
   <summary>Solution</summary>

   Write a `lower_bound(a, x)` that returns the first index with `a[i] >= x` using the same loop as `first_bad` (with `is_bad` being `a[mid] >= x`), then return `lower_bound(a, end) - lower_bound(a, start)`. On an empty list `lo = hi = 0`, the loop doesn't run, and the result is 0.

   </details>

6. Your LRU cache is used by 16 threads and sometimes returns the wrong value under load. Why, and how do you fix it?

   <details>
   <summary>Solution</summary>

   `get` and `put` each do several operations on the `OrderedDict` (check, move, read, insert, evict), and another thread can run in between. Wrap each method's body in one `threading.Lock`. If the lock becomes a bottleneck, shard: N independent caches, each with its own lock, chosen by `hash(key) % N`.

   </details>

## Interview questions

1. What's the time complexity of looking up a key in a Python dict, and when does it get worse? `easy`

   <details>
   <summary>Answer</summary>

   O(1) on average: the key is hashed and the table is indexed directly. Worst case is O(n) when many keys collide into the same slots, which is rare with Python's hashing but can be forced by an attacker choosing keys for a hash function they can predict (Python randomises string hashing per process for that reason). Resizing makes an individual insert occasionally O(n), but amortised inserts stay O(1).

   </details>

2. Count unique visitors per day across 1 TB of logs. Walk through approaches and trade-offs. `medium`

   <details>
   <summary>Answer</summary>

   Exact: stream the logs, keep a set of visitor IDs per day; memory is proportional to unique visitors, which may not fit. Scale out by hashing visitor IDs into partitions processed separately, or run it as a MapReduce/Spark job keyed by (day, visitor). Approximate: HyperLogLog gives a count within about 1-2% using kilobytes per day and merges across machines, which is what most analytics systems use. The choice depends on whether the number feeds billing (exact) or a dashboard (approximate).

   </details>

3. Design a rate limiter that allows 100 requests per minute per user. `medium`

   <details>
   <summary>Answer</summary>

   Options: fixed window counters (a dict of user and minute to count; simple but allows bursts of 200 at a boundary), a sliding window log (a deque of timestamps per user, dropping old ones; exact, memory grows with the limit), or a token bucket (tokens refill at a steady rate up to a burst size; O(1) memory per user and the usual production choice). Across many servers, keep the state in Redis with atomic operations. The [worked solution](../../interview/coding-solutions.md) has tested code for all three.

   </details>

4. When would you choose BFS over DFS? `easy`

   <details>
   <summary>Answer</summary>

   BFS when you need the shortest path in an unweighted graph or the nearest matches first (fewest hops between services, everything within two hops of a failure), and when the graph is deep enough that recursion would overflow. DFS when you need to explore whole branches, detect cycles, or do a topological sort by finishing order, and when memory for a wide frontier would be a problem.

   </details>

5. You have a sorted array of a billion timestamps on disk. How do you find how many fall in a given hour? `medium`

   <details>
   <summary>Answer</summary>

   Two binary searches, for the first index at or after the start and the first at or after the end; the difference is the count. That's about 30 reads each, using seeks on the file if records are fixed-width, or an index of block offsets if not. No need to read the whole file. Databases and time series stores do the same thing with B-tree or block indexes.

   </details>

6. Detect whether a service dependency graph has a cycle and report one. `hard`

   <details>
   <summary>Answer</summary>

   Kahn's algorithm tells you a cycle exists when some nodes never reach zero unmet dependencies; the leftover nodes contain the cycle. To report one, run DFS with three colours (unvisited, in progress, done) and a parent map: reaching an in-progress node means you've found a back edge, and following parents from the current node back to it gives the cycle. O(V + E) either way.

   </details>

## Checkpoint: you can now

- State the Big-O of your code and pick the data structure that makes it fast.
- Recognise and code the hash map, sliding window, two pointer, heap, stack, binary search, graph and interval patterns.
- Implement an LRU cache and discuss making it thread-safe.
- Solve medium problems in 30-40 minutes while explaining your thinking.

**Next:** [the coding round](../../interview/rounds/coding.md) and the [worked practical problems](../../interview/coding-solutions.md).
