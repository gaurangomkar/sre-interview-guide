# 8-12 week interview intensive

For people who already run production systems and want to move. Assumes 6-10 hours a week. Weeks 11-12 are buffer; use them or don't.

Before week 1, ask your recruiter (or find out from the job post) which track you're interviewing for. Google SRE-SE and SRE-SWE are different interviews. So are Meta PE and Meta SWE, and Stripe's infrastructure and integration reliability roles. Preparing the wrong track is one of the most common ways people fail.

Interviewing at Google? Use the [42-day Google plan](../interview/google/study-plan.md) instead of weeks 1-10 here; it's day by day, with a gate at the end of each week.

| Week | Focus | Do |
|---|---|---|
| 1 | Diagnostic method, Linux internals refresh | [60-second checklist](../interview/cheatsheets/linux-60-seconds.md), processes/signals/memory/filesystems from the [Linux page](../path/1-beginner/linux.md), [error-budget math](../interview/cheatsheets/error-budget-math.md). Do scenarios 1-6 from the [bank](../interview/troubleshooting-scenarios.md). |
| 2 | Networking | Walk the request path end to end. TCP states, TIME_WAIT, DNS resolution, TLS handshake failures. Scenarios 7-10. |
| 3 | Practical coding | One problem a day: log parsing, file merge, rate limiter, retry wrapper. See [coding round](../interview/rounds/coding.md). Add LeetCode mediums only if your target loop is SWE-leaning. |
| 4 | Kubernetes in production | CrashLoopBackOff, exit 137, Service with no endpoints, NotReady vs MemoryPressure. [Kubernetes first checks](../interview/cheatsheets/kubernetes-first-checks.md). Scenarios 11-12. |
| 5-6 | NALSD and infra design | 3-4 timed problems from the [walkthroughs](../interview/nalsd-walkthroughs.md). Always include file distribution and a payments-style idempotency problem. |
| 7 | SLOs, incidents, observability | Practise "how would you alert on this", "trace one transaction", "first five minutes of a Sev1". Write or rewrite 8 [STAR stories](../interview/star-bank.md). |
| 8 | Target companies | Read 2-3 [company pages](../companies/README.md). Map your stories to their values round. Ask the recruiter to confirm the loop in writing. |
| 9-10 | Full mocks | Two a week from [mocks.md](../interview/mocks.md): troubleshoot, coding, NALSD, behavioural. Get someone else to run them if you can. |
| 11-12 | Buffer | Drill whatever the mocks showed was weak. |

## If you only have four weeks

Week 1: method + Linux + networking. Week 2: coding daily + troubleshooting drills. Week 3: two NALSD problems + STAR stories. Week 4: target company page + three mocks.
