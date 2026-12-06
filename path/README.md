# The path: beginner to staff depth

Four tiers, plus [learning tracks](../tracks/README.md) that follow one topic across all of them. The fourth is technical depth for staff roles; skip it if you're not aiming there yet. Each one ends with self-checks and a "you're ready when" bar. Pass them out loud before moving on.

```mermaid
flowchart LR
    subgraph T1[Beginner]
        cli[Command line] --> perm[Users and packages] --> txt[Text processing] --> sh[Shell] --> lin[Linux] --> nz[Networking from zero] --> net[Networking] --> git[Git] --> pz[Python from zero] --> py[Programming] --> cl[Cloud basics] --> mon[Monitoring basics]
    end
    subgraph T2[Intermediate]
        la[Linux admin] --> db[Data stores] --> ct[Containers] --> k8s[Kubernetes] --> kops[Kubernetes ops] --> cs[Cloud services] --> iac[IaC] --> ci[CI/CD] --> obs[Observability] --> slo[SLOs] --> inc[Incidents]
    end
    subgraph T3[Advanced / staff]
        ds[Distributed systems] --> nalsd[NALSD] --> rs[Reliability strategy] --> cap[Capacity] --> chaos[Chaos] --> toil[Toil] --> lead[Leadership]
    end
    subgraph T4[Staff depth]
        li[Linux internals] --> ni[Networking internals] --> ki[Kubernetes internals] --> dss[Distributed systems at scale] --> oas[Observability at scale] --> more[Capacity, runtimes, delivery, IaC, chaos]
    end
    T1 --> T2 --> T3 --> T4
    T2 --> IT[Interview track]
    T3 --> IT
    T4 --> IT
```

You can start the interview track once you've passed the intermediate tier if you already work in production; the advanced tier then runs alongside it. Track where you are with the [progress checklist](../progress-checklist.md).

| Tier | Pages |
|---|---|
| [1. Beginner](1-beginner/README.md) | [the shell and the filesystem](1-beginner/linux-command-line.md), [users, permissions and packages](1-beginner/linux-users-permissions-packages.md), [text processing](1-beginner/text-processing.md), [Linux](1-beginner/linux.md), [networking from zero](1-beginner/networking-from-zero.md), [networking](1-beginner/networking.md), [shell scripting](1-beginner/shell.md), [Git](1-beginner/git.md), [Python from zero](1-beginner/python-from-zero.md), [programming](1-beginner/programming.md), [cloud basics](1-beginner/cloud-basics.md), [monitoring basics](1-beginner/monitoring-basics.md) |
| [2. Intermediate](2-intermediate/README.md) | [Linux administration](2-intermediate/linux-admin.md), [data structures and algorithms](2-intermediate/algorithms.md), [data stores](2-intermediate/data-stores.md), [containers](2-intermediate/containers.md), [Kubernetes](2-intermediate/kubernetes.md), [Kubernetes operations](2-intermediate/kubernetes-ops.md), [cloud services](2-intermediate/cloud-services.md), [networking services and tools](2-intermediate/networking-services-and-tools.md), [security basics](2-intermediate/security-basics.md), [IaC](2-intermediate/iac.md), [config management](2-intermediate/config-management.md), [CI/CD](2-intermediate/cicd.md), [Prometheus hands-on](2-intermediate/prometheus-hands-on.md), [observability](2-intermediate/observability.md), [SLOs](2-intermediate/slos.md), [incidents and on-call](2-intermediate/incidents-and-oncall.md) |
| [3. Advanced / staff](3-advanced/README.md) | [distributed systems](3-advanced/distributed-systems.md), [NALSD](3-advanced/nalsd.md), [postmortems to study](3-advanced/postmortems-to-study.md), [reliability strategy](3-advanced/reliability-strategy.md), [capacity planning](3-advanced/capacity-planning.md), [chaos and game days](3-advanced/chaos-and-gamedays.md), [toil and automation](3-advanced/toil-and-automation.md), [service mesh and platform engineering](3-advanced/service-mesh-and-platform-engineering.md), [team practices](3-advanced/team-practices.md), [leadership and behavioural](3-advanced/leadership-and-behavioural.md), [AI in operations](3-advanced/ai-ops.md) |
| [4. Staff depth](4-staff/README.md) | [Linux internals](4-staff/linux-internals.md), [networking internals](4-staff/networking-internals.md), [Kubernetes internals](4-staff/kubernetes-internals.md), [distributed systems at scale](4-staff/distributed-systems-at-scale.md), [observability at scale](4-staff/observability-at-scale.md), [capacity planning math](4-staff/capacity-planning-math.md), [container runtime internals](4-staff/container-runtime-internals.md), [CI/CD and progressive delivery](4-staff/progressive-delivery.md), [IaC at scale](4-staff/iac-at-scale.md), [chaos engineering at scale](4-staff/chaos-engineering.md), [databases and storage](4-staff/databases-and-storage.md), [queues and streaming](4-staff/queues-and-streaming.md), [security and supply chain](4-staff/security-and-supply-chain.md), [cloud and multi-region](4-staff/cloud-and-multi-region.md), [incident leadership](4-staff/incident-leadership.md) |

## Where the old stages went

Earlier versions of this guide had five stages. Nothing was dropped; it was regrouped:

| Old stage | Now |
|---|---|
| 0. Foundations | Beginner |
| 1. Cloud, containers, delivery | cloud → Beginner (cloud basics); containers, Kubernetes, IaC, CI/CD → Intermediate |
| 2. Reliability operations | Intermediate |
| 3. Distributed systems and NALSD | Advanced |
| 4. Senior and staff | Advanced, with technical depth now in Staff depth |

## The running project

Labs build on one small app across all tiers so you end up with something you can talk about in interviews:

- **Beginner:** a tiny HTTP service in Python (or Go) behind Nginx with TLS, on a VM you control, with an uptime check and host metrics.
- **Intermediate:** the same service in a container, on Kubernetes, built by Terraform, deployed by a pipeline; then metrics, logs, traces, an SLO, a burn-rate alert and a game day.
- **Advanced:** retries with jitter, idempotency keys, a dependency that fails on purpose, an error-budget policy, a capacity plan, chaos experiments, automated toil.

Any small service works. A URL shortener, a "notes" API, or a fake payments endpoint (good for idempotency later) are all fine.
