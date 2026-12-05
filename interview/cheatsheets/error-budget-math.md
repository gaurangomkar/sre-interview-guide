# Error-budget math

## Nines

| SLO | per 30 days | per 365 days | per week |
|---|---|---|---|
| 99% | 7 h 12 min | 3.65 days | 1 h 40.8 min |
| 99.5% | 3 h 36 min | 1.83 days | 50.4 min |
| 99.9% | 43.2 min | 8.76 h | 10.08 min |
| 99.95% | 21.6 min | 4.38 h | 5.04 min |
| 99.99% | 4.32 min | 52.6 min | 1.01 min |
| 99.999% | 25.9 s | 5.26 min | 6.05 s |

30 days = 43,200 min. 365 days = 525,600 min. A week = 10,080 min.

## Request-based budgets

If you serve 100 million requests in 30 days at 99.9%, you can fail 100,000 of them.

## Burn rate

burn rate = (observed error ratio) / (1 − SLO)

At 99.9%, an error ratio of 1.44% is a burn rate of 14.4: 2% of a 30-day budget gone in one hour.

| Page/ticket | Budget spent | Window (long / short) | Burn rate |
|---|---|---|---|
| page | 2% | 1 h / 5 min | 14.4 |
| page | 5% | 6 h / 30 min | 6 |
| ticket | 10% | 3 days / 6 h | 1 |

Source: [SRE Workbook, alerting on SLOs](https://sre.google/workbook/alerting-on-slos/).

## Composite availability

- Serial dependencies multiply: 99.9% × 99.9% × 99.9% ≈ 99.7%.
- Independent parallel replicas: 1 − (1 − a)^n. Two 99% replicas → 99.99%, if failures really are independent.
