# Monitoring basics

Part of the [observability track](../../tracks/observability.md). **Prerequisites:** [Linux](linux.md) and [networking](networking.md). **Time:** 4-6 hours with the labs.

Before Prometheus queries and SLOs, you need the basic idea: something should tell you a service is broken before a user does, and it should tell you in a way that helps you find out why. This page covers one host and one service. The [observability](../2-intermediate/observability.md) page in the intermediate tier builds on it.

## What to understand

### Two questions

The SRE book puts it simply: "Your monitoring system should address two questions: what's broken, and why?" The "what" is the symptom users feel (errors, slow pages). The "why" is the cause (a full disk, a dead database). Page on symptoms. Use causes to debug. ([SRE book, chapter 6](https://sre.google/sre-book/monitoring-distributed-systems/))

### Black-box and white-box

- **Black-box:** test the service from outside, the way a user would. An HTTP check every minute that expects a 200 within a second is the simplest useful monitor you can build.
- **White-box:** look at numbers the system reports about itself: request counts, error counts, queue lengths, CPU, memory, disk.

You want both. A black-box check tells you users are hurting. White-box data tells you where to look.

### Host signals worth knowing cold

| Signal | Where to see it | Why it matters |
|---|---|---|
| CPU use and load average | `uptime`, `top`, `vmstat 1` | load above core count means work is queueing |
| Memory and swap | `free -m`, `vmstat 1` | swapping makes everything slow; OOM kills end processes |
| Disk space and inodes | `df -h`, `df -i` | either one at 100% stops writes |
| Disk latency | `iostat -xz 1` | high `await` means slow storage, not slow code |
| Network errors | `ip -s link`, `ss -s` | drops and retransmits look like random slowness |
| Service health | `systemctl status`, `journalctl -u <svc>` | is it running, and what did it log before it died? |

### The four golden signals

Latency, traffic, errors and saturation. If you can only measure four things about a user-facing service, measure these. The SRE book explains each one in the same chapter. You'll go deeper on them, and on RED and USE, in the intermediate tier.

### Logs

- On a systemd host, `journalctl -u nginx --since "10 min ago"` and `journalctl -p err -b` cover most first looks.
- Application logs usually live in `/var/log/<app>/`. Check rotation (`logrotate`) or they'll fill the disk.
- In containers, apps should log to stdout and stderr and let the runtime collect them ([Docker logging](https://docs.docker.com/engine/logging/)).

### Alerts

- Every page should mean "a human needs to act now". The SRE book: "Every page should be actionable."
- Alert on what users feel (error rate, latency, a failed uptime check), not on "CPU is 80%".
- Send the rest to a ticket queue or a dashboard.
- Prometheus has a short page on the same ideas: [alerting practices](https://prometheus.io/docs/practices/alerting/).

## Labs

1. Install [node_exporter](https://github.com/prometheus/node_exporter) on your beginner-tier VM and point a local Prometheus at it ([guide](https://prometheus.io/docs/guides/node-exporter/)). Find CPU, memory, disk and network in the metrics it exposes.
2. Write a black-box check in Bash or Python: request your app's URL with a timeout, print `UP` or `DOWN` with the response time, and exit non-zero on failure. Run it from cron every minute and log the result.
3. Run `stress-ng --cpu 4 --timeout 60` and watch the CPU and load graphs move. Then fill the disk and watch `df` and the disk graph.
4. Stop your app with `systemctl stop` and see how long it takes your check to notice. Then work out how long it would take a user to notice.
5. Do [lab 02](../../labs/02-disk-full-inodes/) and ask yourself which monitor would have caught each part before the app broke.

## Self-check questions

1. What's the difference between a symptom and a cause? Which one should page someone? `easy`

   <details>
   <summary>Answer</summary>

   A symptom is what users experience: errors, timeouts, slow pages. A cause is why: a full disk, a crashed database, a bad deploy. Page on symptoms, because they always matter and there are few of them. Causes are many and not all of them hurt users (a disk at 90% with plenty of room left may be fine), so they belong on dashboards and in tickets, and you use them while debugging.

   </details>

2. Your uptime check says the site is fine, but users say it's broken. How can that happen? `medium`

   <details>
   <summary>Answer</summary>

   The check may test the wrong thing: a static health endpoint that returns 200 even when the database is down, the home page when the broken part is login or checkout, or one region when users in another are affected. It may run from inside the same network, so it misses DNS, TLS or CDN problems. Or its timeout is long enough that "slow" still passes. Fix it by checking a real user path from outside, with a sensible timeout.

   </details>

3. A host has load average 12 on 4 cores. Is that bad? `medium`

   <details>
   <summary>Answer</summary>

   It means about 12 tasks are, on average, running or waiting. On Linux that includes tasks in uninterruptible sleep (usually waiting on disk or NFS), so it's not only CPU. Check `vmstat 1`: a high `r` column means CPU queueing; a high `b` column and high `wa` point at I/O. Whether it's "bad" depends on whether users are seeing slow responses. Load alone isn't a page.

   </details>

4. Why shouldn't you page on "CPU above 80%"? `easy`

   <details>
   <summary>Answer</summary>

   Plenty of healthy systems run hot on purpose, batch jobs spike CPU for a while, and high CPU doesn't always mean users are affected. You'd get woken up for nothing, and people learn to ignore alerts that cry wolf. Page on user-facing symptoms like error rate or latency. Keep CPU on a dashboard, and maybe as a ticket if it stays high long enough to threaten capacity.

   </details>

## Checkpoint: you can now

- Tell symptoms from causes, and black-box from white-box monitoring.
- Name the host signals and the four golden signals, and read them on a dashboard.
- Say which conditions deserve a page and which a ticket.

**Next:** [Prometheus hands-on](../2-intermediate/prometheus-hands-on.md).

## Links

- [SRE book, chapter 6: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)
- [Prometheus: first steps](https://prometheus.io/docs/introduction/first_steps/)
- [journalctl manual](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)
