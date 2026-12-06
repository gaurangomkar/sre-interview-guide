# Observability at scale

The [intermediate observability page](../2-intermediate/observability.md) covers metrics, logs, traces and SLO alerts. At staff level the problems change: the monitoring system becomes one of your biggest services, one label added by one team can double its memory, tracing everything costs more than the service it traces, and you have to decide what to keep for a year and what to drop in a day. Interviewers want to see that you understand how the storage works and can reason about cost and failure modes.

## How it works underneath

### What a time series costs

- A **series** is one metric name plus one unique set of label values. `http_requests_total{service="cart", code="500", pod="cart-7d9f"}` is one series; a new pod name is a new series. "Every unique combination of key-value label pairs represents a new time series" ([Prometheus naming](https://prometheus.io/docs/practices/naming/)).
- **Cardinality** is the number of series. It multiplies: 50 endpoints × 5 status codes × 4 methods × 300 pods = 300,000 series for one metric.
- Prometheus guidance: keep most metrics' cardinality under 10, and if a metric has or could grow to more than 100, look for another approach. Never put user IDs, email addresses or other unbounded values in labels ([instrumentation](https://prometheus.io/docs/practices/instrumentation/), [naming](https://prometheus.io/docs/practices/naming/)).
- **Churn** is as bad as cardinality. Every deploy creates new `pod` label values, so a fleet that redeploys often keeps creating series that live a few hours. The head block has to index all of them.

### Inside the Prometheus TSDB

From the [storage docs](https://prometheus.io/docs/prometheus/latest/storage/):

- Incoming samples go to the **head block**, which is kept in memory. It's protected against crashes by a **write-ahead log** (WAL) in 128 MB segments, replayed on restart. Prometheus keeps at least three WAL files. A big head means a slow restart while the WAL replays.
- Data is cut into **two-hour blocks** on disk (chunks, an index, metadata, tombstones). Background **compaction** merges them into larger blocks.
- On average Prometheus uses **1–2 bytes per sample** on disk. The sizing formula is `needed_disk_space = retention_time_seconds × ingested_samples_per_second × bytes_per_sample`.
- To ingest less, scrape fewer series or scrape less often. Reducing series is usually the better lever, because samples in the same series compress well.
- Compression comes from Facebook's **Gorilla** design: timestamps stored as delta-of-deltas (regular scrapes give near-zero deltas) and values XORed with the previous value. Gorilla reported 1.37 bytes per data point, a 12× reduction ([Gorilla paper, VLDB 2015](https://www.vldb.org/pvldb/vol8/p1816-teller.pdf)).

**Worked sizing:** 10,000 pods × 200 series each = 2 million active series. At a 15-second scrape interval that's about 133,000 samples per second. Thirty days at 1.5–2 bytes per sample is 2,592,000 s × 133,000 × 1.5–2 ≈ 520–690 GB of disk for one replica, and twice that if you run HA pairs. Memory scales with active series and churn; measure it on your own servers by comparing process memory with `prometheus_tsdb_head_series` rather than trusting a rule of thumb.

### Scaling past one server

- One Prometheus per cluster or failure domain, scraping locally, is the normal starting point. It keeps alerting independent of the network and of a central system.
- For a global view and long retention you add a layer: federation for a few aggregated series, or a long-term store such as [Thanos](https://thanos.io/) or [Grafana Mimir](https://grafana.com/docs/mimir/latest/) that takes blocks or remote-write and stores them in object storage.
- **Recording rules** precompute expensive aggregations (for example, per-service error ratios) so dashboards and SLO alerts query a few series instead of millions.
- Keep **alerting close to the data**. If every alert depends on the global query layer, an outage of that layer is an outage of all your alerting.

### Remote write internals

Most long-term stores (Mimir, Thanos Receive, Cortex, vendor backends) are fed by remote write, so its failure modes are yours ([remote write tuning](https://prometheus.io/docs/practices/remote_write/)):

- Each remote destination has a queue that **reads from the WAL**, splits samples across **shards** (parallel senders), and sends batches. Prometheus adjusts the shard count continuously from the incoming rate, the backlog and the send latency.
- When one shard's queue fills, Prometheus stops reading the WAL for **all** shards of that destination. Failed sends are retried, and nothing is lost unless the endpoint stays down for more than about **2 hours**; after that the WAL is compacted and unsent data is gone.
- Remote write costs memory: the docs say most users see about 25% more, plus a series cache that grows with churn, plus `shards × (capacity + max_samples_per_send)` per queue. Defaults (`capacity` 10,000, `max_samples_per_send` 2,000) keep each shard under about 2 MB.
- The lag metric that matters: `prometheus_remote_storage_queue_highest_timestamp_seconds - prometheus_remote_storage_queue_highest_sent_timestamp_seconds`. If it keeps growing, the receiver is slow or the shard count is capped at `max_shards` (compare `shards_desired` with `shards_max`).
- A slow receiver doesn't just delay the long-term view. It can make the sender's memory grow, and anyone alerting from the central store is now alerting on stale data.

### Native histograms and exemplars

- Classic histograms need you to choose buckets in advance, and each bucket is a separate series. **Native histograms** use exponential buckets with a resolution you configure, stored as one complex sample per series, and different instances' histograms can be merged. They were experimental from v2.40 and became stable in v3.8, though scraping them still has to be turned on in the scrape config ([native histograms spec](https://prometheus.io/docs/specs/native_histograms/)). For a fleet that has used `le` buckets for years, the migration is a staff-sized project: dashboards, recording rules and SLO queries all change.
- **Exemplars** attach a trace ID to a specific observation, so a latency panel can link straight to one slow trace. Prometheus stores them in a fixed-size in-memory ring buffer, behind `--enable-feature=exemplar-storage` ([feature flags](https://prometheus.io/docs/prometheus/latest/feature_flags/)). They're the cheapest bridge between metrics and traces: no join on timestamps, just "show me an example of this bucket".

### Collector and log pipelines

- The OpenTelemetry Collector sits between apps and backends, so it's on the critical path for every signal. Its `memory_limiter` processor has a soft limit where it starts refusing data (pushing back to receivers) and a hard limit where it forces garbage collection; the docs say to put it first in every pipeline ([memory limiter](https://github.com/open-telemetry/opentelemetry-collector/blob/main/processor/memorylimiterprocessor/README.md)). Without it, a backend slowdown turns into collector OOM kills and lost data.
- Run collectors in two tiers at scale: an agent per node (cheap, local, does batching and adds resource attributes) and a gateway tier (sampling, routing, credentials). Size the gateway for peak plus a backend outage's worth of buffering, or decide explicitly what gets dropped first.
- Log stores that index only labels, like Loki, have the same cardinality problem as Prometheus: each unique label set is a **stream**, and Loki's docs say labels are for low-cardinality values describing the log's source. High-cardinality fields go in the log line or in structured metadata ([Loki labels](https://grafana.com/docs/loki/latest/get-started/labels/)). Full-text-indexed stores (Elasticsearch, OpenSearch) instead pay at write time for indexing every field, and mapping explosions (thousands of dynamic fields) are their version of the problem.

### Monitoring the monitoring

- Every Prometheus should be scraped by another one, and the pair should alert on each other's `up`, rule evaluation failures (`prometheus_rule_evaluation_failures_total`), notification failures to Alertmanager (`prometheus_notifications_errors_total`) and head series growth.
- A **dead man's switch** catches the case where nothing works at all: an alert that always fires (`vector(1)`), routed to an external service that pages when the alert *stops* arriving.
- Alertmanager runs as a gossiping cluster so one instance's loss doesn't drop notifications; Prometheus servers send alerts to every Alertmanager, not to a load balancer in front of them ([Alertmanager HA](https://github.com/prometheus/alertmanager#high-availability)).
- Test the paging path end to end on a schedule (a synthetic alert that has to reach a phone), because the integration with the paging provider is the part most likely to break silently.

### Histograms, not averages

- Quantiles from summaries can't be aggregated across instances: you can't average 300 pods' p99s into a service p99. Histogram buckets can be summed and then turned into a quantile ([histograms and summaries](https://prometheus.io/docs/practices/histograms/)). At scale, use histograms for anything you'll aggregate.
- Each bucket is a series, so a histogram with 12 buckets and 5 labels is 12× the cardinality of a counter with the same labels. Choose buckets around your SLO threshold.

### Traces and sampling

- **Head sampling** decides at the start of a trace, usually with a consistent probability on the trace ID. It's cheap and stateless, but it can't guarantee you keep the traces with errors ([OpenTelemetry sampling](https://opentelemetry.io/docs/concepts/sampling/)).
- **Tail sampling** decides after seeing all or most of the spans, so you can keep every error and every slow trace and a small share of the rest. The cost: the sampler is a stateful system that has to buffer whole traces, and at scale that can be dozens or hundreds of nodes.
- In the OpenTelemetry Collector, the tail sampling processor needs **all spans for a trace to reach the same collector instance**. It waits `decision_wait` (30 s by default) and keeps `num_traces` (50,000 by default) in memory ([tail sampling processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor)). In practice you put a trace-ID-aware [load-balancing exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/loadbalancingexporter) in front of the samplers, and losing a sampler node loses the traces it was holding.
- If you sample, record the sampling rate, so you can scale counts back up. Don't compute SLIs from sampled traces; use metrics for that.

### Logs

- Logs are usually the biggest observability bill. The levers are the same as for metrics: don't log per-request at INFO on hot paths, drop or sample debug logs at the edge, keep structured fields bounded, and set retention by use (security audit logs for a year, request logs for days).
- Logs and traces should share a trace ID so you can jump from a slow trace to its logs without a full-text search across everything.

### Alerting at scale

- Page on **SLO burn rate**, not on causes. The SRE workbook's multi-window setup pages when 2% of the 30-day error budget burns in 1 hour (burn rate 14.4) or 5% in 6 hours (burn rate 6), and files a ticket for 10% in 3 days ([alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)).
- With hundreds of services, the hard part is ownership: every alert needs an owner, a runbook link and a review when it fires without action.

## Debug commands and what to look for

| Question | Command or query | What's bad |
| -------- | ---------------- | ---------- |
| Which metrics have the most series? | `curl -s localhost:9090/api/v1/status/tsdb \| jq '.data.seriesCountByMetricName'` | One metric with hundreds of thousands of series |
| Which labels have the most values? | Same endpoint, `.data.labelValueCountByLabelName` | A label like `user_id`, `path` or `request_id` with huge counts |
| How many active series? | `prometheus_tsdb_head_series` | Steady climb with no matching growth in targets |
| Who's adding series? | `topk(10, sum by (job) (scrape_series_added))` | A job adding series on every scrape: churn or an unbounded label |
| Which targets expose the most? | `topk(10, scrape_samples_scraped)` | One target with far more samples than its peers |
| Is ingestion keeping up? | `rate(prometheus_tsdb_head_samples_appended_total[5m])` | Sudden jumps after a deploy |
| Are queries hurting the server? | `prometheus_engine_query_duration_seconds` and the query log | Slow dashboards with regex matchers over millions of series |
| Is tail sampling dropping data? | Collector's own metrics for dropped spans and the sampler's trace count | Traces evicted before a decision because `num_traces` is too small |

Protective settings: `sample_limit` and `label_limit` in a scrape config make a scrape fail if a target exposes too many samples or labels, which is better than letting it take down the server ([configuration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)). Alert on `up == 0` for those targets so the failed scrapes get noticed.

More commands:

```bash
promtool tsdb analyze /prometheus             # offline: highest-cardinality metrics, label pairs, churn per block
promtool check rules rules/*.yml              # in CI, before rules reach the server
curl -s localhost:9090/api/v1/status/runtimeinfo | jq   # WAL replay status, storage retention, goroutines
curl -s localhost:9090/api/v1/targets?state=active | jq '.data.activeTargets[] | select(.health!="up") | {job: .labels.job, err: .lastError}'
curl -s 'localhost:9090/api/v1/query?query=max_over_time(scrape_duration_seconds[1h])>10'   # scrapes close to timing out
```

Remote write health in PromQL:

```promql
# seconds behind, per remote destination
prometheus_remote_storage_queue_highest_timestamp_seconds
  - prometheus_remote_storage_queue_highest_sent_timestamp_seconds
# capped on shards?
prometheus_remote_storage_shards_desired > prometheus_remote_storage_shards_max
# data being dropped or failing
rate(prometheus_remote_storage_samples_failed_total[5m]) > 0
```

Collector health: `otelcol_processor_refused_spans` (memory limiter pushing back), `otelcol_exporter_send_failed_spans` and `otelcol_exporter_queue_size` against `otelcol_exporter_queue_capacity`. Exact names vary a little by collector version, so check your `/metrics` output.

[Lab 12](../../labs/12-tsdb-cardinality/) breaks a Prometheus with a user ID in a label and fixes it with `sample_limit`.

## Failure scenarios

1. **Cardinality explosion.** A team adds `path` as a label and the path contains IDs. Series double in an hour, Prometheus runs out of memory, restarts, and spends 20 minutes replaying the WAL while you have no metrics or alerts. Fix: `sample_limit`, metric relabelling to drop the label, a review for new labels, and a separate Prometheus for that team.
2. **Monitoring shares fate with production.** Prometheus runs in the cluster it monitors. The cluster's network breaks and you lose the metrics you need to debug it. Fix: a small out-of-band monitoring stack (different cluster or region) watching the critical signals and the monitoring itself. AWS's December 2021 summary notes that the network congestion also hit their real-time monitoring data, slowing diagnosis ([AWS](https://aws.amazon.com/message/12721/)).
3. **Long-term store outage takes alerting with it.** All alert rules run in the global query layer. It falls over under a heavy query and nobody gets paged. Fix: evaluate alerts locally in each Prometheus, and treat the global layer as best-effort for dashboards.
4. **Tail sampler loses errors.** Spans for one trace hit different collector instances, so each sees a partial trace and samples it inconsistently. Fix: route by trace ID with the load-balancing exporter, size `num_traces` for peak traffic × `decision_wait`.
5. **The SLO looks fine while users suffer.** The SLI is computed from load balancer metrics, but errors are returned as `200` with an error body, or requests time out at the client before reaching the load balancer. Fix: measure closer to the user (client-side or synthetic probes) and define success by the response the user actually got.
6. **Remote write falls hours behind.** A Mimir ingester rollout slows writes. `shards_desired` is above `shards_max`, the sent-timestamp lag grows to 90 minutes, and Prometheus memory climbs. SLO alerts evaluated in Mimir go quiet because their data is late, not because things are fine. Fix: raise `max_shards` only within memory headroom, fix the receiver, alert on remote-write lag itself, and keep critical alerts in local Prometheus.
7. **Collector OOM loop during a backend outage.** The tracing backend is down; collectors buffer spans until they're OOM-killed, restart, and lose everything buffered. Apps' exporters block or drop. Fix: `memory_limiter` first in the pipeline, bounded queues with persistent storage if the data matters, and a decision on what to drop first (debug spans before error spans).
8. **WAL replay takes 40 minutes after an OOM.** The head held 15 million series; on restart Prometheus replays the WAL before it serves anything, and the liveness probe kills it before it finishes, forever. Fix: a startup probe with a budget longer than the worst replay, fewer series per shard, and memory headroom so it doesn't OOM in the first place.
9. **Alert fatigue across 200 services.** Every team pages on CPU and pod restarts. On-call ignores pages. Fix: page only on symptoms (burn rate) with owners and runbooks; route cause-based alerts to tickets; review alerts that fire without action.

## Interview questions

1. A Prometheus server's memory doubled overnight. Walk me through it. `hard`

   <details>
   <summary>Answer</summary>

   Memory follows active series and churn in the head block. I'd check `prometheus_tsdb_head_series` over time to confirm series growth, then `/api/v1/status/tsdb` to find which metric and which label grew, then `topk` on `scrape_series_added` and `scrape_samples_scraped` by job to find the target. Usually it's a new label with unbounded values or a deploy pattern that creates new pod names constantly. Short term: drop the label with metric relabelling or set `sample_limit` on that job. Long term: label review in code review, per-team limits, and shards per team so one mistake doesn't take out everyone's alerts.

   </details>

2. Size the metrics storage for a platform of 10,000 pods. `hard`

   <details>
   <summary>Answer</summary>

   Start with series per pod. Measure, but say 200. That's 2 million active series; at a 15 s scrape, about 133k samples per second. Prometheus stores 1–2 bytes per sample, so 30 days is roughly 520–690 GB per replica, doubled for an HA pair. Then add the things people forget: churn from deploys (more series than the steady-state count), recording rules output, and query memory. I'd shard by cluster or team, keep 15–30 days locally for alerting and debugging, and ship downsampled or aggregated data to object storage for long retention.

   </details>

3. Why can't you average p99s across pods, and what do you do instead? `hard`

   <details>
   <summary>Answer</summary>

   A quantile isn't additive. The average of 300 pods' p99s can be far from the p99 of all requests, especially when traffic is uneven or one pod is slow. Histograms keep counts per bucket, and counts can be summed across pods, so you compute `histogram_quantile(0.99, sum by (le) (rate(x_bucket[5m])))`. The trade-off is that each bucket is a series, so pick buckets around your SLO thresholds rather than many generic ones.

   </details>

4. Head sampling or tail sampling for a payments platform? `hard`

   <details>
   <summary>Answer</summary>

   Payments need every error and every slow trace, which head sampling can't guarantee. Tail sampling can, but it's a stateful system: all spans of a trace must reach the same sampler, which buffers them for a decision window (30 s by default in the OTel processor). So I'd use a trace-ID load-balancing tier, size samplers for peak traces × decision window, and keep a small head-sampled baseline as a fallback when the sampler is overloaded. SLIs come from metrics, not traces, so sampling never affects the SLO numbers.

   </details>

5. How do you stop one team's instrumentation from taking down shared monitoring? `hard`

   <details>
   <summary>Answer</summary>

   Make limits the default. `sample_limit` and `label_limit` per scrape job so a bad target fails its own scrape rather than overloading the server; per-tenant series limits in the long-term store; separate Prometheus shards per team or domain; an alert when a job's series count jumps; and a short guide (no IDs in labels, histograms over summaries, bounded label values) that's checked in code review. And the team gets a dashboard of their own series count and cost, because people fix what they can see.

   </details>

6. Your alerting runs in a central Thanos/Mimir query layer. What's the risk? `hard`

   <details>
   <summary>Answer</summary>

   Shared fate. The central layer depends on the network, object storage and its own query capacity; one heavy dashboard query or a storage outage can stop all alerts at once, often during the same incident you need them for. I'd evaluate critical alerts in each local Prometheus (close to the data, no cross-network dependency) and use the central layer for global views and long-range queries. I'd also have a dead man's switch: an always-firing alert sent to an external service, which pages if it stops arriving.

   </details>

7. Design observability for a video translation service (requests take minutes, multiple pipeline stages). `hard`

   <details>
   <summary>Answer</summary>

   Note: this mirrors the presentation topic in a reported DeepL staff loop (see [the staff loop page](../../interview/staff-loop.md)); the answer is an example, not their expected one. Start with user journeys: submit a video, track progress, get the result. SLIs: submission success and latency; end-to-end completion within a target relative to video length (for example, 95% of jobs finished within 2× video duration); output quality signals if available. Per stage (ingest, transcription, translation, synthesis, muxing): queue depth, queue time, processing time per minute of video, failure rate by error class. One trace per job with spans per stage, linked across async queues by job ID; tail-sample to keep failures and slow jobs. Alert on burn rate of the completion SLO, and ticket on per-stage queue growth. Cost: per-job compute is high, so track GPU time per job as a metric too.

   </details>

8. What is the cost of high churn, and how do you reduce it? `hard`

   <details>
   <summary>Answer</summary>

   Every new label value creates a new series in the head block, which needs index entries and memory even if it only lives for an hour, and the index for the two-hour block includes all of them. Frequent deploys with pod-name labels, or autoscaling jobs, produce many short series. Reduce it by aggregating away the `pod` label in recording rules for long-lived dashboards, avoiding labels that change per deploy (image tags, build IDs) on high-volume metrics, and keeping per-pod detail only in short-retention, local storage.

   </details>

9. Your SLO dashboard is green but support tickets are rising. What do you look at? `hard`

   <details>
   <summary>Answer</summary>

   Whether the SLI measures what users feel. Common gaps: errors returned with a 200 status; failures before the request reaches where you measure (DNS, TLS, client timeouts, mobile network); a journey that isn't covered (checkout works, but the confirmation email doesn't arrive); averaging across regions hides one region that's down; or the SLO threshold is too loose. I'd compare against client-side telemetry or synthetic probes, split the SLI by region and client type, and add the missing journey.

   </details>

10. How would you cut observability costs by 30% without losing incident response capability? `hard`

    <details>
    <summary>Answer</summary>

    Measure first: cost per team and per signal type (metrics series, log GB, trace spans). Then go after the biggest items: unused metrics (series nobody has queried in 90 days), high-cardinality labels, debug logs at INFO, duplicate log shipping, and full-fidelity traces. Shorten retention for raw data and keep downsampled aggregates longer. Tail-sample traces to keep errors and slow requests. Protect the SLI metrics, alert inputs and audit logs explicitly so they never get cut. Show teams their own costs so the savings stick.

    </details>

11. Your Prometheus remote-writes to a central store, and someone notices the central dashboards are 30 minutes behind. Walk me through it. `hard`

    <details>
    <summary>Answer</summary>

    Remote write reads from the WAL into per-destination shards. The lag is the difference between `queue_highest_timestamp_seconds` and `queue_highest_sent_timestamp_seconds`. If `shards_desired` exceeds `shards_max`, Prometheus wants more parallelism than it's allowed; if shards are below max but sends are slow (`sent_batch_duration_seconds`), the receiver is the bottleneck. Check failed and retried sample counters for 429s or 5xx from the receiver (rate limits per tenant are common). One full shard blocks WAL reading for all shards of that destination, so one hot series group can stall everything. The deadline is about two hours: after that the WAL is compacted and unsent data is lost. Fix the receiver or raise limits within memory headroom, and add an alert on the lag so this is found by a page, not by someone looking at a dashboard.

    </details>

12. Should you move to native histograms? How would you run the migration across 300 services? `hard`

    <details>
    <summary>Answer</summary>

    The benefits are real: no bucket guessing, much higher resolution for the same or lower series count, and mergeable histograms; they're stable since Prometheus 3.8. The costs are in everything that reads them: dashboards, recording rules, SLO burn-rate queries and any long-term store or vendor that has to support them. I'd run both in parallel: client libraries can expose classic and native histograms together, the scrape config enables native scraping, and recording rules produce the same SLI from both so we can compare for a few weeks. Migrate the platform's shared dashboards and SLO rules first, then teams by priority, then switch off the classic buckets to collect the cardinality savings. Check that the long-term store and Grafana versions support them before starting, not halfway.

    </details>

13. Design the telemetry pipeline for 5,000 nodes so that a backend outage doesn't lose the data you need. `hard`

    <details>
    <summary>Answer</summary>

    Example answer. Agents on each node (OTel Collector or similar) do batching, resource attributes and a small memory-bounded buffer, with `memory_limiter` first. A gateway tier does tail sampling (trace-ID load balancing in front), routing per tenant and per signal, and holds persistent queues on disk sized for a target outage (say 30 minutes at peak). Priorities are explicit: SLI metrics and alert inputs go on a separate, small pipeline straight to local Prometheus, so they never compete with logs and traces; audit logs get durable queuing; debug logs and low-value spans are dropped first under pressure. Every stage exports its own queue depth, refusals and drops, and those are alerted from a monitoring path that doesn't go through the pipeline itself. Then test it: kill the backend in staging for an hour and see what arrives.

    </details>

14. Logs cost more than metrics and traces combined. Where do you start? `hard`

    <details>
    <summary>Answer</summary>

    With data, not a policy: volume and cost per service, per log level, per message pattern. Usually a handful of patterns (per-request INFO logs on hot paths, health-check access logs, stack traces repeated in loops) are most of the volume. Fixes in order of payoff: drop health-check and successful access logs at the agent or sample them; turn per-request INFO into metrics; deduplicate repeated errors; set retention by class (security and audit for a year, application logs for days, debug for hours). In label-indexed stores, check that nobody added high-cardinality labels, since streams cost as much as volume there. Make the cost visible per team every month, and put a budget on new log volume in service reviews so it doesn't creep back.

    </details>

## Links

- Prometheus: [storage](https://prometheus.io/docs/prometheus/latest/storage/), [naming](https://prometheus.io/docs/practices/naming/), [instrumentation](https://prometheus.io/docs/practices/instrumentation/), [histograms and summaries](https://prometheus.io/docs/practices/histograms/), [TSDB stats API](https://prometheus.io/docs/prometheus/latest/querying/api/), [scrape config limits](https://prometheus.io/docs/prometheus/latest/configuration/configuration/), [jobs and instances](https://prometheus.io/docs/concepts/jobs_instances/)
- [Gorilla: a fast, scalable, in-memory time series database](https://www.vldb.org/pvldb/vol8/p1816-teller.pdf) (VLDB 2015)
- OpenTelemetry: [sampling](https://opentelemetry.io/docs/concepts/sampling/), [tail sampling processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor), [load-balancing exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/loadbalancingexporter)
- Long-term storage: [Thanos](https://thanos.io/), [Grafana Mimir](https://grafana.com/docs/mimir/latest/)
- Google SRE: [monitoring distributed systems](https://sre.google/sre-book/monitoring-distributed-systems/), [alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
- Prometheus: [remote write tuning](https://prometheus.io/docs/practices/remote_write/), [native histograms](https://prometheus.io/docs/specs/native_histograms/), [feature flags](https://prometheus.io/docs/prometheus/latest/feature_flags/)
- [OpenTelemetry Collector memory limiter](https://github.com/open-telemetry/opentelemetry-collector/blob/main/processor/memorylimiterprocessor/README.md), [Loki labels](https://grafana.com/docs/loki/latest/get-started/labels/)
