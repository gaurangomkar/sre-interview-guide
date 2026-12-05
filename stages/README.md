# Stages

Work through these in order. Each stage ends with a self-check. Pass it out loud before moving on.

```mermaid
flowchart LR
    S0[Stage 0<br>Linux, shell, networking,<br>Git, Python] --> S1[Stage 1<br>cloud, containers,<br>Kubernetes, IaC, CI/CD]
    S1 --> S2[Stage 2<br>observability, SLOs,<br>incidents]
    S2 --> S3[Stage 3<br>distributed systems,<br>NALSD]
    S3 --> S4[Stage 4<br>strategy, capacity,<br>chaos, toil]
    S2 --> IT[Interview track<br>rounds, mocks,<br>company pages]
    S3 --> IT
    S4 --> IT
    L[Labs 01-07] -.-> S0
    L -.-> S1
    L -.-> S2
```

You can start the interview track after Stage 2 if you already work in production; Stages 3 and 4 then run alongside it. Track where you are with the [progress checklist](../progress-checklist.md).

| Stage | Topics |
|---|---|
| [0. Foundations](stage-0-foundations/README.md) | [Linux](stage-0-foundations/linux.md), [shell](stage-0-foundations/shell.md), [networking](stage-0-foundations/networking.md), [Git](stage-0-foundations/git.md), [programming](stage-0-foundations/programming.md) |
| [1. Cloud, containers, delivery](stage-1-cloud-containers-delivery/README.md) | [cloud](stage-1-cloud-containers-delivery/cloud.md), [containers](stage-1-cloud-containers-delivery/containers.md), [Kubernetes](stage-1-cloud-containers-delivery/kubernetes.md), [IaC](stage-1-cloud-containers-delivery/iac.md), [CI/CD](stage-1-cloud-containers-delivery/cicd.md) |
| [2. Reliability operations](stage-2-reliability-operations/README.md) | [observability](stage-2-reliability-operations/observability.md), [SLOs](stage-2-reliability-operations/slos.md), [incidents and on-call](stage-2-reliability-operations/incidents-and-oncall.md) |
| [3. Distributed systems](stage-3-distributed-systems/README.md) | [distributed systems](stage-3-distributed-systems/distributed-systems.md), [NALSD](stage-3-distributed-systems/nalsd.md), [postmortems to study](stage-3-distributed-systems/postmortems-to-study.md) |
| [4. Senior and staff](stage-4-senior-staff/README.md) | [reliability strategy](stage-4-senior-staff/reliability-strategy.md), [capacity planning](stage-4-senior-staff/capacity-planning.md), [chaos and game days](stage-4-senior-staff/chaos-and-gamedays.md), [toil and automation](stage-4-senior-staff/toil-and-automation.md), [team practices](stage-4-senior-staff/team-practices.md), [AI in operations](stage-4-senior-staff/ai-ops.md) |

## The running project

Labs build on one small app across all stages so you end up with something you can talk about in interviews:

- **Stage 0:** a tiny HTTP service in Python (or Go) behind Nginx with TLS, on a VM you control.
- **Stage 1:** the same service in a container, on Kubernetes, built by Terraform, deployed by a pipeline.
- **Stage 2:** metrics, logs, traces, an SLO, a burn-rate alert, a game day.
- **Stage 3:** retries with jitter, idempotency keys, a dependency that fails on purpose.
- **Stage 4:** an error-budget policy, a capacity plan, chaos experiments, automated toil.

Any small service works. A URL shortener, a "notes" API, or a fake payments endpoint (good for idempotency later) are all fine.
