# Observability

## What to understand

### Which signal answers which question

| Question | Signal |
|---|---|
| Is it broken right now, and how badly? | metrics |
| What exactly happened to this request? | logs, traces |
| Where in the call chain did the time go? | traces |
| What changed? | deploy/config events on the same timeline |

### Frameworks

- **Four golden signals** (SRE book): latency, traffic, errors, saturation.
- **RED** for request-driven services: rate, errors, duration.
- **USE** for resources: utilisation, saturation, errors ([Brendan Gregg](https://www.brendangregg.com/usemethod.html)).

### Metrics and Prometheus

- Counter (only goes up; use `rate()`), gauge, histogram, summary.
- Use histograms for latency so you can compute percentiles across instances. Averages hide the slow tail.
- PromQL you should be able to write: request rate, error ratio, p99 from a histogram, "which pods are using the most memory".

```promql
# error ratio over 5 minutes
sum(rate(http_requests_total{code=~"5.."}[5m]))
  /
sum(rate(http_requests_total[5m]))

# p99 latency
histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))
```

- **Cardinality:** every unique label combination is a separate time series. Putting user IDs, request IDs or full URLs in labels can take down your monitoring. Keep labels bounded.

### Logs

- Structured (JSON) with consistent fields: timestamp, level, service, trace ID, request ID.
- Log the decision, not every line. Sample noisy paths.
- Don't log secrets or personal data.

### Traces

- A trace is a tree of spans across services for one request. Propagate context (W3C `traceparent`).
- Sampling: head-based (decide at the start) is cheap; tail-based (decide after seeing errors/latency) keeps the interesting ones but needs a collector that buffers.
- Link logs and metrics to traces with the trace ID (exemplars).

### OpenTelemetry

- Vendor-neutral APIs/SDKs plus the **Collector**, which receives, processes (batch, filter, sample, redact) and exports telemetry to whatever backend you use.
- Zero-code/eBPF instrumentation exists and is getting better ([OpenTelemetry eBPF instrumentation](https://opentelemetry.io/docs/zero-code/obi/)), but it won't know your business semantics; you'll still add spans and attributes by hand where they matter.

### Alerting principles

- Alert on symptoms users feel (errors, latency, SLO burn), not causes (CPU, disk at 80%). Causes go on dashboards and tickets.
- Every page should be actionable and urgent. If the response is "wait and see", it shouldn't page.

## Labs

1. Instrument your app with an OpenTelemetry SDK: a request counter, a latency histogram, and spans for the handler and the database call.
2. Run the OTel Collector; export metrics to Prometheus and traces to Jaeger or Tempo.
3. Write the error-ratio and p99 queries above against your app.
4. Add a label with an unbounded value (a request ID) and watch series count explode. Remove it.
5. Find one slow request via an exemplar or trace ID in a log line.

## Self-check questions

1. Why not alert on CPU?
2. Why use histograms for latency instead of averages?
3. How would you trace one payment through five services?
4. What is cardinality and how does it hurt you?
5. Head vs tail sampling?

## Links

- [SRE book: monitoring distributed systems](https://sre.google/sre-book/monitoring-distributed-systems/).
- [Prometheus docs](https://prometheus.io/docs/introduction/overview/), especially [naming](https://prometheus.io/docs/practices/naming/) and [alerting](https://prometheus.io/docs/practices/alerting/) practices.
- [OpenTelemetry docs](https://opentelemetry.io/docs/) and [Collector](https://opentelemetry.io/docs/collector/).
- [Grafana docs](https://grafana.com/docs/grafana/latest/).
