# Lab 17: A dead DNS server that adds 5 seconds

**Runs on:** docker compose. **Time:** 30 minutes. **Practises:** `/etc/resolv.conf`, glibc resolver timeouts, timing each step of a request, glibc vs musl.

## The story

Since the network team pushed a new resolver config this morning, every quote takes just over 5 seconds. No request fails. The price service's own latency graph is flat at 2 ms. The quote API's code hasn't changed in a month.

## Start

```bash
./setup.sh
time curl -s 'localhost:8095/quote?sku=abc'
```

### Symptoms

- Every `/quote` takes 5.0x seconds, and the response says `upstream_ms` is about 5010.
- `/healthz` is instant.
- The price service answers in a few milliseconds when you call it directly.
- No errors in any log.

### Your task

Find where the 5 seconds go, fix it, and run `./check.sh`.

<details>
<summary>Hint 1</summary>

A delay that is the same every time, and a round number, is usually a timeout firing, not slow work. Split the upstream call into its steps (name lookup, connect, request) and time each one from inside the API container:

```bash
docker compose exec api python -c '
import socket, time
t = time.time(); socket.getaddrinfo("prices", 8000); print("lookup", round(time.time() - t, 3))
t = time.time(); socket.create_connection(("10.253.53.10", 8000)).close(); print("connect", round(time.time() - t, 3))'
```

`10.253.53.10` is the price service's fixed address in this lab. Time `docker compose exec api getent hosts prices` too.

</details>

<details>
<summary>Hint 2</summary>

```bash
docker compose exec api cat /etc/resolv.conf
```

How does the glibc resolver use a list of nameservers? What happens when the first one never answers? `man 5 resolv.conf` has the defaults for `timeout` and `attempts`.

</details>

<details>
<summary>Solution</summary>

The lookup takes 5 seconds and the connect takes under a millisecond. `resolv.conf` lists `10.253.53.53` first and Docker's embedded DNS (`127.0.0.11`) second. The first server receives the queries but never answers: no reply, no ICMP error, nothing. glibc sends the query to the first server, waits its default `timeout` of 5 seconds, then tries the next server, which answers at once. glibc doesn't remember that the first server is dead, so every lookup in every process pays the 5 seconds again. `getent hosts` can take 10 seconds, because it looks up the IPv6 and IPv4 addresses one after the other and each pays the timeout.

`./solution.sh` mounts a `resolv.conf` with the dead server removed and `options timeout:1 attempts:2`, then restarts the API. Quotes drop to a few milliseconds.

The fixes, from quickest to best:

- **Remove or reorder the dead server.** The real fix, along with finding out why the network team's config listed a server that doesn't answer.
- **`options timeout:1`** cuts the penalty to 1 second while you sort it out. **`options rotate`** spreads queries across the servers, so some of them still pay the timeout. Neither is a fix.
- **Cache lookups** in the application or run a local caching resolver, so one slow lookup doesn't sit in front of every request.
- **Monitor DNS from the client side:** time `getaddrinfo` in your service, or probe each listed nameserver. The price service's latency graph was never going to show this.

Not every resolver behaves like this. musl libc (Alpine images) sends the query to all listed nameservers at once and takes the first answer, so the same `resolv.conf` costs nothing there. On this setup, `python:3.12-alpine` resolves `prices` in about 35 ms while `python:3.12-slim` takes 5 seconds. That's a good thing to know when "it works in the Alpine image" comes up. In Kubernetes, the well-known 5-second DNS delays ([kubernetes#56903](https://github.com/kubernetes/kubernetes/issues/56903)) have a different cause: a conntrack race drops one of the parallel A and AAAA queries, and glibc waits its 5-second timeout before retrying.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Edit `resolv.conf` to add `options timeout:2 attempts:1` and predict the quote time before you test it.
- Rerun the timing with `python:3.12-alpine` and the original `resolv.conf` (see the Solution) and compare.
- Read the [DNS deep dive](../../interview/google/linux-deep-dives.md#8-dns-end-to-end-and-where-it-breaks) in the Google Linux page.
