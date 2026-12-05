# PayPal

**Evidence:** moderate · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer, DevOps/Reliability roles

> **Confirm the loop with your recruiter.**

## Round by round

**DevOps/Reliability, four rounds (LinkedIn post by Divya N, DevOps Architect; no stable link):**

1. **Linux and networking:** intermittent timeout debugging, TLS handshake, file-descriptor limits.
2. **Reliability:** idempotent payments, retries without double charging, five-nines design, slow downstream dependencies.
3. **Deploy and observability:** zero-downtime deploys, catching a bad release fast, tracing one transaction.
4. **Scenarios:** payment success rate drops; pushing config to all nodes in seconds; a risk you caught.

[Dataford](https://dataford.io/interview-guides/paypal/site-reliability-engineer) describes a shorter "technical screening, then in-depth discussions" shape with questions on latency debugging across API calls, testing a new deployment, metrics for distributed systems and seasonal capacity planning. It says it has only four SRE reports and fills in from SWE data, so treat it as secondary.

## What's tested

Money-safe distributed design, request-path debugging, release safety, observability of a single transaction.

## Prep tips

- [Scenario 8](../interview/troubleshooting-scenarios.md#8-intermittent-timeouts-and-tls-handshake-failures) and [scenario 15](../interview/troubleshooting-scenarios.md#15-payment-success-rate-dropped).
- [Multi-region payments walkthrough](../interview/nalsd-walkthroughs.md#5-multi-region-payments-api-with-idempotency).
- A story about a risk you caught before production.

## Sources

- LinkedIn post by Divya N (no stable link)
- [Dataford: PayPal SRE guide](https://dataford.io/interview-guides/paypal/site-reliability-engineer) (secondary)
