# 12-month zero-to-hero plan

For career changers and early-career engineers. Assumes about 8-12 hours a week. If you already work in ops or backend, take each stage's self-check first and skip the weeks you can already pass.

| Weeks | Stage | What you should have at the end |
|---|---|---|
| 1-10 | [Stage 0](../stages/stage-0-foundations/README.md) | Comfortable in a Linux shell. Can explain TCP, DNS, TLS and HTTP. A small Python tool in Git. Pass the diagnosis self-check. |
| 11-20 | [Stage 1](../stages/stage-1-cloud-containers-delivery/README.md) | The Stage 0 app containerised, running in a local Kubernetes cluster, built with Terraform, deployed by a pipeline that can roll back. |
| 21-28 | [Stage 2](../stages/stage-2-reliability-operations/README.md) | Metrics, logs and traces on that app. An SLO and a burn-rate alert. One game day and a written postmortem. |
| 29-34 | [Stage 3](../stages/stage-3-distributed-systems/README.md) | Retries with jitter and idempotency in the app. Three NALSD problems worked on paper, one of them timed. |
| 35-40 | [Stage 4](../stages/stage-4-senior-staff/README.md) | An error-budget policy, a one-page capacity plan, one automated piece of toil. Optional chaos experiment and AI-ops note. |
| 41-48 | [Interview track](../interview/README.md) | Daily practical coding, troubleshooting drills, two mocks a week, 8 STAR stories, 2-3 company pages read. Start applying. |
| 49-52 | Buffer | Holidays, illness, a stage that took longer. It will happen. |

## Weekly rhythm

- **2 sessions of reading** (an hour each): the stage README and one or two of its links.
- **2 sessions of lab work** (2 hours each): build it, break it, write down what you saw.
- **1 short self-test** (30 minutes): answer the practice questions out loud. Record yourself if you can stand it.

## A few rules

- Keep a lab notebook (a Git repo of markdown is fine). Interviewers ask "tell me about something you debugged". Your notebook is where those stories come from.
- Don't stack certifications as a finish line. If you want one, CKA or a cloud associate cert near the end of Stage 1 is enough.
- If you're stuck on a stage for more than three extra weeks, move on and come back. Stage 2 often makes Stage 1 click.

The overall shape (foundations first, then projects, then interviews) matches the 12-month roadmaps that get shared on X, for example [Willie The SRE Guy's plan](https://x.com/willie_sre/status/2053435036251128258). The difference here is the self-checks between stages.
