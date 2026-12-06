# Prometheus hands-on

Part of the [observability track](../../tracks/observability.md). **Prerequisites:** [monitoring basics](../1-beginner/monitoring-basics.md), [Python from zero](../1-beginner/python-from-zero.md) and Docker. **Time:** 6-8 hours with the exercises.

[Monitoring basics](../1-beginner/monitoring-basics.md) explains what to watch; [observability](observability.md) explains metrics, logs and traces and how to choose between them. This page is the bridge: you run Prometheus against a small instrumented service, read raw metrics, write the PromQL queries every SRE interview expects, and watch an alert go from pending to firing. All output below is real, from Prometheus 3.16.0, node_exporter 1.13.1 and prometheus-client 0.26.0, about eight minutes after starting the stack.

## The setup

Four containers: a Python web service with metrics, a load generator, node_exporter for host metrics, and Prometheus scraping both every 5 seconds. Make a directory with these files.

`app/app.py`, a service whose `/orders` endpoint is usually fast, sometimes slow (300 ms, a quarter of the time) and fails 5% of the time:

```python
"""A tiny web service with Prometheus metrics: /orders is slow and fails sometimes."""
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

REQUESTS = Counter("http_requests_total", "HTTP requests", ["path", "code"])
LATENCY = Histogram(
    "http_request_duration_seconds", "Request latency", ["path"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5],
)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            body = generate_latest()
            self.send_response(200)
            self.send_header("Content-Type", CONTENT_TYPE_LATEST)
            self.end_headers()
            self.wfile.write(body)
            return
        start = time.perf_counter()
        if self.path == "/orders":
            time.sleep(random.choice([0.02, 0.03, 0.04, 0.3]))
            code = 500 if random.random() < 0.05 else 200
        elif self.path == "/health":
            code = 200
        else:
            code = 404
        self.send_response(code)
        self.end_headers()
        LATENCY.labels(self.path if code != 404 else "other").observe(time.perf_counter() - start)
        REQUESTS.labels(self.path if code != 404 else "other", str(code)).inc()

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("", 8000), Handler).serve_forever()
```

`app/load.py` sends about 10-20 requests a second:

```python
import random
import time
import urllib.request

while True:
    path = random.choice(["/orders"] * 8 + ["/health"] * 2)
    try:
        urllib.request.urlopen(f"http://app:8000{path}", timeout=2).read()
    except Exception:
        pass
    time.sleep(0.05)
```

`app/Dockerfile`:

```dockerfile
FROM python:3.13-slim
RUN pip install --no-cache-dir prometheus-client==0.26.0
COPY app.py load.py /
```

`prometheus.yml`:

```yaml
global:
  scrape_interval: 5s
rule_files: [rules.yml]
scrape_configs:
  - job_name: app
    static_configs: [{targets: ["app:8000"]}]
  - job_name: node
    static_configs: [{targets: ["node:9100"]}]
```

`rules.yml`, one recording rule and one alert:

```yaml
groups:
  - name: app
    rules:
      - record: job:http_requests:rate5m
        expr: sum by (job) (rate(http_requests_total[5m]))
      - alert: HighErrorRatio
        expr: |
          sum(rate(http_requests_total{code=~"5.."}[5m]))
            / sum(rate(http_requests_total[5m])) > 0.02
        for: 5m
        labels:
          severity: page
        annotations:
          summary: "More than 2% of requests are failing"
```

`compose.yaml`:

```yaml
name: promdemo
services:
  app:
    build: app
    command: ["python", "/app.py"]
  load:
    build: app
    command: ["python", "/load.py"]
  node:
    image: prom/node-exporter:v1.13.1
  prometheus:
    image: prom/prometheus:v3.16.0
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./rules.yml:/etc/prometheus/rules.yml:ro
    ports: ["127.0.0.1:19090:9090"]
```

Start it with `docker compose up -d --build`, open <http://localhost:19090>, and check the configuration with Prometheus's own tool:

```text
$ docker compose exec prometheus promtool check config /etc/prometheus/prometheus.yml
Checking /etc/prometheus/prometheus.yml
  SUCCESS: 1 rule files found
 SUCCESS: /etc/prometheus/prometheus.yml is valid prometheus config file syntax
```

Run `promtool check rules` on rule files in CI; a typo in an alert expression otherwise fails silently.

## What Prometheus actually scrapes

Prometheus pulls a plain-text page from each target. Here's part of the app's `/metrics`:

```text
http_requests_total{code="200",path="/orders"} 1436.0
http_requests_total{code="500",path="/orders"} 90.0
http_requests_total{code="200",path="/health"} 378.0
http_request_duration_seconds_bucket{le="0.01",path="/orders"} 0.0
http_request_duration_seconds_bucket{le="0.025",path="/orders"} 395.0
http_request_duration_seconds_bucket{le="0.05",path="/orders"} 1135.0
http_request_duration_seconds_bucket{le="0.1",path="/orders"} 1135.0
http_request_duration_seconds_bucket{le="0.25",path="/orders"} 1135.0
http_request_duration_seconds_bucket{le="0.5",path="/orders"} 1526.0
http_request_duration_seconds_bucket{le="1.0",path="/orders"} 1526.0
http_request_duration_seconds_bucket{le="2.5",path="/orders"} 1526.0
http_request_duration_seconds_bucket{le="+Inf",path="/orders"} 1526.0
http_request_duration_seconds_count{path="/orders"} 1526.0
http_request_duration_seconds_sum{path="/orders"} 151.58434371705516
```

Read it like this:

- A **metric name** plus a set of **labels** identifies one **time series**. `http_requests_total{code="500",path="/orders"}` is one series; each distinct combination of label values is another.
- **Counters** (`_total`) only go up, and reset to zero when the process restarts. The raw value (1,436 since the app started) is almost never what you want; you want how fast it's growing.
- A **histogram** is a set of counters, one per bucket, each counting observations less than or equal to its `le` ("less than or equal") bound, plus `_count` and `_sum`. 1,135 of 1,526 requests took 50 ms or less; none took between 50 ms and 250 ms; all took 500 ms or less.
- A **gauge** goes up and down (temperature, queue depth, memory in use). node_exporter exports many.

The [Prometheus data model docs](https://prometheus.io/docs/concepts/data_model/) and [metric types](https://prometheus.io/docs/concepts/metric_types/) cover the rest.

## PromQL, one query at a time

Run these in the web UI's query box, or with `curl -s --get --data-urlencode 'query=...' localhost:19090/api/v1/query`. The results below drop the `instance` label to save space.

**Is everything being scraped?** `up` is 1 for each target that answered its last scrape:

```text
up{job="node"} => 1
up{job="app"} => 1
```

`up == 0` is the first alert most teams write.

**Requests per second.** `rate()` takes a counter over a time range and gives the per-second increase, handling counter resets:

```text
rate(http_requests_total[5m])
code="200" job="app" path="/orders" => 4.6556
code="500" job="app" path="/orders" => 0.2937
code="200" job="app" path="/health" => 1.2501
```

`[5m]` is a **range**: use at least four times the scrape interval so each window has enough samples. `increase(x[5m])` is `rate` multiplied by the window, "how many in the last 5 minutes": `increase(http_requests_total{code="500"}[5m])` returned 88.2 (not a whole number, because Prometheus extrapolates to the window edges).

**Aggregating.** `sum by (label)` adds series together, keeping only the labels you name:

```text
sum by (code) (rate(http_requests_total[5m]))
code="200" => 5.9061
code="500" => 0.2938
```

Always `rate` first, then `sum`. Summing raw counters from several processes and then taking the rate breaks when any one of them restarts.

**Error ratio.** The query behind most availability SLIs:

```text
sum(rate(http_requests_total{code=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
{} => 0.0474
```

`=~` is a regex match. 4.7% of requests are failing (the app fails 5% of `/orders`, and `/health` never fails).

**Latency percentiles from a histogram:**

```text
histogram_quantile(0.5, sum by (le) (rate(http_request_duration_seconds_bucket{path="/orders"}[5m])))
{} => 0.0377
histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{path="/orders"}[5m])))
{} => 0.4904
```

Keep `le` in the `by` clause; the function needs the buckets. Look closely at the p99: 490 ms. The slow requests in this app take 300 ms, never 490. `histogram_quantile` only knows that the 99th percentile falls between the 250 ms and 500 ms bucket boundaries, and interpolates linearly inside the bucket. Percentiles from histograms are estimates, as precise as your bucket layout. Put bucket boundaries at the thresholds you care about.

**A latency SLI without estimation.** If the SLO is "requests served in under 250 ms", divide the bucket at that boundary by the total:

```text
sum(rate(http_request_duration_seconds_bucket{path="/orders",le="0.25"}[5m])) / sum(rate(http_request_duration_seconds_count{path="/orders"}[5m]))
{} => 0.7405
```

74% of `/orders` requests are under 250 ms, which matches the app: a quarter of requests sleep 300 ms. This is exact, which is why latency SLOs are usually written as "fraction of requests faster than X".

**Host metrics.** node_exporter's CPU time counters, turned into a utilisation fraction:

```text
1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m]))
{} => 0.261
```

## Recording rules

A **recording rule** evaluates an expression on a schedule and stores the result as a new series. Use them to precompute expensive queries for dashboards and to build SLO alert windows. After a few minutes:

```text
job:http_requests:rate5m{job="app"} => 4.8144
sum by (job) (rate(http_requests_total[5m])) => 6.2028
```

The two differ because rules are evaluated every `evaluation_interval` (1 minute by default), so the recorded value can be up to a minute old, and here traffic was still ramping up after the load generator started. The naming convention is `level:metric:operations` ([recording rule best practices](https://prometheus.io/docs/practices/rules/)).

## Alerts: pending, then firing

The `HighErrorRatio` rule fires when more than 2% of requests fail for 5 minutes. The error ratio crossed 2% shortly after the stack started, so the alert went **pending**; `for: 5m` holds it there until the condition has been true at every evaluation for 5 minutes. At 22:03:29 UTC:

```text
HighErrorRatio pending 2026-12-06T21:59:33.403636026Z 4.2523033309709427e-02
```

And at 22:04:54, with `activeAt` unchanged:

```json
{
  "labels": {"alertname": "HighErrorRatio", "severity": "page"},
  "annotations": {"summary": "More than 2% of requests are failing"},
  "state": "firing",
  "activeAt": "2026-12-06T21:59:33.403636026Z",
  "value": "4.433713784021071e-02"
}
```

Prometheus only evaluates alerts. Sending them to people (grouping, deduplication, silences, routing to PagerDuty or Slack) is Alertmanager's job, configured with `alerting:` in `prometheus.yml`. This alert is also a cause-free symptom alert, which is good, but a fixed 2% threshold over 5 minutes is cruder than the burn-rate alerts on the [SLOs page](slos.md#burn-rate-alerting), which page faster for big outages and stay quiet for small ones.

Clean up with `docker compose down`.

## Exercises

Use the running stack.

1. Write a query for the request rate per path, ignoring status code.

   <details>
   <summary>Solution</summary>

   `sum by (path) (rate(http_requests_total[5m]))`. With this load generator, `/orders` gets about four times as many requests as `/health`.

   </details>

2. Write the p95 latency of every path in one query.

   <details>
   <summary>Solution</summary>

   `histogram_quantile(0.95, sum by (le, path) (rate(http_request_duration_seconds_bucket[5m])))`. Keep both `le` and `path` in the `by` clause.

   </details>

3. Stop the app with `docker compose stop app`. What happens to `up`, to the error ratio query, and to the alert? Which alert would you rather have?

   <details>
   <summary>Solution</summary>

   `up{job="app"}` becomes 0 within a scrape interval or two. The error ratio is stranger: 30 seconds after the stop it still returned 0.042 and `rate()` still showed traffic, because `rate(...[5m])` looks back over the last five minutes of samples. Once those samples age out of the window, the query returns nothing at all, the alert's expression has no result, and the alert resolves. In a test run the query went empty about five and a half minutes after the stop, and the firing alert disappeared within the next minute, while `up{job="app"}` sat at 0. That is exactly wrong when the service is completely down. You need `up == 0` (or `absent(up{job="app"})` for when the target disappears from discovery) as well, or an SLI measured from the load balancer, which sees failures when the app is gone. Start it again with `docker compose start app`.

   </details>

4. Change the app's histogram buckets so the p99 estimate is closer to the real 300 ms, rebuild, and compare.

   <details>
   <summary>Solution</summary>

   Add boundaries around 300 ms, for example `[0.01, 0.025, 0.05, 0.1, 0.25, 0.3, 0.35, 0.5, 1, 2.5]`, then `docker compose up -d --build app`. After five minutes, p99 lands between 300 and 350 ms instead of near 490 ms. More buckets mean more series per label combination, so add them where they matter, not everywhere.

   </details>

5. Add a recording rule for the error ratio over 5 minutes and a second over 1 hour, named by convention, and check them with `promtool`.

   <details>
   <summary>Solution</summary>

   ```yaml
   - record: job:http_errors:ratio_rate5m
     expr: |
       sum by (job) (rate(http_requests_total{code=~"5.."}[5m]))
         / sum by (job) (rate(http_requests_total[5m]))
   - record: job:http_errors:ratio_rate1h
     expr: |
       sum by (job) (rate(http_requests_total{code=~"5.."}[1h]))
         / sum by (job) (rate(http_requests_total[1h]))
   ```

   `docker compose exec prometheus promtool check rules /etc/prometheus/rules.yml`, then restart Prometheus or send it a reload. These are the building blocks for the multi-window burn-rate alerts on the [SLOs page](slos.md).

   </details>

6. Someone proposes adding a `user_id` label to `http_requests_total` "so we can see per-user errors". What do you say?

   <details>
   <summary>Solution</summary>

   Every distinct label value creates a new series for every combination of the other labels. With a million users, five paths and five status codes that's up to 25 million series from one metric, which is enough to run Prometheus out of memory ([lab 12](../../labs/12-tsdb-cardinality/) is exactly this). Per-user detail belongs in logs or traces, where high-cardinality fields are cheap to store and query. Keep metric labels to bounded sets like path, method and status class.

   </details>

## Checkpoint: you can now

- Read the Prometheus exposition format and tell counters, gauges and histograms apart.
- Write `rate`, `increase`, `sum by`, error-ratio and `histogram_quantile` queries, and explain why histogram percentiles are estimates.
- Write and validate recording rules and alerts, and explain pending versus firing.
- Spot alerts that go quiet when a service disappears, and labels that will blow up cardinality.

**Next:** [observability](observability.md) for logs, traces and OpenTelemetry, then [SLOs](slos.md).
