# Reliability strategy

## What to understand

- **Error-budget policy:** agreed in advance with product, signed off by someone senior. Typical contents: what counts against the budget, what happens when it's exhausted (feature freeze for risky changes, reliability work prioritised), exceptions, and how disputes are escalated. The point is that the decision is made calmly before the incident, not argued during it.
- **Choosing targets:** match what users need and what the business will pay for. Each extra nine costs roughly an order of magnitude more effort. Internal dependencies need to be more reliable than the services built on them.
- **Composite availability:** a service can't be more available than its hard dependencies multiplied together, unless it degrades gracefully when they fail.
- **Graceful degradation:** serve stale data, hide a non-critical feature, queue writes. Decide what the product does when each dependency is down.
- **Risk register:** list the ways the system could fail, rough likelihood and impact, and what you're doing about each. Review quarterly.

## Lab

Write an error-budget policy for your service (one page). Then write the email you'd send to a product manager the day the budget runs out.

## Self-check questions

1. A product team wants to launch while the budget is exhausted. What do you do?
2. Why might an internal platform need a higher SLO than the product using it?
3. What does graceful degradation look like for a checkout page when the recommendations service is down?

## Links

- [SRE Workbook: example error budget policy](https://sre.google/workbook/error-budget-policy/).
- [SRE book: embracing risk](https://sre.google/sre-book/embracing-risk/).
