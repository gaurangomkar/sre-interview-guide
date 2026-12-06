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

1. What guardrails would you put on an auto-remediation agent? `hard`

   <details>
   <summary>Answer</summary>

   Start read-only, then suggest actions for a human to approve, and allow autonomous action only for a small allow-list of reversible actions (restart a pod, scale up, roll back a deploy) with rate limits and blast-radius limits (one cell or a few percent of hosts at a time). Give it least-privilege credentials, a kill switch, a full audit log of what it saw and did, and a dry-run mode. Stop automatically if the situation gets worse after an action. Review its actions like you'd review a new on-call engineer's.

   </details>

2. How would you monitor an LLM-backed feature? `hard`

   <details>
   <summary>Answer</summary>

   Like any service (latency, errors, cost per request, provider rate limits and outages), plus quality, which doesn't show up as an error: sample outputs for human or automated evaluation, track user feedback signals, watch for drift after model or prompt changes, and check for safety issues like leaking data or following injected instructions. Version prompts and models so you can correlate quality changes with deploys, and have a fallback when the provider is down.

   </details>

3. When would you not automate a remediation? `hard`

   <details>
   <summary>Answer</summary>

   When the action is irreversible or hard to undo (deleting data, failing over a database); when the trigger is ambiguous and a wrong call is costly; when the situation is rare, so the automation would be poorly tested; when "fixing" the symptom would hide a real problem (restarting a leaking process forever); or when the system involved is the one the automation itself depends on.

   </details>

## Links

- [google-sre-skills](https://github.com/mawero83/google-sre-skills): agent playbooks grounded in sre.google, including `ai-supports-sre`.
- [OpenTelemetry docs](https://opentelemetry.io/docs/): look at the generative AI semantic conventions.
- [sre.google books](https://sre.google/books/). The second edition of the SRE book (2026) covers AI and SRE; not all of it is free.
