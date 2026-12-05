# Interview one-pager

Read this the morning of the interview.

## Before the loop

- Which track is this? Practical coding or DSA? NALSD or product design? Take-home? Ask the recruiter.
- Which language am I using? Is my environment set up (IDE, shared doc, CoderPad)?

## Troubleshooting

**Scope before you touch anything:**

- Everyone or some users? Which region, endpoint, customer?
- Since when? What changed: deploy, config, traffic, dependency, certificate?
- One host or the fleet?

**Mitigation verbs:** roll back, fail over, drain, shed load, scale out, disable the flag, rate-limit the noisy client, pull the bad host.

**Method:** USE per resource → host → dependencies. One hypothesis at a time. Say what would prove it wrong.

## Design

```text
QPS            = daily requests / 86,400 × peak factor
bandwidth      = QPS × payload (bytes × 8 for bits)
storage        = daily volume × retention × replicas × (1 + overhead)
machines       = capacity needed / per-machine capacity, + N for failure domains
in-flight work = arrival rate × time per item   (Little's law)
```

Always cover: requirements → simple design → scale and size → failures (host, zone, region, slow dependency) → SLIs and alerts → rollout.

## SLO quick numbers

99.9% / 30 days = 43.2 min. 99.99% = 4.32 min. Burn rate 14.4 = 2% of budget in 1 hour.

## Behavioural

STAR, two minutes, "I" not "we", numbers, mitigation before root cause, what you'd do differently.

## Close every round

Ask one real question about how the team works: on-call load, how they use SLOs, what their last big incident taught them.
