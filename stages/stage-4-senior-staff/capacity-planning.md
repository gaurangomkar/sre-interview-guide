# Capacity planning

## What to understand

- **Forecast demand:** organic growth from historical trends, plus known events (launches, sales, seasonal peaks, marketing campaigns). Talk to the business; the graph won't tell you about next month's campaign.
- **Know your per-unit capacity:** load test to find how much one instance can handle at your latency SLO, not at 100% CPU.
- **Headroom:** enough spare to lose a failure domain (N+1 or N+2 zones) and absorb a spike, plus lead time to get more.
- **Lead time:** cloud instances take minutes; quota increases, reserved capacity and physical hardware take weeks or months.
- **Cost:** capacity you don't use is money. Right-size, autoscale, and know which costs scale with traffic.
- **Cold starts and caches:** if you scale out during a spike, new instances have cold caches and may make things worse at first.

Interview prompts in this area: a sharp scale-up (Google NALSD reports), lunch/dinner peaks at food-delivery companies, sale-day spikes at payments companies.

## Lab

One-page capacity plan for your app: current peak QPS, per-instance capacity at SLO (load test it), forecast for 12 months with one planned event, instances needed with N+1 across zones, and cost.

## Self-check questions

1. How do you find the real capacity of one instance?
2. Traffic is expected to triple for a one-day event in six weeks. What do you do this week?
3. Why might autoscaling not save you in a sudden spike?

## Links

- [SRE Workbook: managing load](https://sre.google/workbook/managing-load/).
- [SRE book: software engineering in SRE](https://sre.google/sre-book/software-engineering-in-sre/) (the Auxon capacity-planning case study).
