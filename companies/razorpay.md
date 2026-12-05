# Razorpay

**Evidence:** thin · **Last checked:** 5 Dec 2026 · **Titles:** SRE, Senior SRE, DevOps/Infrastructure Engineer

> **Confirm the loop with your recruiter.**

## What's described

**LinkedIn post, Nov 2026 ([Saurav Chaudhary](https://www.linkedin.com/posts/sauravstwt_senior-sre-interview-at-razorpay-round-activity-7525460054876110849-15Qs)), "Senior SRE interview at Razorpay":** a list of questions by round. It doesn't say clearly whether it's the author's own interview.

1. **Design and systems:** idempotency end to end when a retry double-charges; what scales and breaks first when UPI traffic spikes 5×; multi-region with data-residency rules; secrets and key rotation for card data; SLOs for payment success rate.
2. **Production scenarios:** success rate drops from 98% to 91% in five minutes (bank side or ours?); latency to one acquirer is up; a queue backs up while consumers look healthy; a deploy passed every test and failed in production; incident comms when merchants lose revenue.
3. **Leadership:** shipping during a freeze, prioritising reliability debt, a junior engineer causing an incident, earning trust with compliance.

**Reconstructed:** [DevOps Network](https://devopsnetwork.in/interview-experiences/razorpay/razorpay-devops-infrastructure-engineer-feb-2026-py7f7) (Feb 2026, DevOps/Infrastructure) describes an OA, an API/SQL/Kubernetes round (idempotency keys enforced by a unique constraint; sizing requests and limits), a UPI-style payment infrastructure design (queues, saga/compensation when credit fails after debit, success-rate and p99 alerts), culture fit and HR. It's built from job postings and other reports.

There's also an [r/developersIndia thread](https://www.reddit.com/r/developersIndia/comments/1gb5jm3/had_the_worst_interview_experience_of_my_life/) about a bad Razorpay interview experience; the role isn't clearly SRE.

## What's unknown

A first-hand, round-by-round SRE loop.

## Prep tips

The payments themes are consistent across sources: [multi-region payments walkthrough](../interview/nalsd-walkthroughs.md#5-multi-region-payments-api-with-idempotency), [scenario 15](../interview/troubleshooting-scenarios.md#15-payment-success-rate-dropped), and leadership stories about freezes and reliability debt.

## Sources

- [LinkedIn post by Saurav Chaudhary](https://www.linkedin.com/posts/sauravstwt_senior-sre-interview-at-razorpay-round-activity-7525460054876110849-15Qs) (Nov 2026)
- [DevOps Network: Razorpay DevOps/Infrastructure, 2026](https://devopsnetwork.in/interview-experiences/razorpay/razorpay-devops-infrastructure-engineer-feb-2026-py7f7) (reconstruction)
- [r/developersIndia thread](https://www.reddit.com/r/developersIndia/comments/1gb5jm3/had_the_worst_interview_experience_of_my_life/)
