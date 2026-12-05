# Companies

Round-by-round notes on how 36 companies interview for SRE and closely related roles, built from public candidate reports and official company guides.

> **Every loop here should be confirmed with your recruiter.** Interviews change by team, level, location and over time. Use these pages to decide what to prepare, then ask the recruiter what the rounds actually are.

## Evidence grades

| Grade | Meaning |
|---|---|
| **strong** | An official company interview guide, or several consistent first-hand reports for the role. |
| **moderate** | At least one detailed, recent (2024 or later) first-hand report for the role or a very close one (e.g. DevOps instead of SRE). |
| **thin** | Old, vague, aggregator-only, reconstructed, or of unclear authorship. Thin pages say what isn't known and don't fill the gaps with guesses. |

Some popular write-ups (for example on DevOps Network) say openly that they're reconstructions rather than transcripts. Pages label them that way.

## Comparison table

Coding: **P** practical/scripting, **L** LeetCode-style, **M** mixed. Design: **N** NALSD/numbered, **I** infrastructure/reliability, **P** product-style, **?** unclear. Evidence: **S** strong, **M** moderate, **T** thin.

| Company | Coding | Linux / troubleshooting | Design | Kubernetes/cloud | Stand-out round | Evidence |
|---|---|---|---|---|---|---|
| [Google](google.md) | P (SE) or L (SWE) | central on SE | N | not reliably | NALSD; coding in a doc | S |
| [Meta PE](meta.md) | L + file/CSV | internals-heavy | I (cost, file distribution) | sometimes | rapid-fire Linux internals | S |
| [Amazon](amazon.md) | L and/or P | yes, esp. SysDE | I | team-dependent | Leadership Principles in every round | M |
| [Microsoft](microsoft.md) | L + scripting | yes | I | often (Azure, K8s) | team-varying; manager/culture round | M |
| [Apple](apple.md) | L easy-medium | low-level | I (GitHub clone) | team-dependent | SSH-broken-with-console drill; request path | S |
| [Netflix](netflix.md) | none to short | incident-focused | I / product | team-dependent | culture; incident management | M |
| [LinkedIn](linkedin.md) | P + some L | live Apache debug | I (file fan-out) | sometimes | ops round: curl, 10k-server copy, 3-tier monitoring | S |
| [Stripe](stripe.md) | P; bug squash | integration debugging | I (webhooks, ledgers) | sometimes | bug squash; Ruby code reading (IRE) | S |
| [Mastercard](mastercard.md) | light | Linux + AWS | I, payments | often | panels; Ireland: 2 technical + HM, no behavioural | M |
| [Visa](visa.md) | P (log OA) | yes | I | often (K8s, VPC) | Python log-processing OA | M |
| [PayPal](paypal.md) | M | Linux, TLS, timeouts | I, money movement | sometimes | trace one transaction; idempotent payments | M |
| [Revolut](revolut.md) | L | unclear | I (90-min, pushback) | likely | aggressive "what if" design | M |
| [Coinbase](coinbase.md) | P (production-grade pair programming) | ? | P (e.g. a Twitter feed) | likely | pair programming, where most candidates fail | M |
| [Block](block.md) | pair programming | ? | ? | ? | public SRE evidence is old | T |
| [Datadog](datadog.md) | P, test-driven | expected | I (telemetry) | sometimes | buffered writer; log-query matcher | M |
| [Cloudflare](cloudflare.md) | M | networking + SSH challenges | I / light product | sometimes | timed Linux challenges | M |
| [Elastic](elastic.md) | ? | likely | ? | heavily | five rounds up to SRE director | M |
| [Grafana Labs](grafana-labs.md) | take-home or live pair | K8s/Prometheus | N (NALSD, backend guide) | yes | take-home then team deep dive | T |
| [HashiCorp](hashicorp.md) | CodeSignal + live | cloud / DR | I | yes (Terraform) | DR strategy question | M |
| [GitLab](gitlab.md) | light | K8s troubleshooting | I (your own architecture) | yes | STAR-heavy HM and leadership rounds | S |
| [Confluent](confluent.md) | P (CSV merge) | Linux + Docker | I (pre-sent design doc) | likely | design prepared in advance, then defended (2018-2021) | T |
| [Uber](uber.md) | M (rate limiter + sliding window) | on-call scenario | I (surge pricing) | sometimes | incident command with lagging dashboards | T |
| [Airbnb](airbnb.md) | L (two rounds) | ? | ? | likely | little SRE-specific data | T |
| [Shopify](shopify.md) | pair programming (often LeetCode) | less classic Linux | craft deep dive | sometimes | Life Story | S |
| [Atlassian](atlassian.md) | L/P with tests | inside SRE Craft | I | sometimes | official SRE Craft round | S |
| [Salesforce](salesforce.md) | surprise easy coding | ? | I | yes (K8s, Terraform) | rapid-fire K8s/Terraform (Dublin) | M |
| [Workday](workday.md) | HackerRank (Python, AWS) | AWS networking round | I | yes | dedicated networking round (Dublin) | M |
| [Booking.com](booking.md) | OA incl. rate limiter | ? | ? | likely | structured OA | M |
| [Spotify](spotify.md) | graph / filesystem | incident case study | monitoring system | sometimes | case study with revealed dashboards | M |
| [Bloomberg](bloomberg.md) | L + Python internals | deploy-down drill | resume + K8s scenarios | sometimes | communication / influence round | M |
| [Goldman Sachs](goldman-sachs.md) | L easy | lighter | I (logging, notifications) | ? | DevOps report, not SRE | M |
| [Intercom](intercom.md) | take-home + L (easy/medium) | ? | architecture | ? | coding round that extends your take-home | T |
| [Flipkart](flipkart.md) | L (DSA OA) | 502-under-load | resume / Redis | sometimes | reconstructed only | T |
| [Swiggy](swiggy.md) | OA + coding | Kafka lag, HPA | peak scaling | yes | reconstructed only | T |
| [Razorpay](razorpay.md) | OA | payment success-rate drop | payments infra, idempotency | yes | payments consistency | T |
| [Zomato](zomato.md) | DSA each round | Kafka lag, CS fundamentals | redesign your own project | sometimes | first-hand 2025 notes | M |

## Groupings

- **Big tech:** [Google](google.md), [Meta](meta.md), [Amazon](amazon.md), [Microsoft](microsoft.md), [Apple](apple.md), [Netflix](netflix.md), [LinkedIn](linkedin.md)
- **Payments and fintech:** [Stripe](stripe.md), [Mastercard](mastercard.md), [Visa](visa.md), [PayPal](paypal.md), [Revolut](revolut.md), [Coinbase](coinbase.md), [Block](block.md), [Razorpay](razorpay.md)
- **Infrastructure and observability:** [Datadog](datadog.md), [Cloudflare](cloudflare.md), [Elastic](elastic.md), [Grafana Labs](grafana-labs.md), [HashiCorp](hashicorp.md), [GitLab](gitlab.md), [Confluent](confluent.md)
- **Product companies:** [Uber](uber.md), [Airbnb](airbnb.md), [Shopify](shopify.md), [Atlassian](atlassian.md), [Booking.com](booking.md), [Spotify](spotify.md)
- **Dublin offices:** [Salesforce](salesforce.md), [Workday](workday.md), [Intercom](intercom.md), [Mastercard](mastercard.md)
- **Finance:** [Bloomberg](bloomberg.md), [Goldman Sachs](goldman-sachs.md)
- **India product companies:** [Flipkart](flipkart.md), [Swiggy](swiggy.md), [Zomato](zomato.md), [Razorpay](razorpay.md)

## Page template

Every page has: titles, evidence grade, last-checked date, a recruiter reminder, round by round, what's tested, prep tips, what's unknown (where relevant), and sources. If you add a company, copy an existing page and keep the same sections. See [CONTRIBUTING.md](../CONTRIBUTING.md).
