# Apple

**Evidence:** strong (but loops differ a lot by team) · **Last checked:** 5 Dec 2026 · **Titles:** SRE (Apple Services / IS&T, iCloud and others)

> **Confirm the loop with your recruiter.** One candidate wrote that "the whole process can be completely different from team to team" ([Blind](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp)).

## Round by round

**Services loop with offer (Blind, Jun 2024):**

1. **Recruiter + hiring-manager screen:** LeetCode easy, low-level Linux (`ls -l`, file descriptors, inodes, fork/exec, IPC, virtual memory), behavioural.
2. **Virtual onsite:**
   - **Systems internals:** SSH broken with console access only; `/proc`; how the shell interprets a command.
   - **SRE / networking:** TCP, TLS, HTTP, DNS, the path of a request to icloud.com.
   - **Coding:** LeetCode easy and medium.
   - **System design:** a GitHub clone with load balancing and observability.
   - **Manager and senior-manager conversations.**

The same candidate said there were no IaC or Kubernetes questions, and that the process took months.

**Another loop (Cupertino, Oct 2024, [Jointaro](https://www.jointaro.com/interviews/companies/apple/experiences/sre-engineer-cupertino-ca-october-1-2024-no-offer-neutral-684cc021/)):** hiring-manager behavioural, Kubernetes (controllers and operators, request path for authenticating to the cluster), coding (easy/medium), systems/Linux/debugging (expected low-level networking stack and Linux call-stack knowledge), and architecture (design a GitHub clone).

**iCloud SRE, London (May 2025, [Reliability Whisperer](https://reliabilitywhisperer.substack.com/p/05-2025apple-icloud-sre-interview)):** hiring-manager screen on incident experience, a LeetCode string/array screen, then a 4-5 hour full loop.

A 2026 LinkedIn post by Nainu Wadhwa (no stable link) described an "SRE (Python)" loop with three technicals (Linux + Python; Python automation; Docker/Kubernetes/EKS/CI/CD/incidents) and a hiring-manager round.

## What's tested

Low-level Linux and networking, thought process, behavioural fit. Kubernetes on some teams, not others.

## Prep tips

- [Stage 0 Linux](../stages/stage-0-foundations/linux.md) and [networking](../stages/stage-0-foundations/networking.md) in depth.
- [Scenario 7](../interview/troubleshooting-scenarios.md#7-ssh-refused-or-hanging-you-have-console-access-only) (SSH with console only).
- Ask the recruiter whether the team expects Kubernetes.

## Sources

- [Blind: Apple SRE interview experience (offer)](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp) (Jun 2024)
- [Jointaro: Apple SRE, Cupertino](https://www.jointaro.com/interviews/companies/apple/experiences/sre-engineer-cupertino-ca-october-1-2024-no-offer-neutral-684cc021/) (Oct 2024)
- [Reliability Whisperer: Apple iCloud SRE](https://reliabilitywhisperer.substack.com/p/05-2025apple-icloud-sre-interview) (May 2025)
- LinkedIn post by Nainu Wadhwa (Jan 2026, no stable link)
