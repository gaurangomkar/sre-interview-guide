# Lab 11: A retry storm that doesn't stop

**Runs on:** docker compose. **Time:** 45-60 minutes. **Practises:** retry amplification, metastable failure, retry budgets, deadline propagation.

## The story

The backend had a 20-second slowdown: a dependency got slow, then recovered. The backend has been healthy for minutes since. But the client's success rate is still near zero, and the backend is busier than it has ever been.

## Start

```bash
./setup.sh                # healthy for 10 s, 20 s slowdown, then back to normal
watch -n2 curl -s localhost:9000/
```

### Symptoms

- `success_rate` near 0.04 and `attempts_per_request` near 4, well after the trigger is gone.
- The backend's own latency per request is back to 40 ms.
- Restarting nothing makes it recover on its own.

### Your task

Get the client's success rate back above 95% without making the backend faster or adding capacity, then run `./check.sh`. You can change the client's and backend's policy in `control/policy.json`; read `app/client.py` and `app/backend.py` to see what the options do.

<details>
<summary>Hint</summary>

The client sends 60 requests a second with a 250 ms timeout and up to 4 attempts, retrying immediately. The backend can serve about 100 a second. Work out what happens to the offered load when every request times out, and what the backend spends its time on when the requests in its queue have already been abandoned by the client.

```bash
docker compose exec backend wget -qO- http://127.0.0.1:8080/stats
cat control/policy.json
```

</details>

<details>
<summary>Solution</summary>

During the slowdown, requests time out and each one is retried 3 more times, so 60 requests a second become up to 240 attempts a second against a backend that can do 100. The backend's queue fills with requests the client has already given up on, and it serves them anyway, so every response arrives too late. After the trigger is gone, the overload sustains itself: that's a **metastable failure**.

`./solution.sh` writes:

```json
{"attempts": 3, "backoff": true, "retry_budget": 0.1, "drop_expired": true}
```

- `retry_budget: 0.1`: retries limited to 10% of requests over a 10-second window, so load can only grow by 10% when things fail.
- `backoff`: exponential backoff with jitter between attempts.
- `drop_expired`: the client sends its deadline in a header and the backend drops requests whose deadline has already passed instead of doing useless work. The `/stats` endpoint on the backend shows the `dropped` count climbing while the queue drains.
- Fewer attempts.

Success climbs back above 95% within about 30 seconds. Removing only the trigger never fixes it, which is the lesson.

In real life: retry budgets in the client library (or the mesh), retries at one layer only, deadline propagation (gRPC does it natively), and load shedding at the server. See [distributed systems: retries and metastable failures](../../path/4-staff/distributed-systems-at-scale.md#metastable-failures).

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Turn on only one of the four settings at a time. Which ones are enough on their own?
- Read the [metastable failures paper](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s11-bronson.pdf).
