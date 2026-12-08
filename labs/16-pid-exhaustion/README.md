# Lab 16: PID exhaustion

**Runs on:** docker compose. **Time:** 30 minutes. **Practises:** the pids cgroup, threads as tasks, `docker stats`, what "can't fork" looks like, unbounded concurrency.

## The story

The orders API started returning empty replies about a minute after a routine restart. Memory and CPU are low. When you try to get a shell in the container to look around, the shell itself fails. Nobody changed the API code today, but the audit team did a deploy on their side.

## Start

```bash
./setup.sh
curl -s 'localhost:8094/order?id=1'
```

Wait a minute before you start looking.

### Symptoms

- `curl` gets `Empty reply from server` (curl exit code 52) on most orders.
- `docker compose logs api` shows `RuntimeError: can't start new thread`.
- `docker compose exec api sh -c 'ls | wc -l'` may fail with `Cannot fork`.
- `docker stats` shows CPU near zero and memory around 20 MB.

### Your task

Find which limit the API hit, why it hit it, fix it, and run `./check.sh`.

<details>
<summary>Hint 1</summary>

Look at the PIDS column in `docker stats --no-stream`. On Linux every thread is a task with its own ID, and the pids cgroup counts threads as well as processes. Then read the limit and the failure counter. `cat` is a single exec with no fork, so it works even when a shell pipeline won't:

```bash
docker compose exec api cat /sys/fs/cgroup/pids.max /sys/fs/cgroup/pids.current /sys/fs/cgroup/pids.events
```

`pids.events` counts how many times a fork or thread start was refused at the limit.

</details>

<details>
<summary>Hint 2</summary>

You can't fork inside the container, so look from the host. Every thread is a directory under `/proc/<pid>/task`, and the network namespace can be entered with `nsenter`:

```bash
pid=$(docker inspect -f '{{.State.Pid}}' lab-pids-api-1)
sudo ls /proc/$pid/task | wc -l
sudo nsenter -t "$pid" -n ss -tn
```

Where are all those connections going, and what are the threads doing with them? Read `audit()` in `app/server.py`.

</details>

<details>
<summary>Solution</summary>

`pids.current` is 64, the same as `pids.max`, and `pids.events` shows `max` climbing. There are about 60 threads, and `ss` shows about 60 established connections to the audit service on port 7100.

Every order starts a new thread to send an audit record, and each thread waits for an ack with no timeout. The audit sink is listening but never accepting. The kernel still completes the TCP handshake into the listen backlog, so `connect()` succeeds, the record is sent into the socket buffer, and `recv()` waits for ever. At 2 orders a second the threads use up the 64-task limit in about 30 seconds. After that the HTTP server can't start a thread for the next connection, so the connection is closed without a reply. Your `docker exec` shell needs a task slot too, which is why it fails.

Nothing changed in the API. A slow dependency, unbounded concurrency and a missing timeout turned into an outage.

`./solution.sh` replaces thread-per-event with one worker thread fed by a bounded queue, adds a 2-second timeout to the audit call, and drops (and counts) events when the queue is full. The API stays at 2 tasks. Audit records are lost while the sink is down, which is a business decision to raise: if audit records must not be lost, write them to local disk and replay them, but still don't block requests on them.

What to say in an interview:

- **Mitigate first:** restarting the container frees the tasks for about 30 seconds. Raising `pids_limit` buys a few more minutes. Neither fixes it while the sink is stuck.
- **Every network call needs a timeout,** and every queue or pool needs a bound. "Do it in the background" without either just moves the pile-up somewhere you aren't watching.
- **Know the limits that apply:** the cgroup `pids.max` (container), `RLIMIT_NPROC` (per user, `ulimit -u`), `kernel.threads-max` and `kernel.pid_max` (whole machine). Kubernetes sets a per-pod limit with the kubelet's `podPidsLimit`.
- **Detection:** alert on `pids.current / pids.max` and on the thread count your runtime reports, not only CPU and memory.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Change `pids_limit` to 256 and time how long the API lasts. Then change the audit sink to accept and answer after 1 second, and see whether the original code survives.
- Compare with the [SSH and PID exhaustion scenario](../../interview/google/troubleshooting.md#scenario-2-you-cant-ssh-to-a-machine) in the Google troubleshooting page, where the same failure hits a whole machine.
