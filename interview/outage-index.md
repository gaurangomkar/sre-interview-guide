# Outage index

Public outages grouped by what went wrong, so you can pick an example that fits the question. Interviewers at staff level often say "tell me about an outage you've studied": have one or two ready for each pattern below, with the trigger, why it spread, how it was found and fixed, and what you'd change.

Every row's facts come from the linked write-up, and the "Covered in" column points to the page in this guide that discusses it in more depth. For a bigger collection, see [danluu/post-mortems](https://github.com/danluu/post-mortems) and the [postmortems to study](../path/3-advanced/postmortems-to-study.md) page, which also has a lab to try.

## A change went everywhere at once

Code had staged rollouts. Config, rules, content and data often didn't.

| Outage | What happened | The lesson | Covered in |
|---|---|---|---|
| [Cloudflare, 2 July 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/) | A WAF rule with a regular expression that backtracked enormously was deployed globally at once and exhausted CPU. 27 minutes of outage. | Treat rules and config as deploys. Stage them. | [Progressive delivery](../path/4-staff/progressive-delivery.md) |
| [CrowdStrike, 19 July 2024](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/) | A content update for the Windows sensor crashed Windows hosts. Fixes included staggered deployment starting with a canary. | A content channel needs the same canarying as code. | [Progressive delivery](../path/4-staff/progressive-delivery.md) |
| [Google Cloud, 12 June 2025](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW) | A code path ran only when a particular policy change arrived. Policy data with blank fields replicated globally in seconds and hit a null pointer. Restarts then caused a herd effect on Spanner. | Feature-flag new code paths, handle bad data, and use randomised exponential backoff on recovery. | [Progressive delivery](../path/4-staff/progressive-delivery.md) |

## A person or a script did the wrong thing, and safeguards were missing

| Outage | What happened | The lesson | Covered in |
|---|---|---|---|
| [AWS S3 us-east-1, February 2017](https://aws.amazon.com/message/41926/) | A command meant to remove a few servers had an input entered incorrectly and removed a larger set. Restarting took hours. | Limit the rate and size of destructive changes, and refuse to go below minimum capacity. | [IaC at scale](../path/4-staff/iac-at-scale.md) |
| [GitLab, 31 January 2017](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/) | While fixing replication, an engineer wiped the data directory on the primary. The `pg_dump` backups had been failing silently. | A backup you haven't restored is a hope. Alert when backup jobs fail. | [Databases and storage](../path/4-staff/databases-and-storage.md) |

## Automation raced or acted on stale state

| Outage | What happened | The lesson | Covered in |
|---|---|---|---|
| [AWS DynamoDB us-east-1, 19-20 October 2025](https://aws.amazon.com/message/101925/) | A latent race condition in DynamoDB's DNS management system left an empty DNS record for the regional endpoint. EC2's droplet management system, which depends on DynamoDB, then entered a state of congestive collapse while recovering. | Check-then-act races in automation (a fencing token or compare-and-swap on the plan generation would prevent this), DNS as a single point of failure, and recovery paths that need their own backpressure. | [Cloud and multi-region](../path/4-staff/cloud-and-multi-region.md) |
| [AWS us-east-1, December 2021](https://aws.amazon.com/message/12721/) | Automated scaling triggered congestion on an internal network; monitoring was affected too. | Automation can create the load that breaks the network it runs on. | [Distributed systems at scale](../path/4-staff/distributed-systems-at-scale.md) |

## Network, routing and DNS

| Outage | What happened | The lesson | Covered in |
|---|---|---|---|
| [Facebook, 4 October 2021](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/) | A backbone maintenance command disconnected the data centres. DNS servers saw no healthy backbone and withdrew their own BGP announcements, as designed. | Health-driven route withdrawal has a sharp edge. Out-of-band access has to work when the network doesn't. | [Networking internals](../path/4-staff/networking-internals.md) |
| [GitHub, 21 October 2018](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/) | 43 seconds of lost connectivity between the US East hub and the primary data centre led to 24 hours and 11 minutes of degraded service. Orchestrator promoted West Coast primaries while some East Coast writes were unreplicated. | Automatic failover is a data-consistency decision, not just an availability one. | [Distributed systems at scale](../path/4-staff/distributed-systems-at-scale.md) |

## Shared control planes and overload

| Outage | What happened | The lesson | Covered in |
|---|---|---|---|
| [Roblox, October 2021](https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021) | A new streaming feature in Consul under unusually high load plus a BoltDB performance issue caused a 73-hour outage. One Consul cluster supported many workloads. | Don't let one control plane serve everything. | [Distributed systems at scale](../path/4-staff/distributed-systems-at-scale.md) |
| [OpenAI, 11 December 2024](https://status.openai.com/incidents/ctrsv3lwd797) | A new telemetry service made expensive Kubernetes API calls that scaled with cluster size. The API servers fell over, DNS-based discovery failed once caches expired, and fixing it needed the broken control plane. | Roll out by cluster size, know which data-plane functions need the control plane, and keep break-glass access. | [Kubernetes internals](../path/4-staff/kubernetes-internals.md) |
| [Slack, 4 January 2021](https://slack.engineering/slacks-outage-on-january-4th-2021/) | Traffic after the holidays plus cloud network problems plus autoscaling. | Load, dependency problems and autoscaling interact. | [Postmortems to study](../path/3-advanced/postmortems-to-study.md) |

## Data stores

| Outage | What happened | The lesson | Covered in |
|---|---|---|---|
| [Sentry, 2015: transaction ID wraparound](https://blog.sentry.io/transaction-id-wraparound-in-postgres/) | A major outage of Sentry's hosted service from PostgreSQL transaction ID wraparound. | Monitor `age(datfrozenxid)` and the oldest transaction. | [Databases and storage](../path/4-staff/databases-and-storage.md) |
| GitLab 2017 and GitHub 2018 | Both appear above. | Restore tests; failover that preserves data. | [Databases and storage](../path/4-staff/databases-and-storage.md) |

## Communication shared fate with production

| Outage | What happened | The lesson | Covered in |
|---|---|---|---|
| [AWS S3, 2017](https://aws.amazon.com/message/41926/), [AWS Kinesis, 2020](https://aws.amazon.com/message/11201/) | AWS couldn't update its Service Health Dashboard: in 2017 because the admin console depended on S3, in 2020 because the posting tool used Cognito. | Status pages and incident tools must not depend on the thing that's down. | [Incident leadership](../path/4-staff/incident-leadership.md) |
| [Facebook, October 2021](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/) | Internal tools went down with the products. | Keep out-of-band communication and access. | [Incident leadership](../path/4-staff/incident-leadership.md) |

## How to use this page

1. Pick one outage per section and read the original write-up.
2. For each, write four lines: trigger, why it spread, how it was detected, how it was mitigated.
3. Answer "what would you change?" with one prevention, one detection and one recovery improvement.
4. Say it out loud in two minutes, then try it again with the [staff loop](staff-loop.md) in mind.

## Checkpoint: you can now

- Name an example outage for each of the seven patterns.
- Retell any of them in two minutes with the trigger, the spread, detection, mitigation and your changes.
- Say which of the patterns your own systems are most exposed to.

**Next:** the [postmortems to study](../path/3-advanced/postmortems-to-study.md) page has the lab, and [incident leadership](../path/4-staff/incident-leadership.md) covers running the response.
