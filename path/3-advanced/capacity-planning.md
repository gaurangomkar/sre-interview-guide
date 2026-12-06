# Capacity planning

> **Staff depth:** for what happens underneath and staff-level interview questions, see [capacity planning math](../4-staff/capacity-planning-math.md).

## What to understand

- **Forecast demand:** organic growth from historical trends, plus known events (launches, sales, seasonal peaks, marketing campaigns). Talk to the business; the graph won't tell you about next month's campaign.
- **Know your per-unit capacity:** load test to find how much one instance can handle at your latency SLO, not at 100% CPU.
- **Headroom:** enough spare to lose a failure domain (N+1 or N+2 zones) and absorb a spike, plus lead time to get more.
- **Lead time:** cloud instances take minutes; quota increases, reserved capacity and physical hardware take weeks or months.
- **Cost:** capacity you don't use is money. Right-size, autoscale, and know which costs scale with traffic.
- **Cold starts and caches:** if you scale out during a spike, new instances have cold caches and may make things worse at first.

Interview prompts in this area: a sharp scale-up (Google NALSD reports), lunch/dinner peaks at food-delivery companies, sale-day spikes at payments companies.

## Lab

One-page capacity plan for your app: current peak QPS, per-instance capacity at SLO (load test it), forecast for 12 months with one planned event, instances needed with N+1 across zones, and cost.

## Self-check questions

1. How do you find the real capacity of one instance? `hard`

   <details>
   <summary>Answer</summary>

   Load test one instance with production-like traffic and a realistic request mix, increase load step by step, and watch latency and errors, not only throughput. The real capacity is the load at which your latency SLO starts to fail, usually well before CPU hits 100%. Find which resource saturates first (CPU, memory, connections, a downstream dependency) and note the safe operating point with headroom below it. Recheck after big code changes.

   </details>

2. Traffic is expected to triple for a one-day event in six weeks. What do you do this week? `hard`

   <details>
   <summary>Answer</summary>

   Get the forecast in numbers (peak RPS, request mix, which flows). Measure current per-instance capacity and work out how much is needed at 3x plus headroom. Check every dependency, not only your service: databases, caches, third-party APIs and their rate limits, and cloud quotas, which can take weeks to raise. Request quota increases now. Plan load tests at the target level, decide on graceful degradation and load shedding in case the forecast is wrong, and schedule a change freeze and staffing for the day.

   </details>

3. Why might autoscaling not save you in a sudden spike? `hard`

   <details>
   <summary>Answer</summary>

   Scaling takes time: metrics lag, the autoscaler waits for its window, new nodes take minutes to boot, and apps need to warm caches and JIT. A spike can overwhelm you before new capacity arrives. It also doesn't help if the bottleneck is a database or a dependency that doesn't scale, if you hit quotas or `maxReplicas`, or if cold instances make latency worse at first. Keep headroom, pre-scale for known events, and shed load gracefully.

   </details>

## Links

- [SRE Workbook: managing load](https://sre.google/workbook/managing-load/).
- [SRE book: software engineering in SRE](https://sre.google/sre-book/software-engineering-in-sre/) (the Auxon capacity-planning case study).
