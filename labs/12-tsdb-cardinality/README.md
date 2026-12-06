# Lab 12: Prometheus cardinality explosion

**Runs on:** docker compose, Prometheus. **Time:** 30-45 minutes. **Practises:** series cardinality, label hygiene, `sample_limit`, TSDB status.

## The story

A team added a latency histogram to the cart service. Since then Prometheus memory has climbed every hour and dashboards take seconds to load. The cart service itself looks fine.

## Start

```bash
./setup.sh
```

Open <http://localhost:9091> and wait a minute.

### Symptoms

- `prometheus_tsdb_head_series` keeps climbing.
- `scrape_samples_scraped{job="cart"}` grows with every scrape.
- Nothing has changed in the cart service's traffic.

### Your task

Find the metric and label responsible, stop the growth, make sure this can't take Prometheus down again, and run `./check.sh`.

<details>
<summary>Hint</summary>

The TSDB status page (Status → TSDB Status in the UI, or the API) lists the metrics and labels with the most series:

```bash
curl -s localhost:9091/api/v1/status/tsdb | python3 -m json.tool | head -60
curl -s 'localhost:9091/api/v1/query?query=count(count by (path)(http_request_duration_seconds_bucket))'
```

</details>

<details>
<summary>Solution</summary>

The `path` label holds the raw URL, `/users/<user id>/cart`, so every user creates a new set of histogram series (one per bucket, plus `_sum` and `_count`). A few thousand users becomes tens of thousands of series from one metric.

`./solution.sh` does two things:

- Fixes the instrumentation: label by route template (`/users/{id}/cart`), not by URL. In the lab this is `control/normalize`; in real code it's using the framework's route name.
- Adds a guardrail: `sample_limit: 2000` on the cart job. If a scrape returns more samples than that, Prometheus fails the whole scrape (the target shows `up == 0` with a sample-limit error) instead of eating memory. That turns a slow outage of the monitoring system into a loud failure of one target.

After it runs, the cart job returns about 30 samples per scrape. Existing series stay in the head block until they age out, so head series drop later, not immediately.

In real life: review new metrics' labels in code review (no user IDs, request IDs, raw URLs or error strings), set `sample_limit` and `label_limit` per job, alert on `scrape_samples_post_metric_relabeling` growth and on head series, and use `metric_relabel_configs` to drop a bad label as an emergency fix. See [observability at scale](../../path/4-staff/observability-at-scale.md).

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Use `metric_relabel_configs` to drop the `path` label instead of fixing the app. What do you lose?
- Calculate how many series 1 million users would create with the original histogram.
