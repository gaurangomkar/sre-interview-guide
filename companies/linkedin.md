# LinkedIn

**Evidence:** strong · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer, Senior SRE

> **Confirm the loop with your recruiter.** The Systems & Infrastructure SWE track is a different, more DSA-heavy interview.

## Round by round

Reports have been fairly consistent for years, and candidates say the same questions repeat.

**Senior SRE, India, Mar 2025 ([Jointaro](https://www.jointaro.com/interviews/companies/linkedin/experiences/senior-sre-india-march-11-2025-no-offer-positive-9680fd85/)):** two rounds.

1. **Coding:** FizzBuzz, an API question, merge and sort two lists.
2. **Operational:** how `curl` works, monitoring a three-tier architecture, moving a file to 10,000 servers.

**Fuller loops ([Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm), 2020-2022 reports):**

1. HackerRank coding screen.
2. Networking: TCP/IP, ARP, DNS resolution, sharding, scaling, caching.
3. A full round on Linux memory management (virtual memory, swap, swappiness).
4. Code review: find bugs in a backup script and a log parser.
5. Situation-based system design.
6. Live troubleshooting: an Apache server returning 400s and 500s.

Another Glassdoor report describes troubleshooting a misbehaving system live in several steps ("Why is this process crashing?"), and another lists the operations questions as SSH end to end, one file to 10,000 servers, and monitoring three tiers.

**Different track:** a 2025 Systems & Infrastructure SSE loop was DSA plus high-level design (a distributed job scheduler) ([LeetCode discuss](https://leetcode.com/discuss/post/6487244/)).

## What's tested

Unix debugging fluency, practical coding, thinking at fleet scale (fan-out, not a `scp` loop), methodical live debugging.

## Prep tips

- LinkedIn's own [School of SRE](https://linkedin.github.io/school-of-sre/) is its onboarding curriculum. Do it.
- [File distribution walkthrough](../interview/nalsd-walkthroughs.md#2-distribute-a-file-to-10000-nodes-cheaply).
- [Scenario 13](../interview/troubleshooting-scenarios.md#13-apachenginx-returning-400s-and-500s-at-the-same-time) (400s and 500s at once).

## Sources

- [Jointaro: LinkedIn Senior SRE, India](https://www.jointaro.com/interviews/companies/linkedin/experiences/senior-sre-india-march-11-2025-no-offer-positive-9680fd85/) (Mar 2025)
- [Glassdoor: LinkedIn SRE interview questions](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm)
- [LeetCode discuss: LinkedIn SSE, Bangalore](https://leetcode.com/discuss/post/6487244/) (Mar 2025, different track)
- [School of SRE](https://linkedin.github.io/school-of-sre/)
