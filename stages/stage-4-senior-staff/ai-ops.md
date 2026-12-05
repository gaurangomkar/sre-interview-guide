# AI in operations

This comes up more in senior conversations and design reviews than in screening rounds, but you'll be asked about it. Have opinions grounded in how things fail.

## What to understand

### Using AI to help operate systems

- Useful today: summarising incidents and timelines, searching runbooks and past postmortems, drafting queries, suggesting likely causes from recent changes.
- Risky: letting an agent take actions in production without limits.
- Think in **autonomy levels**: suggest only → act with human approval → act automatically within a narrow scope → act broadly. Move up a level only with evidence.
- Guardrails for anything that acts:
  - scoped, read-mostly credentials,
  - small blast radius and rate limits,
  - a clear abort and **automatic rollback if SLOs get worse after it acts**,
  - an audit log of every action and the reason,
  - a human who can turn it off.
- The question people keep asking on X in 2026 is a good interview question too: what happens when the agent's first fix makes things worse? Your answer should include detection, rollback and a cap on how many actions it can take.

### Operating AI/LLM systems

- New things to observe: token counts, cost per request, latency (time to first token and total), tool-call errors, refusal rates, quality evaluations.
- Redact prompts and outputs in logs where they may contain personal data.
- Dependencies on model providers are dependencies like any other: timeouts, fallbacks, rate limits, SLOs.

## Lab

Write a one-page "safe autonomy" note for a bot that rolls back deploys automatically when the error-rate SLI drops. Cover: what it may do, what it may never do, when it stops, how a human overrides it, and how you'd know it's misbehaving.

## Self-check questions

1. What guardrails would you put on an auto-remediation agent?
2. How would you monitor an LLM-backed feature?
3. When would you not automate a remediation?

## Links

- [google-sre-skills](https://github.com/mawero83/google-sre-skills): agent playbooks grounded in sre.google, including `ai-supports-sre`.
- [OpenTelemetry docs](https://opentelemetry.io/docs/): look at the generative AI semantic conventions.
- [sre.google books](https://sre.google/books/). The second edition of the SRE book (2026) covers AI and SRE; not all of it is free.
