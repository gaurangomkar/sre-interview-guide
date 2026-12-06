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

1. A product team wants to launch while the budget is exhausted. What do you do? `hard`

   <details>
   <summary>Answer</summary>

   Go back to the error budget policy you agreed with them in advance; this is why you have one. Typically: releases that aren't reliability fixes pause until the budget recovers. If the business decides the launch matters more, that's a legitimate call for an accountable leader to make, but make it explicit, with the risk written down, extra safeguards (a canary, a feature flag, a rollback plan, staffing) and an agreement to prioritise reliability work afterwards. What you don't do is ignore the policy quietly.

   </details>

2. Why might an internal platform need a higher SLO than the product using it? `hard`

   <details>
   <summary>Answer</summary>

   Because many products depend on it and their availability compounds. If a product needs 99.9% and makes calls to several internal services in series, each of those needs to be noticeably more reliable for the product to hit its target. A platform at 99.9% under a product at 99.9% uses up the product's whole budget by itself.

   </details>

3. What does graceful degradation look like for a checkout page when the recommendations service is down? `hard`

   <details>
   <summary>Answer</summary>

   The page loads and checkout works without the recommendations block: hide it, show a static or cached list, or show popular items. The call to recommendations has a short timeout and a circuit breaker so a slow recommendations service doesn't slow the page down. Monitor the degraded mode so you know you're in it. The core flow, paying, never depends on a non-essential service.

   </details>

## Links

- [SRE Workbook: example error budget policy](https://sre.google/workbook/error-budget-policy/).
- [SRE book: embracing risk](https://sre.google/sre-book/embracing-risk/).
