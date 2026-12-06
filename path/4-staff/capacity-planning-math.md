# Capacity planning math

The [advanced capacity planning page](../3-advanced/capacity-planning.md) covers forecasting, headroom and load testing. Staff interviews expect you to do the arithmetic out loud: how many instances, how much headroom per zone, why latency falls apart at 85% utilisation, and how big a connection pool needs to be. This page is the maths you should be able to do without a calculator, plus where it stops being reliable.

## How it works underneath

### Little's law

- **L = λW**: the average number of items in a system equals the arrival rate times the average time each spends inside. It holds for any stable system, whatever the arrival or service distribution ([Little's law](https://en.wikipedia.org/wiki/Little%27s_law)).
- Uses you'll need:
  - **Concurrency:** 2,000 requests per second × 50 ms average latency = 100 requests in flight. If each needs a thread or a database connection, that's your minimum pool size across the fleet, before any headroom.
  - **Latency from a pool limit:** a pool of 20 connections with 10 ms queries can do at most 20 / 0.010 = 2,000 queries per second. Past that, requests queue.
  - **Queue time:** 5,000 messages in a queue drained at 500 per second means a new message waits about 10 seconds.
- When latency rises during an incident, concurrency rises with it at the same arrival rate. That's why slow dependencies exhaust thread pools: 2,000 RPS × 50 ms = 100 in flight, but 2,000 RPS × 2 s = 4,000 in flight.

### Utilisation and the latency knee

- For the simplest queue (one server, random arrivals, random service times, the M/M/1 model), the average time in the system is **service time / (1 − utilisation)** ([M/M/1 queue](https://en.wikipedia.org/wiki/M/M/1_queue)).

| Utilisation | Average time in system (× service time) |
| ----------- | --------------------------------------- |
| 50%         | 2×                                      |
| 70%         | 3.3×                                    |
| 80%         | 5×                                      |
| 90%         | 10×                                     |
| 95%         | 20×                                     |

- Real systems aren't M/M/1, but the shape holds: latency grows slowly, then very fast. Tail latency rises sooner than the mean. Marc Brooker's [post on utilisation](https://brooker.co.za/blog/2021/08/05/utilization.html) walks through why a small efficiency gain can disappear into queueing.
- Many servers sharing one queue (a load balancer over a pool) tolerate higher utilisation than one server, because a request waits only if all of them are busy. That's one reason big pools run hotter than small ones.
- The useful number isn't "CPU at 100%". It's the throughput at which your latency SLO starts to fail, found by load testing.

### Scaling isn't linear

- The **Universal Scalability Law** models throughput with N nodes or threads as C(N) = N / (1 + α(N − 1) + βN(N − 1)), where α is **contention** (queueing on a shared resource, like Amdahl's serial fraction) and β is **coherency** (the cost of keeping nodes in agreement). With β > 0, throughput eventually goes **down** as you add nodes ([USL](https://www.perfdynamics.com/Manifesto/USLscalability.html)).
- In practice: measure throughput at 1, 2, 4, 8 instances (or threads), fit α and β, and see where adding more stops helping. Shared locks, a single database primary, or chatty cache invalidation are the usual sources.

### Headroom for failure

- Google's rule: provision so peak traffic is handled with the **largest two** instances (or failure domains) unavailable, one planned and one unplanned: **N + 2** ([SRE book, service best practices](https://sre.google/sre-book/service-best-practices/)).
- Zone maths. If you need to survive losing a zone, the remaining zones must carry the full peak:

| Zones | Max safe share of capacity used at peak (survive 1 zone loss) | Survive 2 zone losses |
| ----- | ------------------------------------------------------------- | --------------------- |
| 2     | 50%                                                           | not possible          |
| 3     | 67%                                                           | 33%                   |
| 4     | 75%                                                           | 50%                   |
| 6     | 83%                                                           | 67%                   |

- "Capacity" here means the load where you still meet the SLO, not the hardware maximum. If an instance meets the SLO up to 70% CPU, three zones at peak should sit at no more than 0.67 × 70% ≈ 47% CPU.
- Failover isn't instant. Autoscaling in the surviving zones needs time, so either keep that headroom running or know how long you can survive on load shedding while it scales.

### Forecasting and lead time

- Forecast **organic** growth (adoption) and **inorganic** growth (launches, campaigns, events) separately; the forecast must reach beyond the lead time to get capacity ([SRE book introduction](https://sre.google/sre-book/introduction/)).
- Check old forecasts against what happened, and load test rather than trust last quarter's ratio of machines to QPS ([service best practices](https://sre.google/sre-book/service-best-practices/)).
- Lead times differ by layer: pods in seconds, nodes in minutes, cloud quota increases in days, reserved capacity or hardware in weeks or months. Your plan is only as fast as the slowest layer you need to grow.
- Google moved to **intent-based capacity planning** (Auxon): teams state requirements ("N+2 in each continent, latency under X") and a solver works out where to put resources ([software engineering in SRE](https://sre.google/sre-book/software-engineering-in-sre/)).

### Autoscaling maths

- The Kubernetes HPA computes `desiredReplicas = ceil(currentReplicas × currentMetricValue / desiredMetricValue)`, every 15 seconds by default, and skips changes within a 0.1 tolerance ([HPA docs](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)).
- Utilisation is measured against **requests**, not limits. A pod requesting 500m and using 400m is at 80%.
- Scaling down is damped with a stabilisation window (the docs' example uses 300 s) so the replica count doesn't flap.
- The HPA reacts to load you already have. For a step change (a sale starting at 09:00), pre-scale, because metrics lag, nodes take minutes, and new pods start with cold caches.

### Bin packing and cost

- In Kubernetes, the scheduler packs by **requests**, so the gap between requests and real usage is paid-for, unused capacity. Fleet efficiency = used / requested, and requested / allocatable.
- Big pods fragment nodes: a 7-CPU pod can't land on a node with 6 free CPUs spread across smaller gaps. Keep a range of node sizes or limit pod sizes.
- Overcommit (limits above requests) raises efficiency but means a busy node can throttle or OOM-kill pods; see [cgroups and QoS](linux-internals.md#cgroups-v2).

## Debug commands and what to look for

| Question | Command or query | What to look for |
| -------- | ---------------- | ---------------- |
| What's one instance's real capacity? | Open-loop load test at stepped rates: `vegeta attack -rate=500/s -duration=5m` or a k6 `constant-arrival-rate` scenario | The rate where p99 or errors break the SLO, and which resource saturates first |
| Is the load generator lying? | Use open-loop tools (wrk2, vegeta, k6 arrival-rate) | Closed-loop tools slow down when the server does, hiding queueing ("coordinated omission", see [wrk2](https://github.com/giltene/wrk2)) |
| How much concurrency is in flight? | Little's law from metrics: `sum(rate(http_requests_total[5m])) * avg latency` vs pool sizes | In-flight close to the thread or connection pool size |
| How far from the knee are we? | Utilisation vs p99 latency scatter over a week | p99 starting to climb at a lower utilisation than last quarter |
| Are we wasting requested capacity? | `sum(rate(container_cpu_usage_seconds_total[5m])) / sum(kube_pod_container_resource_requests{resource="cpu"})` | Low ratios (lots of paid-for idle) or ratios near 1 (no burst room) |
| Will a zone loss hurt? | Peak utilisation per zone × zones / (zones − 1) | Above your SLO-safe utilisation |
| Do we have quota? | Cloud quota dashboards or CLI, e.g. `aws service-quotas list-service-quotas --service-code ec2` | Usage within a few weeks' growth of the limit |

## Failure scenarios

1. **Zone loss overloads survivors.** Three zones at 75% of safe capacity each. One fails; the other two get 112%, latency spikes, retries add more, and the incident spreads. Fix: plan at no more than 67% of safe capacity per zone for three zones, and have load shedding ready.
2. **Pool exhaustion from a slow dependency.** A dependency goes from 50 ms to 2 s. By Little's law, in-flight requests go up 40×, threads run out, and the service stops answering even its health checks. Fix: timeouts set from the latency budget, bulkheads per dependency, concurrency limits.
3. **Autoscaler can't save a step change.** Traffic triples in a minute at a ticket sale. HPA reacts after metrics catch up, new nodes take minutes, and cold pods are slow. Fix: pre-scale before known events, keep warm headroom, use queueing or a waiting room.
4. **Load test measured the wrong thing.** A closed-loop test showed 10,000 RPS at good latency, because the tool sent fewer requests when the server slowed. Production fell over at 6,000. Fix: open-loop load at fixed arrival rates, production-like request mix and data.
5. **Adding instances made it slower.** All instances share one database primary or a global lock. Past a point, contention and coordination dominate (USL β > 0). Fix: measure scaling, shard the bottleneck, reduce cross-node coordination.
6. **Quota is the real limit.** Plenty of budget, but the cloud account hits its instance or IP quota during a scale-out. Fix: track quotas like capacity, raise them ahead of forecasts, and alert at a percentage of each limit.

## Interview questions

1. A service handles 3,000 RPS at 40 ms average latency. Each request holds one database connection for its whole duration. How many connections do you need?

   <details>
   <summary>Answer</summary>

   Little's law: 3,000 × 0.040 = 120 connections in use on average across the fleet. Pools should cover peaks and latency spikes, so I'd size for peak RPS and the p99 latency, say 4,000 × 0.1 = 400, then check that the database can accept that many connections in total. If it can't, the real fix is to hold the connection only for the query, not the whole request, or put a pooler in front of the database. With 20 instances, that's 20 per instance as a starting point, with a queue timeout so requests fail fast when the pool is empty.

   </details>

2. Why do you target 50–70% utilisation instead of 90%?

   <details>
   <summary>Answer</summary>

   Queueing. In a simple single-server model, average time in system is service time / (1 − utilisation): 2× at 50%, 5× at 80%, 10× at 90%, and the tail grows faster than the mean. Real systems have bursty arrivals, so the knee comes earlier. On top of that you need headroom to lose a zone, absorb a spike, and cover the time before autoscaling responds. The exact target comes from load testing where the SLO breaks, then multiplying by your failure-domain factor (67% for three zones).

   </details>

3. You run in three zones. How do you size for a zone failure?

   <details>
   <summary>Answer</summary>

   The surviving two zones must carry the full peak, so each zone at peak can use at most two-thirds of its SLO-safe capacity. If load tests show an instance meets the SLO up to 1,000 RPS, and peak is 60,000 RPS, I need 60 instances' worth in two zones, so 30 per zone, 90 in total, running at 667 RPS each at peak. Then check that dependencies (databases, caches, quotas) in each zone can take 1.5× their normal share, because that's what happens on failover.

   </details>

4. How do you find the real capacity of a service before a 5× launch?

   <details>
   <summary>Answer</summary>

   Open-loop load tests at fixed arrival rates with production-like request mix and data, stepping up until the latency SLO or error rate breaks. Record which resource saturates first. Test the whole path, including dependencies at their projected load, not one service in isolation. Then measure scaling: does 2× instances give 2× throughput? If not, fit a scalability model to find the contention point. Finally, verify the plan with a production test (dark traffic or a gradual ramp) because staging rarely has production's data shape.

   </details>

5. The finance team says the Kubernetes bill is too high. Where do you look?

   <details>
   <summary>Answer</summary>

   Requests vs usage first: the scheduler packs by requests, so over-requested pods waste nodes. Compare usage to requests per workload and right-size the worst offenders (with VPA recommendations or a usage report). Then node-level packing: allocatable vs requested per node, fragmentation from oversized pods, and daemonset overhead on small nodes. Then idle capacity: non-production clusters running at night, over-provisioned headroom beyond the N+1 target. Finally pricing: reserved capacity or savings plans for the baseline, spot for tolerant batch work. Protect the zone-failure headroom; that isn't waste.

   </details>

6. Explain why adding more instances made throughput go down.

   <details>
   <summary>Answer</summary>

   Something shared got worse with each node. The Universal Scalability Law captures it: contention (α) makes returns diminish, and coherency costs (β) grow with N², so throughput eventually falls. Examples: every instance invalidating every other's cache; a single database row used as a counter or lock; a gossip or membership protocol whose traffic grows with cluster size; connection counts to a shared database. I'd confirm with a scaling test at several sizes and look for the shared resource's saturation metrics.

   </details>

7. How do you forecast capacity for the next 12 months?

   <details>
   <summary>Answer</summary>

   Split organic and inorganic. Organic: fit a trend to the busiest-hour peak of the main demand driver (not averages), per region, and turn it into resources with load-tested ratios. Inorganic: get the launch and marketing calendar from product teams and model each event's expected peak. Add failure-domain headroom and a buffer for forecast error. Compare against lead times: anything that takes months (hardware, reserved capacity, quota) must be ordered from the forecast now. Review monthly against actuals and adjust; if forecasts keep missing, the method needs fixing, not just the numbers.

   </details>

8. A queue-based worker system has 50,000 messages backed up. Workers process 200 per second. Product asks when it'll be caught up.

   <details>
   <summary>Answer</summary>

   It depends on the arrival rate. If new messages arrive at 150 per second, the backlog drains at 200 − 150 = 50 per second: 50,000 / 50 = 1,000 seconds, about 17 minutes. If arrivals are at 200 per second, it never catches up. I'd answer with that formula and then the options: add workers (if the downstream can take it), prioritise fresh messages over old ones if freshness matters more, or drop messages that are no longer useful. And check that new workers won't overload whatever the workers call.

   </details>

9. When does autoscaling make an incident worse?

   <details>
   <summary>Answer</summary>

   When the bottleneck is downstream: more pods mean more connections and requests to a database that's already saturated. When the metric is wrong: scaling on CPU while the service is blocked on I/O. When scale-out brings cold pods that are slower and fail health checks, getting killed and replaced. When it hits quotas or `maxReplicas` mid-incident. And when scaling down too fast after a spike leaves you short for the next wave. Fixes: scale on a metric that tracks saturation (concurrency, queue depth), cap scale-out by downstream capacity, warm-up and slow start, and damped scale-down.

   </details>

## Links

- [Little's law](https://en.wikipedia.org/wiki/Little%27s_law), [M/M/1 queue](https://en.wikipedia.org/wiki/M/M/1_queue)
- Marc Brooker: [Latency sneaks up on you](https://brooker.co.za/blog/2021/08/05/utilization.html)
- Neil Gunther: [Universal Scalability Law](https://www.perfdynamics.com/Manifesto/USLscalability.html)
- Google SRE book: [service best practices](https://sre.google/sre-book/service-best-practices/), [introduction](https://sre.google/sre-book/introduction/), [software engineering in SRE (Auxon)](https://sre.google/sre-book/software-engineering-in-sre/)
- [Kubernetes HPA](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)
- Load testing: [k6](https://grafana.com/docs/k6/latest/), [vegeta](https://github.com/tsenart/vegeta), [wrk2](https://github.com/giltene/wrk2)
