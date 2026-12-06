# SLOs track: zero to staff

From "what does 99.9% mean?" to running an error-budget programme across an organisation. SLO questions are close to universal in SRE interviews, from the arithmetic at junior level to policy and trade-offs at staff level.

**Total time:** roughly 4-5 weeks part-time from zero.
**You need:** Docker and kind for lab 07.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Monitoring basics](../path/1-beginner/monitoring-basics.md) | 1 | 4-6 h |
| 2 | [Prometheus hands-on](../path/2-intermediate/prometheus-hands-on.md) | 2 | 6-8 h |
| 3 | [SLOs and error budgets](../path/2-intermediate/slos.md) | 2 | 6-8 h |
| 4 | [Error budget maths cheat sheet](../interview/cheatsheets/error-budget-math.md) | 2 | 1-2 h |
| 5 | [Lab 07: noisy alert and SLO burn](../labs/07-slo-burn-alerting/README.md) | 2 | 1 h |
| 6 | [Reliability strategy](../path/3-advanced/reliability-strategy.md) | 3 | 4-6 h |
| 7 | [Capacity planning](../path/3-advanced/capacity-planning.md) and [capacity planning maths](../path/4-staff/capacity-planning-math.md) | 3-4 | 10-15 h |
| 8 | [Incident leadership: reliability reviews and metrics](../path/4-staff/incident-leadership.md) | 4 | 6-8 h |

## Step by step

### 1. Monitoring basics

- **Prerequisites:** the [Linux track](linux.md) to step 5.
- **You'll learn:** symptoms versus causes, golden signals, what deserves a page.
- **Checkpoint:** you can explain why "CPU above 80%" is a bad page.

### 2. Prometheus hands-on

- **Prerequisites:** step 1.
- **You'll learn:** the error-ratio and latency-bucket queries that SLIs are built from.
- **Checkpoint:** you can compute an availability SLI and an exact latency SLI from raw metrics.

### 3. SLOs and error budgets

- **Prerequisites:** step 2.
- **You'll learn:** SLIs as good over valid events, choosing SLOs, budgets in minutes and requests, composite availability, burn rates and multi-window alerts, error-budget policies.
- **Checkpoint:** the page's six exercises, including when a 14.4x page fires in the worked example.

### 4. The maths, fast

- **Prerequisites:** step 3.
- **You'll practise:** the conversions interviewers ask for without a calculator.
- **Checkpoint:** budget minutes for 99%, 99.9%, 99.95% and 99.99% over 30 days, from memory.

### 5. Lab 07

- **Prerequisites:** step 4, Docker and kind.
- **You'll practise:** replacing a noisy threshold alert with a burn-rate alert.
- **Checkpoint:** `check.sh` passes.

### 6. Reliability strategy

- **Prerequisites:** step 5.
- **You'll learn:** error-budget policies that work, composite availability, risk, how to negotiate SLOs with product.
- **Checkpoint:** an error-budget policy for a real or imagined service that a product manager would sign.

### 7. Capacity

- **Prerequisites:** step 6.
- **You'll learn:** forecasting, headroom, load testing, and the arithmetic for N+1 across zones.
- **Checkpoint:** a capacity plan that keeps the SLO when a zone is lost at peak.

### 8. SLOs as a programme

- **Prerequisites:** step 7.
- **You'll learn:** reliability reviews, which metrics help and which hurt, using SLOs to decide where engineering time goes.
- **Checkpoint:** you can describe rolling out SLOs to 50 teams, including what you'd do with teams that ignore them.

## You've finished the track when

- You can define SLIs and SLOs for any user journey and defend the numbers.
- You can do budget and burn-rate arithmetic in your head.
- You can write burn-rate alerts and an error-budget policy, and run SLOs across many teams.
