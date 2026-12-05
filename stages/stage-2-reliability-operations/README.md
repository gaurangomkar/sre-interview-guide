# Stage 2: Observability, SLOs, incidents and on-call

This is the part that makes it SRE rather than "ops with Kubernetes". Tool roadmaps tend to stop at "install Prometheus". Interviews at senior level ask how you'd decide what to alert on, what 99.9% means in minutes, and what you do in the first five minutes of a Sev1.

**Time:** about 8 weeks part-time.

## Goals

- Instrument a service with metrics, logs and traces, and know which signal answers which question.
- Define user-facing SLIs and an SLO, compute an error budget, and write a multi-window burn-rate alert that pages only when users are hurt.
- Run a simulated incident: roles, mitigation first, comms, blameless postmortem.

## Topics

| Topic | What's in it |
|---|---|
| [Observability](observability.md) | golden signals, RED/USE, Prometheus and PromQL, cardinality, logs, traces, OpenTelemetry |
| [SLOs](slos.md) | SLIs, SLOs, error budgets, burn-rate alerting |
| [Incidents and on-call](incidents-and-oncall.md) | roles, severity, mitigation, comms, postmortems, sustainable on-call |

## Stage labs

1. Add Prometheus, Grafana and an OpenTelemetry Collector to the Stage 1 app.
2. Pick a critical user journey (for example "create a note" or "make a payment"). Define an availability SLI and a latency SLI for it, and a 30-day SLO.
3. Write a multi-window burn-rate alert. Don't page on CPU.
4. Build one dashboard that shows user impact first and resource usage second.
5. Run a game day: someone else breaks the app; you get paged, mitigate, and write a postmortem with owned action items.
6. Optional: a synthetic check from outside the cluster.

## Self-check (pass before Stage 3)

Show someone: an SLO, a burn-rate alert, a dashboard tied to a user journey, and one written postmortem for a failure you caused on purpose. Explain why each alert would wake someone up and what they'd do.

## Reading for the whole stage

The [SRE book](https://sre.google/sre-book/table-of-contents/) chapters 3-6 and 10-11 (risk, SLOs, toil, monitoring, alerting, on-call), and [SRE Workbook](https://sre.google/workbook/table-of-contents/) chapters 2, 4 and 5 (implementing SLOs, monitoring, alerting on SLOs). Both are free.
