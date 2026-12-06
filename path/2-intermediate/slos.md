# SLOs and error budgets

Part of the [SLOs track](../../tracks/slos.md). **Prerequisites:** [monitoring basics](../1-beginner/monitoring-basics.md); [Prometheus hands-on](prometheus-hands-on.md) helps for the alerting part. Arithmetic with percentages is the only maths needed. **Time:** 6-8 hours with the exercises.

## What to understand

- **SLI** (indicator): a measurement of user experience, usually a ratio. *Good events / valid events.* For example, "HTTP requests to /checkout that return non-5xx in under 300 ms / all requests to /checkout".
- **SLO** (objective): a target for the SLI over a window. "99.9% of checkout requests are good, measured over 30 days."
- **SLA** (agreement): a contract with consequences, usually looser than the SLO.
- **Error budget:** 100% minus the SLO. At 99.9% over 30 days you can afford 0.1% bad requests, or about 43.2 minutes of full downtime.
- **Error-budget policy:** what happens when the budget runs out (freeze risky launches, shift effort to reliability). Without a policy, an SLO is just a dashboard. More in the [advanced tier](../3-advanced/reliability-strategy.md).

### Picking SLIs

- Measure as close to the user as you can: load balancer logs or client-side measurements beat server metrics.
- Start from critical user journeys (CUJs), not from what's easy to measure.
- Typical SLI types: availability, latency, freshness (for data pipelines), correctness, durability.
- Don't aim for 100%. Users can't tell 99.99% from 100% when their own network is worse than that, and chasing it stops you shipping.

### The numbers

| SLO | Allowed downtime per 30 days | per year (365 d) |
|---|---|---|
| 99% | 7.2 hours | 3.65 days |
| 99.5% | 3.6 hours | 1.83 days |
| 99.9% | 43.2 minutes | 8.76 hours |
| 99.95% | 21.6 minutes | 4.38 hours |
| 99.99% | 4.32 minutes | 52.6 minutes |
| 99.999% | 25.9 seconds | 5.26 minutes |

Work: 30 days = 43,200 minutes. 0.1% of that is 43.2.

**Composite availability:** if a request needs services A and B in series, and each is 99.9%, the best you can expect is 0.999 × 0.999 ≈ 99.8%. Redundant copies in parallel improve it: two independent 99% replicas give 1 − 0.01² = 99.99% (if failures really are independent, which they often aren't).

### A worked example, start to finish

A checkout service gets an average of 50 requests a second. The team agrees an SLO: 99.9% of checkout requests succeed, measured over 30 days.

1. **Requests in the window:** 50 × 86,400 seconds × 30 days = 129,600,000.
2. **Error budget:** 0.1% of that is 129,600 failed requests. That's the number of failures the team can "spend" in 30 days.
3. **An incident:** a bad deploy makes 10% of requests fail for 20 minutes. Failed requests: 20 × 60 × 50 × 0.1 = 6,000, which is 4.6% of the month's budget.
4. **Burn rate during the incident:** the error ratio divided by the budgeted ratio, 0.10 / 0.001 = 100. At 100 times the sustainable rate, the whole 30-day budget would be gone in 30 × 24 / 100 = 7.2 hours.
5. **When does the 14.4x page fire?** It needs the error ratio over both the last hour and the last 5 minutes above 14.4 × 0.1% = 1.44%. The 5-minute window crosses that within the first minute. The 1-hour window averages in the previous good 50 minutes, so it crosses 1.44% once t × 10% / 60 > 1.44%, at about 8.6 minutes. The page goes out roughly 9 minutes in, having spent about 2% of the monthly budget, which is what the 14.4x / 1-hour rule is designed to do.
6. **After the rollback:** the 5-minute window drops below the threshold within about 5 minutes, so the alert resolves even though the 1-hour window stays high for a while. That's what the short window is for.

The same reasoning works for any SLO. Get comfortable doing it with round numbers in your head; interviewers ask for it.

### Burn-rate alerting

Burn rate is how fast you're spending the budget relative to the SLO. A burn rate of 1 uses exactly the whole budget over the window. A burn rate of 14.4 on a 30-day window spends 2% of the budget in one hour.

The [SRE Workbook](https://sre.google/workbook/alerting-on-slos/) recommends starting with:

| Budget spent | Long window | Short window | Burn rate | Action |
|---|---|---|---|---|
| 2% | 1 hour | 5 minutes | 14.4 | page |
| 5% | 6 hours | 30 minutes | 6 | page |
| 10% | 3 days | 6 hours | 1 | ticket |

The short window makes the alert stop firing soon after the problem is fixed. Both windows must be over the threshold.

```promql
# page: 14.4x burn over 1h AND 5m, for a 99.9% SLO
(
  job:slo_errors_per_request:ratio_rate1h{job="app"} > (14.4 * 0.001)
and
  job:slo_errors_per_request:ratio_rate5m{job="app"} > (14.4 * 0.001)
)
```

### How SLIs, budgets and alerts fit together

```mermaid
flowchart TD
    J[Critical user journey] --> S[SLI<br>good events / valid events]
    S --> O[SLO<br>e.g. 99.9% over 30 days]
    O --> B[Error budget<br>0.1% = about 43 minutes or 1 in 1,000 requests]
    B --> R{Burn rate}
    R -- "14.4x over 1h and 5m" --> P[Page]
    R -- "6x over 6h and 30m" --> P
    R -- "1x over 3d and 6h" --> K[Ticket]
    B --> Q{Budget left this window?}
    Q -- yes --> V[Ship features, take planned risk]
    Q -- no --> W[Freeze risky changes,<br>spend time on reliability]
```

The SLO sets the budget. Burn-rate alerts decide when a human is needed. The error-budget policy decides what the team does when the budget runs out, and that part needs agreement from product, not just SRE.

## Labs

1. Write down two CUJs for your app. For each, one availability SLI and one latency SLI, with the exact Prometheus query.
2. Set a 30-day SLO for each. Write one paragraph on why you chose that number.
3. Add recording rules for the error ratio over 5m, 30m, 1h, 6h and 3d.
4. Add the two paging alerts and the ticket alert above. Inject errors at different rates and check which alert fires and when it stops.
5. Build a budget dashboard: SLO, current SLI, budget remaining, burn rate.

## Exercises

1. What's the error budget in minutes for 99.95% over 28 days?

   <details>
   <summary>Solution</summary>

   28 × 1,440 = 40,320 minutes. 0.05% of that is 20.16 minutes.

   </details>

2. A service handles 10 million requests a month with a 99.9% SLO. By day 10, 6,500 requests have failed. How much budget is left, and what's the average burn rate so far?

   <details>
   <summary>Solution</summary>

   Budget: 10,000 failures. 6,500 used is 65%, leaving 35%. A third of the window has passed, so the burn rate is 0.65 / (10/30) = 1.95: at this pace the budget runs out around day 15. Worth a ticket and a look at what's eating it, not a page.

   </details>

3. A request goes through three services in series at 99.95%, 99.9% and 99.99%. What availability can you promise at most, and how many minutes a month is that?

   <details>
   <summary>Solution</summary>

   0.9995 × 0.999 × 0.9999 ≈ 0.9984, about 99.84%. That's roughly 69 minutes of unavailability per 30 days, before your own failures. Promising 99.9% on top of these would mean promising better than your dependencies allow, unless you add caching, retries to redundant replicas, or graceful degradation.

   </details>

4. Your latency SLI is "requests served in under 250 ms". In the last hour, 48,500 requests were valid and the `le="0.25"` histogram bucket counted 48,210 of them. What's the SLI, and does it meet a 99.5% latency SLO?

   <details>
   <summary>Solution</summary>

   48,210 / 48,500 ≈ 99.40%. That's below 99.5% for this hour. One bad hour doesn't break a 30-day SLO, but it's a burn rate of (1 − 0.9940) / 0.005 ≈ 1.2, so if it continued all month you'd miss. Note the SLI threshold must match a histogram bucket boundary, or you can't compute it exactly.

   </details>

5. What fraction of a 30-day budget does an alert at 6x burn over 6 hours represent, and why is it a page rather than a ticket?

   <details>
   <summary>Solution</summary>

   6 × 6 hours / 720 hours = 5% of the budget. It's a page because at 6x the whole budget lasts 5 days; waiting until Monday on a Friday evening would spend most of it. The 1x-over-3-days rule is a ticket because there's time to fix it in working hours.

   </details>

6. Draft a one-paragraph error-budget policy for a team whose product manager wants to keep shipping weekly.

   <details>
   <summary>Example answer</summary>

   "If the 30-day error budget for any tier-1 SLO is exhausted, the team pauses feature releases for that service, except security fixes and changes that improve reliability, until the rolling 30-day SLI is back above target. If a single incident consumes more than 20% of the budget, it gets a postmortem with at least one action item prioritised in the next sprint. If the budget is consistently unspent for a quarter, the team reviews whether the SLO is too loose or whether it can take more risk, such as faster rollouts. The SRE lead and the product manager both sign off on this policy and review it every quarter." The point is that it's agreed in advance, triggered by numbers, and owned by both product and engineering.

   </details>

## Self-check questions

1. 99.9% over 30 days. How many minutes of downtime? `easy`

   <details>
   <summary>Answer</summary>

   30 days x 24 x 60 = 43,200 minutes, and 0.1% of that is 43.2 minutes.

   </details>

2. Why not set the SLO to 100%? `easy`

   <details>
   <summary>Answer</summary>

   You can't reach it (users' networks, phones and ISPs aren't 100% reliable, so they can't tell 100% from 99.99%), and trying costs a huge amount while freezing all change, because every deploy is a risk. An SLO below 100% gives an error budget you can spend on releases and experiments. The target should be the level where users stop noticing or caring.

   </details>

3. Your service depends on three others, each at 99.9%. What's the best you can promise? `medium`

   <details>
   <summary>Answer</summary>

   If you need all three for every request and they fail independently: 0.999^3 is about 0.997, so roughly 99.7% before any failures of your own. To promise more, reduce hard dependencies: cache, degrade gracefully when one is down, call them asynchronously, or add redundancy.

   </details>

4. Explain burn rate. Why use two windows? `medium`

   <details>
   <summary>Answer</summary>

   Burn rate is how fast you're using the error budget compared to the rate that would use exactly all of it by the end of the window. Burn rate 1 uses the budget in exactly 30 days; 14.4 uses 2% of a 30-day budget in an hour. Two windows: the long one (1 hour) makes sure the problem is significant and not a blip, and the short one (5 minutes) makes sure it's still happening, so the alert resets soon after you fix it. See the [SRE Workbook chapter](https://sre.google/workbook/alerting-on-slos/) and [lab 07](../../labs/07-slo-burn-alerting/).

   </details>

5. Where should you measure an availability SLI, and why? `medium`

   <details>
   <summary>Answer</summary>

   As close to the user as you can while still having good data. Load balancer logs or metrics are a common choice: they see every request, including ones where your app crashed or never answered. Measuring in the app misses failures in front of it. Client-side measurement (RUM, synthetic probes) is closest to the user but noisier. Often you use load balancer data for the SLO and synthetics to cover low-traffic periods.

   </details>

## Checkpoint: you can now

- Define an SLI as good events over valid events for a real user journey, and choose where to measure it.
- Turn an SLO into an error budget in minutes and in requests, in your head.
- Calculate burn rates and explain multi-window, multi-burn-rate alerts, including when one fires.
- Write an error-budget policy and explain why product has to agree to it.

**Next:** [lab 07](../../labs/07-slo-burn-alerting/) replaces a noisy alert with a burn-rate alert, then [reliability strategy](../3-advanced/reliability-strategy.md).

## Links

- [SRE book: service level objectives](https://sre.google/sre-book/service-level-objectives/).
- [SRE Workbook: implementing SLOs](https://sre.google/workbook/implementing-slos/) and [alerting on SLOs](https://sre.google/workbook/alerting-on-slos/).
- [google-sre-skills](https://github.com/mawero83/google-sre-skills): agent playbooks including `sli-slo-design` and `alerting-on-slos`, useful as optional practice once you understand the material.
