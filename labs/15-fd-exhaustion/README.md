# Lab 15: File descriptor exhaustion

**Runs on:** docker compose. **Time:** 30 minutes. **Practises:** `/proc/<pid>/fd`, `/proc/<pid>/limits`, socket states, finding a leak on an error path.

## The story

The profile API was fine after its deploy this morning. An hour later, profile requests started failing with 502s, slowly at first and then more than half of them. The health check is still green, so nothing restarted it. The cache team says their side is healthy and "only sheds a bit of load".

## Start

```bash
./setup.sh
curl -s 'localhost:8093/profile?user=1'
curl -s localhost:8093/stats
```

Wait a minute before you start looking. The leak needs time to fill the table.

### Symptoms

- Some profile requests return `{"error": "cache busy, retry"}` (503), which is expected. After a minute, many return 502 with `[Errno 24] Too many open files`.
- `docker compose logs api` shows `lookup failed: [Errno 24] Too many open files`.
- `/healthz` still answers most of the time.
- CPU and memory look normal.

### Your task

Find which resource ran out, prove where it leaks, fix it, and run `./check.sh`.

<details>
<summary>Hint 1</summary>

Errno 24 is `EMFILE`: this process hit its own `RLIMIT_NOFILE`. Count what it has open and compare with the limit.

```bash
docker compose exec api sh -c 'ls /proc/1/fd | wc -l; grep "open files" /proc/1/limits'
```

Run the count twice, 10 seconds apart. Is it going up?

</details>

<details>
<summary>Hint 2</summary>

Find out what kind of descriptors they are, and what state the sockets are in. The image has no `ss` or `lsof`, so read `/proc` directly. The fourth column of `/proc/net/tcp` is the state in hex: `01` is ESTABLISHED, `06` is TIME_WAIT, `08` is CLOSE_WAIT.

```bash
docker compose exec api sh -c 'ls -l /proc/1/fd | grep -c socket'
docker compose exec api sh -c 'awk "NR>1{print \$4}" /proc/net/tcp | sort | uniq -c'
```

CLOSE_WAIT means the other side closed the connection and this process never called `close()`. Which code path skips the close? Compare the `in_flight` number in `/stats` with the `errors` number.

</details>

<details>
<summary>Solution</summary>

The process has close to 256 descriptors open, its limit is 256, and nearly all are sockets in CLOSE_WAIT to the cache on port 7000. `in_flight` in `/stats` grows by one every time the cache answers `ERR busy`, in step with the 503 count.

The bug is in `lookup()` in `app/server.py`:

```python
s = socket.create_connection(("cache", 7000), timeout=2)
IN_FLIGHT.append(s)
...
if reply.startswith("ERR"):
    raise CacheBusy(reply)      # returns early: never removed, never closed
IN_FLIGHT.remove(s)
s.close()
```

On the "busy" path the function raises before it closes the socket, and the `IN_FLIGHT` list keeps a reference so the garbage collector never closes it either. The cache closes its end after each reply, so the kernel moves the socket to CLOSE_WAIT and keeps it there until the process closes it. About 30% of requests leak one descriptor each. Under 20 requests a second the table fills in a minute or two. After that every new `connect()` fails with EMFILE, so most profile requests fail. `/healthz` opens nothing new beyond the accepted connection, so it keeps passing whenever a descriptor happens to be free. That is why nothing restarted the service.

`./solution.sh` puts the socket in a `with` block and removes it from `IN_FLIGHT` in a `finally`, then restarts the API with the fixed copy. The count stays at about 4.

What to say in an interview:

- **Mitigate first:** a restart frees every descriptor and buys you an hour. Say that it's a mitigation and that the leak will come back.
- **Raising the limit** (for example `LimitNOFILE=` in a systemd unit, or `ulimits` in compose) only delays the next outage if the count grows without bound. It's the right fix when the count is flat but too high for the limit.
- **CLOSE_WAIT that piles up is almost always a bug in your own process,** because only your process can move a socket out of CLOSE_WAIT. TIME_WAIT is normal and the kernel cleans it up.
- **Detection:** alert on `process_open_fds / process_max_fds` (the Prometheus client libraries export both), and make health checks test a real dependency path or at least report descriptor headroom.
- **Code review:** look for any early return or raise between opening a resource and closing it. Context managers (`with`, `defer` in Go, try-with-resources in Java) remove the whole class of bug.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Run `./setup.sh` again and watch `ls /proc/1/fd | wc -l` climb. Work out the leak rate from the cache's 30% busy rate and the load rate, and check your estimate against the numbers.
- Change `nofile` in `compose.yaml` to 1024. How long before it breaks now? What does that tell you about raising the limit as a fix?
- Read the [Linux deep dive on `read()` and `write()`](../../interview/google/linux-deep-dives.md#5-read-the-same-file-twice-write-and-crash) and the [troubleshooting scenarios](../../interview/google/troubleshooting.md).
