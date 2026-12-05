# Confluent

**Evidence:** thin · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer

> **Confirm the loop with your recruiter.** There are three first-hand SRE reports, from 2018, 2019 and 2021. Nothing recent.

## What's known

**SRE, Bengaluru, 2019, offer ([Jointaro](https://www.jointaro.com/interviews/companies/confluent/experiences/site-reliability-engineer-bengaluru-november-1-2019-accepted-offer-positive-a34183d4/)):** five one-hour rounds.

1. **Coding** (CoderPad): parse and merge two CSVs by rules, filter, compute a value, sort and print.
2. **Scripting:** Linux, plus Docker internals, orchestration and scheduling.
3. **Operational:** start from a basic system layout and expand it as resources and requirements change.
4. **Design:** a design question sent three days before; you prepare a written report (service dependencies, data model, cloud architecture) and get grilled on it.
5. **Behavioural.**

Example questions from that report: Docker daemon vs Docker Machine vs a VM; how `traceroute` and `ping` help debugging; Docker layering; making a game with a local MySQL highly available and secure.

**SRE, London, Jan 2021, no offer ([Jointaro](https://www.jointaro.com/interviews/companies/confluent/experiences/site-reliability-engineer-london-england-january-1-2021-no-offer-negative-93000166/), also on [Glassdoor](https://www.glassdoor.sg/Interview/Confluent-Site-Reliability-Engineer-Interview-Questions-EI_IE1048428.0,9_KO10,35.htm)):** four interviews plus a technical exam.

1. Call with a hiring manager.
2. Short call with the line manager for the role.
3. Technical interview.
4. A technical exam done offline, with a week to complete it.
5. A "New Hire Panel" of around ten people.

**SRE, London, Nov 2018 (same [Glassdoor page](https://www.glassdoor.sg/Interview/Confluent-Site-Reliability-Engineer-Interview-Questions-EI_IE1048428.0,9_KO10,35.htm)):** an informal call with the engineer setting up the European SRE team, then a shared-editor coding interview with two exercises. The candidate was then asked to prepare an architecture for a SaaS service like Confluent's own Kafka as a Service, to discuss for a couple of hours onsite. The process stalled over relocation, so the onsite isn't described.

**The common thread across all three:** a design or technical exercise you prepare in advance (a report sent three days early, an offline exam, a Kafka-as-a-service architecture), then defend in front of engineers.

## What's unknown

Whether this shape still holds, and how it differs for Confluent Cloud SRE roles today. Recent public reports are mostly for software engineer roles.

## Prep tips

Kafka and Kubernetes reliability, CSV/log-processing coding, and practice writing a short design document under a deadline. Know roughly how a managed Kafka service would be run: multi-tenant brokers, partition rebalancing, upgrades without downtime, and what a customer sees when a broker dies.

## Sources

- [Jointaro: Confluent SRE, London](https://www.jointaro.com/interviews/companies/confluent/experiences/site-reliability-engineer-london-england-january-1-2021-no-offer-negative-93000166/) (Jan 2021)
- [Glassdoor: Confluent SRE interviews](https://www.glassdoor.sg/Interview/Confluent-Site-Reliability-Engineer-Interview-Questions-EI_IE1048428.0,9_KO10,35.htm) (2018-2021)
- [Jointaro: Confluent SRE, Bengaluru](https://www.jointaro.com/interviews/companies/confluent/experiences/site-reliability-engineer-bengaluru-november-1-2019-accepted-offer-positive-a34183d4/) (2019)

Recent reports welcome via [PR](../CONTRIBUTING.md).
