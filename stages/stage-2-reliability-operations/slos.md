# SLOs and error budgets

## What to understand

- **SLI** (indicator): a measurement of user experience, usually a ratio. *Good events / valid events.* For example, "HTTP requests to /checkout that return non-5xx in under 300 ms / all requests to /checkout".
- **SLO** (objective): a target for the SLI over a window. "99.9% of checkout requests are good, measured over 30 days."
- **SLA** (agreement): a contract with consequences, usually looser than the SLO.
- **Error budget:** 100% minus the SLO. At 99.9% over 30 days you can afford 0.1% bad requests, or about 43.2 minutes of full downtime.
- **Error-budget policy:** what happens when the budget runs out (freeze risky launches, shift effort to reliability). Without a policy, an SLO is just a dashboard. More in [Stage 4](../stage-4-senior-staff/reliability-strategy.md).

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

## Labs

1. Write down two CUJs for your app. For each, one availability SLI and one latency SLI, with the exact Prometheus query.
2. Set a 30-day SLO for each. Write one paragraph on why you chose that number.
3. Add recording rules for the error ratio over 5m, 30m, 1h, 6h and 3d.
4. Add the two paging alerts and the ticket alert above. Inject errors at different rates and check which alert fires and when it stops.
5. Build a budget dashboard: SLO, current SLI, budget remaining, burn rate.

## Self-check questions

1. 99.9% over 30 days. How many minutes of downtime?
2. Why not set the SLO to 100%?
3. Your service depends on three others, each at 99.9%. What's the best you can promise?
4. Explain burn rate. Why use two windows?
5. Where should you measure an availability SLI, and why?

## Links

- [SRE book: service level objectives](https://sre.google/sre-book/service-level-objectives/).
- [SRE Workbook: implementing SLOs](https://sre.google/workbook/implementing-slos/) and [alerting on SLOs](https://sre.google/workbook/alerting-on-slos/).
- [google-sre-skills](https://github.com/mawero83/google-sre-skills): agent playbooks including `sli-slo-design` and `alerting-on-slos`, useful as optional practice once you understand the material.
