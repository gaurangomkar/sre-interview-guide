# Swiggy

**Evidence:** thin (reconstructed) · **Last checked:** 5 Dec 2026 · **Titles:** Platform Engineer, SRE, DevOps Engineer

> **Confirm the loop with your recruiter.** Public SRE/platform reports for Swiggy are limited.

## What's described

[DevOps Network](https://devopsnetwork.in/interview-experiences/swiggy/swiggy-platform-engineer-apr-2026-mt9l8v2t-g5y8) has an Apr 2026 Platform Engineer write-up that it says is "compiled by our team" and partly a reconstruction. It describes a recruiter screen, a CV-based technical round, an online test, two technical rounds and a hiring-manager round. One technical round centres on:

- a Kafka consumer-lag incident (how it was detected, slow consumer vs partition imbalance, why adding consumers without partitions does nothing),
- an HPA policy for a service with lunch and dinner peaks, and whether to scale on CPU or a custom order-rate metric.

## Background worth knowing

Swiggy's own engineering blog describes daily load swinging from about 100K to 300K rpm at lunch and around 500K rpm at dinner for one storefront service, with a high fan-out microservice architecture ([bytes.swiggy.com](https://bytes.swiggy.com/engineering-challenges-at-swiggy-430dea6c86a3), 2021). That's why peak scaling and cascading failure are natural topics.

## What's unknown

The real round structure for SRE.

## Prep tips

[Scenario 16](../interview/troubleshooting-scenarios.md#16-kafka-consumer-lag-is-growing) (Kafka lag), HPA on custom metrics, scheduled pre-scaling for known peaks, and fan-out failure isolation.

## Sources

- [DevOps Network: Swiggy Platform Engineer, 2026](https://devopsnetwork.in/interview-experiences/swiggy/swiggy-platform-engineer-apr-2026-mt9l8v2t-g5y8) (reconstruction)
- [Swiggy Bytes: engineering challenges at Swiggy](https://bytes.swiggy.com/engineering-challenges-at-swiggy-430dea6c86a3) (background)
