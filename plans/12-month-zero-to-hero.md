# 12-month zero-to-hero plan

For career changers and early-career engineers. Assumes about 8-12 hours a week. If you already work in ops or backend, take each tier's self-checks first and skip the weeks you can already pass.

| Weeks | Tier | What you should have at the end |
|---|---|---|
| 1-12 | [Beginner](../path/1-beginner/README.md) | Comfortable in a Linux shell. Can explain TCP, DNS, TLS and HTTP. A small Python tool in Git. A VM, network and IAM role built in one cloud. An uptime check on your app. Labs 02 and 05 done. |
| 13-22 | [Intermediate](../path/2-intermediate/README.md), first half | The beginner app containerised, running in a local Kubernetes cluster, built with Terraform, deployed by a pipeline that can roll back. Labs 01, 03, 04 and 06 done. |
| 23-30 | [Intermediate](../path/2-intermediate/README.md), second half | Metrics, logs and traces on that app. An SLO and a burn-rate alert. One game day and a written postmortem. Lab 07 done. |
| 31-40 | [Advanced / staff](../path/3-advanced/README.md) | Retries with jitter and idempotency in the app. Three NALSD problems worked on paper, one of them timed. An error-budget policy, a one-page capacity plan, one automated piece of toil, eight STAR stories. Optional chaos experiment and AI-ops note. |
| 41-48 | [Interview track](../interview/README.md) | Daily practical coding, troubleshooting drills, two mocks a week, 8 STAR stories, 2-3 company pages read. Start applying. |
| 49-52 | Buffer | Holidays, illness, a tier that took longer. It will happen. |

## Weekly rhythm

- **2 sessions of reading** (an hour each): the tier README and one or two of its pages.
- **2 sessions of lab work** (2 hours each): build it, break it, write down what you saw.
- **1 short self-test** (30 minutes): answer the practice questions out loud. Record yourself if you can stand it.

## A few rules

- Keep a lab notebook (a Git repo of markdown is fine). Interviewers ask "tell me about something you debugged". Your notebook is where those stories come from.
- Don't stack certifications as a finish line. If you want one, CKA or a cloud associate cert partway through the intermediate tier is enough.
- If you're stuck on one part for more than three extra weeks, move on and come back. Observability and SLOs often make Kubernetes click.

The overall shape (foundations first, then projects, then interviews) matches the 12-month roadmaps that get shared on X, for example [Willie The SRE Guy's plan](https://x.com/willie_sre/status/2053435036251128258). The difference here is the self-checks and "ready when" bars between tiers.
