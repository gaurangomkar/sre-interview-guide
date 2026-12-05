# Lab 07: Noisy alert and SLO burn-rate alerting

**Runs on:** docker compose with Prometheus and Grafana. **Time:** 1-2 hours. **Practises:** recognising a bad alert, writing SLI recording rules, multiwindow burn-rate alerts.

## The story

You've joined a team whose on-call gets paged for checkout several times an hour. Most pages resolve on their own before anyone opens a laptop. The service's SLO is 99% of checkout requests succeeding over 30 days. You've been asked to fix the alerting.

## Start

```bash
./setup.sh
```

Then open:

- Prometheus alerts: <http://localhost:9090/alerts>
- Grafana dashboard: <http://localhost:3000/d/checkout-slo-lab> (no login)

Leave it running for five minutes before you start. A load generator sends about 8-10 requests a second, and 0.5% of them fail.

You can change the service's behaviour while it runs:

```bash
echo 0.3 > control/error_rate   # 30% of requests fail
echo 0.005 > control/error_rate # back to the baseline
echo 200 > control/latency_ms   # add 200 ms to every request
```

## Symptoms

- `CheckoutAny500` (severity `page`) goes firing, resolves, and fires again, over and over.
- On the dashboard, the error ratio sits around 0.5%, comfortably under the 1% the SLO allows.

## Your task

1. Explain why `CheckoutAny500` is a bad page. Use numbers.
2. Replace it in `prometheus/rules.yml` with SLO-based burn-rate alerts. Reload with `curl -X POST http://localhost:9090/-/reload` and check <http://localhost:9090/rules>.
3. Run `./check.sh`. It confirms the noisy alert is gone, that nothing pages at baseline, and that a page fires within 4 minutes of a 50% error rate (it injects that itself and puts the baseline back afterwards).

Because nobody wants to wait an hour per experiment, use windows 12 times shorter than the real ones: 5 minutes instead of 1 hour, 30 seconds instead of 5 minutes, and so on. Say so in a comment in your rules file.

<details>
<summary>Hint 1: why the alert is bad</summary>

At about 8 requests a second, that's roughly 480 a minute. At 0.5% errors, how many 500s a minute is that? The alert fires when there's at least one in the last minute. How much of the 1% budget is actually being used?

</details>

<details>
<summary>Hint 2: the shape of a burn-rate alert</summary>

Burn rate = observed error ratio / error ratio the SLO allows. With a 99% SLO, the budget is 1%, so 14.4% errors is a burn rate of 14.4.

Chapter 5 of the [SRE Workbook](https://sre.google/workbook/alerting-on-slos/) recommends paging on 14.4x over 1 hour (with a 5-minute short window), paging on 6x over 6 hours (30-minute short window), and a ticket on 1x over 3 days (6-hour short window). Both windows must be over the threshold for the alert to fire. The long window gives significance; the short one makes the alert stop soon after the problem stops.

Start with recording rules for the error ratio over each window you need, for example:

```yaml
- record: checkout:error_ratio:rate5m
  expr: sum(rate(http_requests_total{job="checkout",code=~"5.."}[5m])) / sum(rate(http_requests_total{job="checkout"}[5m]))
```

</details>

<details>
<summary>Solution</summary>

**Why `CheckoutAny500` is bad.** About 480 requests a minute at 0.5% is around 2.4 errors a minute, so almost every one-minute window contains a 500. It pages constantly, but the service is only using half its budget: burn rate 0.5. At that rate a 30-day budget lasts 60 days. Nobody needs to wake up. The alert measures "an error happened", not "users are being hurt faster than we agreed to accept". It will train people to ignore pages, which is worse than having no alert.

**What to page on instead.** [solution/rules.yml](solution/rules.yml) has a complete answer:

- Recording rules for the error ratio over 30s, 2m30s, 5m, 30m and 6h.
- `CheckoutErrorBudgetFastBurn` (page): 5m and 30s windows both above 14.4 x 1%.
- `CheckoutErrorBudgetBurn` (page): 30m and 2m30s windows both above 6 x 1%.
- `CheckoutErrorBudgetSlowBurn` (ticket): 6h and 30m windows both above 1 x 1%.

Load it with `./solution.sh`, then try:

- `echo 0.3 > control/error_rate`: a page fires within a few minutes. Set it back to 0.005 and watch the alert resolve as the short window recovers.
- `echo 0.02 > control/error_rate`: that's a burn rate of 2. No page. With real data the ticket alert would open after enough of the 6-hour window had filled up.

Why 14.4? With 30-day budgets, burning at 14.4x for 1 hour uses 14.4 / 720 = 2% of the month's budget. 6x for 6 hours uses 5%. 1x for 3 days uses 10%. The [error budget cheat sheet](../../interview/cheatsheets/error-budget-math.md) has the arithmetic.

**Lab quirk:** when Prometheus has less history than a rule's window, `rate()` uses what it has. On a lab that's only been up for ten minutes, the "30m" window behaves like a 10-minute one, so the 6x alert can fire before the 14.4x one. With real retention that doesn't happen.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Add a latency SLO: 99% of requests faster than 100 ms. Use the histogram buckets (`http_request_duration_seconds_bucket{le="0.1"}`), then test it with `echo 200 > control/latency_ms`.
- Add an "error budget remaining" panel to the dashboard for a 30-day window.
- Read the multiwindow section of the Workbook chapter again and explain to someone why a single 1-hour window at 14.4x is slow to reset.
- Background: [stages/stage-2-reliability-operations/slos.md](../../stages/stage-2-reliability-operations/slos.md).
