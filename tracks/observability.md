# Observability track: zero to staff

From "how would we know it's broken?" to running metrics, logs and traces for a large organisation. Observability is how every other track's systems get debugged, so it's worth doing early.

**Total time:** roughly 6-8 weeks part-time from zero; 2-3 weeks for steps 5-8 if you already run Prometheus.
**You need:** Docker; kind for lab 07.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Linux fundamentals](../path/1-beginner/linux.md) and [networking](../path/1-beginner/networking.md) | 1 | see those pages |
| 2 | [Monitoring basics](../path/1-beginner/monitoring-basics.md) | 1 | 4-6 h |
| 3 | [Prometheus hands-on](../path/2-intermediate/prometheus-hands-on.md) | 2 | 6-8 h |
| 4 | [Observability: metrics, logs, traces, OpenTelemetry](../path/2-intermediate/observability.md) | 2 | 8-10 h |
| 5 | [SLOs](../path/2-intermediate/slos.md) and [lab 07: noisy alert and SLO burn](../labs/07-slo-burn-alerting/README.md) | 2 | 8-10 h |
| 6 | [Lab 12: Prometheus cardinality explosion](../labs/12-tsdb-cardinality/README.md) | 4 | 1 h |
| 7 | [Observability at scale](../path/4-staff/observability-at-scale.md) | 4 | 15-20 h |
| 8 | [Lab 08: CPU throttling](../labs/08-cpu-throttling/README.md) and [lab 09: memory pressure](../labs/09-memory-pressure/README.md): symptoms default dashboards miss | 4 | 3-4 h |

## Step by step

### 1. Linux and networking

- **Prerequisites:** none; these are the [Linux](linux.md) and [networking](networking.md) tracks' early steps.
- **You'll learn:** what CPU, memory, disk and network signals mean on a host.
- **Checkpoint:** you can explain load average, the page cache and TCP retransmits.

### 2. Monitoring basics

- **Prerequisites:** step 1.
- **You'll learn:** symptoms versus causes, black-box and white-box monitoring, host signals, golden signals, what deserves a page.
- **Checkpoint:** the page's self-check questions.

### 3. Prometheus hands-on

- **Prerequisites:** step 2, Docker and [Python from zero](../path/1-beginner/python-from-zero.md).
- **You'll learn:** the exposition format, counters and histograms, `rate`, `sum by`, error ratios, `histogram_quantile` and its limits, recording rules, alerts from pending to firing.
- **Checkpoint:** the page's six exercises against the running stack.

### 4. Observability

- **Prerequisites:** step 3.
- **You'll learn:** which signal answers which question, RED and USE, structured logs, traces and context propagation, OpenTelemetry and the Collector, alerting principles.
- **Checkpoint:** an app instrumented with OpenTelemetry, with one slow request found from a trace ID in a log line.

### 5. SLOs and lab 07

- **Prerequisites:** step 4.
- **You'll learn:** SLIs, SLOs, error budgets, burn rates, multi-window alerts.
- **Checkpoint:** lab 07's `check.sh` passes, and you can say when a 14.4x alert fires for a given incident.

### 6. Lab 12

- **Prerequisites:** step 5.
- **You'll practise:** finding and fixing a cardinality explosion before Prometheus runs out of memory.
- **Checkpoint:** `check.sh` passes, and you can name the label that caused it from Prometheus's own TSDB statistics.

### 7. Observability at scale

- **Prerequisites:** step 6.
- **You'll learn:** what a series costs, TSDB internals, scaling past one server, remote write, native histograms and exemplars, log pipelines, monitoring the monitoring, alerting at scale.
- **Checkpoint:** design a metrics and logging platform for 2,000 services with a budget, and say what fails first.

### 8. Labs 08 and 09

- **Prerequisites:** step 7.
- **You'll practise:** CPU throttling at low utilisation and memory pressure without OOM kills, both invisible on default dashboards.
- **Checkpoint:** both `check.sh` scripts pass, and you've added the metric that would have caught each.

## You've finished the track when

- You can instrument a service and write the queries and alerts its SLOs need.
- You know which signal to reach for and how each can mislead you.
- You can keep a metrics platform's cost and cardinality under control at scale.
