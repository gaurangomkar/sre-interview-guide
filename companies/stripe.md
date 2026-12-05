# Stripe

**Evidence:** strong, but depends on track · **Last checked:** 5 Dec 2026 · **Titles:** Software Engineer (incl. infrastructure), Integration Reliability Engineer (IRE)

> **Confirm the loop with your recruiter.** Stripe's SWE, infrastructure and IRE loops are different. Don't mix up reports.

## Round by round

**SWE, Feb 2026 ([r/InterviewCoderHQ](https://www.reddit.com/r/InterviewCoderHQ/comments/1r0hr05/stripe_swe_interview_experience_fulltime_onsite/))**, useful for contrast:

- Practical API/ledger-style coding.
- A rate limiter with distributed follow-ups.
- Webhook delivery design: retries, backoff, at-least-once, dedupe, signatures, observability.
- Behavioural / project deep dive.

**Integration Reliability Engineer ([r/stripe](https://www.reddit.com/r/stripe/comments/1hovh2q/stripe_integration_reliability_engineer_interview/)):**

- 30-minute team screen.
- 45-minute Ruby code-comprehension round: read unfamiliar code, explain it, find bugs against a spec.

**Bug squash / bug bash** is a common Stripe technical format: run the test suite, reproduce each failure, trace from the failing test, make a minimal fix, re-run, and narrate as you go ([aicodinground.com guide](https://aicodinground.com/guides/stripe-bug-bash-interview); secondary). Integration-style rounds give you a repo and API docs and look at logs, timeouts, bounded retries and concurrent load.

## What's tested

Real-world correctness (idempotency, retries, money safety), debugging in someone else's codebase, communicating under ambiguity. Less "explain `ls -l`" than Google SE or Meta PE.

## Prep tips

- [Webhook walkthrough](../interview/nalsd-walkthroughs.md#3-webhook-delivery) and [rate limiter walkthrough](../interview/nalsd-walkthroughs.md#4-rate-limiter-one-host-then-distributed).
- Practise fixing failing tests in an unfamiliar open-source repo, out loud.
- IRE: read Ruby until it's comfortable.

## Not known

No first-hand public report of a loop titled "Stripe SRE" was found. Write-ups claiming one should be treated as reconstructions.

## Sources

- [r/InterviewCoderHQ: Stripe SWE onsite](https://www.reddit.com/r/InterviewCoderHQ/comments/1r0hr05/stripe_swe_interview_experience_fulltime_onsite/) (Feb 2026)
- [r/stripe: Integration Reliability Engineer interview](https://www.reddit.com/r/stripe/comments/1hovh2q/stripe_integration_reliability_engineer_interview/)
- [aicodinground.com: Stripe bug bash guide](https://aicodinground.com/guides/stripe-bug-bash-interview) (secondary)
