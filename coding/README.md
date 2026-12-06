# Coding solutions: code and tests

Worked Python solutions for the practical problems in the [coding round](../interview/rounds/coding.md). The walk-through for each one, with clarifying questions, trade-offs and follow-ups, is in [interview/coding-solutions.md](../interview/coding-solutions.md).

These are example solutions, not the only right answers. Try each problem yourself first.

## Run the tests

Needs Python 3.9 or newer and nothing else (the tests use the standard library `unittest`).

```bash
cd coding
python3 -m unittest discover -s tests -v
```

`pytest tests` works too if you have pytest installed. CI runs the suite on every pull request.

## Files

| File | Problem |
|---|---|
| [solutions/log_status.py](solutions/log_status.py) | Count HTTP status codes in an access log, streaming; top paths per minute; read over HTTP |
| [solutions/csv_merge.py](solutions/csv_merge.py) | Merge two CSVs on a key with conflict rules, sort by a computed field |
| [solutions/rate_limiter.py](solutions/rate_limiter.py) | Token bucket, per-key limiter, sliding-window log |
| [solutions/retry.py](solutions/retry.py) | Retry with exponential backoff, full jitter, a deadline and an idempotency guard |
| [solutions/idempotency.py](solutions/idempotency.py) | Idempotent payment handler with concurrent duplicates and expiry |
| [solutions/buffered_writer.py](solutions/buffered_writer.py) | Buffered writer (flush on size and on demand) and a ring buffer |
| [solutions/log_query.py](solutions/log_query.py) | Match a stream of log lines against registered queries with an inverted index |
| [solutions/router.py](solutions/router.py) | URL router with params, wildcards, precedence and middleware |
| [solutions/buggy_parser.py](solutions/buggy_parser.py) | Find-the-bugs: a broken log parser and its fix |
| [solutions/dsa.py](solutions/dsa.py) | Data structure and algorithm patterns: hash map, sliding window, two pointers, heaps, stack, binary search, topological sort, BFS, intervals, LRU cache ([walk-through](../path/2-intermediate/algorithms.md)) |
| [tests/test_solutions.py](tests/test_solutions.py) | 30 tests covering the interview problems |
| [tests/test_dsa.py](tests/test_dsa.py) | 11 tests for the algorithm patterns |
