# Google

**Evidence:** strong · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer, Software (SRE-SWE); Site Reliability Engineer, Systems (SRE-SE)

> **Preparing for Google?** The [Google SRE track](../interview/google/README.md) has the full process (hiring committee, levels, team match), a 42-day plan, a page per round and a timed mock loop. This page collects the candidate reports.
>
> **Confirm the loop with your recruiter.** Rounds change by track, level, team and location. Ask which track you're on before you prepare anything.

## Two tracks, two interviews

- **SRE-SWE** shares the coding bar with SWE and can move to SWE later.
- **SRE-SE** coding is usually practical scripting; Linux and troubleshooting carry more weight.

A Staff SRE-SE interviewer on Reddit said SE coding is usually "real world" (parse a log over the network, then add difficulty) and DSA mostly comes in when a candidate is between SE and SWE ([r/sre](https://www.reddit.com/r/sre/comments/1hzm5s3/sre_se_google/); the post itself has since been removed by moderators). [Coditioning](https://www.coditioning.com/blog/17/google-sre-interview-questions) makes the same point: "all LeetCode" and "all Linux" reports are both true because the tracks differ.

## Round by round (typical)

1. **Recruiter screen.**
2. **Technical screen** (~45 min): coding or Linux, depending on track.
3. **Onsite / virtual loop:**
   - **SRE-SE:** practical coding/scripting, troubleshooting, Unix/Linux internals, NALSD, Googleyness and leadership.
   - **SRE-SWE:** usually several DSA rounds, plus NALSD and behavioural. One L3 SRE-SWE report had three coding rounds and a behavioural round ([r/leetcode, Aug 2026](https://www.reddit.com/r/leetcode/comments/1w0czfm/l3_sre_at_google/)).

Coding is often in a shared doc with no IDE, sometimes with the problem given verbally.

### Recent reports (2024-2026)

| When | Track, location | What they described | Source |
|---|---|---|---|
| Sep 2024 | SRE-SE L4, India | a Linux/devops pre-screen; then coding (three LeetCode-medium-style questions that got harder), troubleshooting a 502, Linux/Unix fundamentals (parent and child processes, system calls), and "design a system which pushes updates to physical devices" | [r/sre](https://www.reddit.com/r/sre/comments/1fhki82/) (see note) |
| Jul 2025 | SE SRE, Bengaluru | a DSA phone screen; onsite system design ("design a logging system with high availability"), Linux/Unix and debugging | [Jointaro](https://www.jointaro.com/interviews/companies/google/experiences/se-sre-bengaluru-karnataka-july-1-2025-no-offer-positive-6aed3bc1/) |
| Dec 2025 | SWE III (SRE), EMEA | 45-minute scripting screen (parse a file, then productionise the script); troubleshooting errors after a deploy, run as a simulated incident in a shared doc; a Linux round that opened with "what happens when you type a URL"; Googleyness | [toptechtransition](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4) |
| Aug 2026 | SRE-SWE L3 | three coding rounds and a behavioural round | [r/leetcode](https://www.reddit.com/r/leetcode/comments/1w0czfm/l3_sre_at_google/) |
| 2025 | SRE-SE, Dublin (considered L3) | passed coding, Linux/Unix internals and behavioural rounds; then over three months in team match with no SRE-SE openings, still unmatched a year later; told scores are valid for up to 24 months | [r/sre](https://www.reddit.com/r/sre/comments/1nq6ysc/google_srese_team_match/) |

All self-reported. Note on the Sep 2024 row: the r/sre post itself is a candidate asking for prep advice; the round-by-round description is from that thread, and Reddit now blocks automated checks, so I couldn't re-read it in Dec 2026. Treat that row as unverified. The Jointaro page blocks automated checks, so I read it once and couldn't re-check it later. A LinkedIn post retelling a friend's Google SRE loop (scripting on parent and child processes and converting human-readable sizes to bytes, a three-tier architecture and debugging round, then a hiring manager round) fits the same pattern, but it's second-hand.

## What's tested

- **Practical coding:** parse a log, count status codes, then extend it. A Dec 2025 SWE III (SRE) candidate in EMEA described a 45-minute scripting screen: parse a file, then make the script production-ready ([toptechtransition](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)). A "count the 400s in a flat file" question is often repeated for Google, but I couldn't trace it to a readable first-hand post, so treat it as unverified.
- **Linux:** interrupts, signal masks, process states, hard vs soft links, inodes, load average, zombies, traceroute, what happens to tmux when SSH drops ([Prepfully](https://prepfully.com/interview-guides/google-site-reliability-engineer)).
- **Troubleshooting:** back-and-forth; you ask for command output, they give it. No dashboard.
- **NALSD:** non-abstract design with real numbers, for example joining logs written in several datacenters ([SRE Workbook ch. 12](https://sre.google/workbook/non-abstract-design/), [Prepfully](https://prepfully.com/interview-guides/google-site-reliability-engineer)).
- **Googleyness:** a weak values round can sink a strong technical loop ([Coditioning](https://www.coditioning.com/blog/17/google-sre-interview-questions)).
- Kubernetes and IaC don't reliably come up.

## Prep tips

- SE: [Linux (beginner tier)](../path/1-beginner/linux.md), the [scenario bank](../interview/troubleshooting-scenarios.md), and practical coding daily.
- SWE: DSA (mediums, some hards) in a plain doc, plus NALSD.
- Both: work the [NALSD walkthroughs](../interview/nalsd-walkthroughs.md) with arithmetic out loud. Read Workbook chapter 12 twice.

## Sources

- [r/sre: Google SRE-SE L4 experience](https://www.reddit.com/r/sre/comments/1fhki82/) (Sep 2024)
- [Jointaro: Google SE SRE, Bengaluru](https://www.jointaro.com/interviews/companies/google/experiences/se-sre-bengaluru-karnataka-july-1-2025-no-offer-positive-6aed3bc1/) (Jul 2025)
- [toptechtransition: Google SRE interview](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4) (Dec 2025)
- [r/sre: SRE SE @google](https://www.reddit.com/r/sre/comments/1hzm5s3/sre_se_google/) (Jan 2025; removed by moderators since)
- [r/sre: Google SRE-SE team match](https://www.reddit.com/r/sre/comments/1nq6ysc/google_srese_team_match/) (2025)
- [;login:, June 2015: Hiring Site Reliability Engineers](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers) (written by Google SREs)
- [r/leetcode: L3 SRE at Google](https://www.reddit.com/r/leetcode/comments/1w0czfm/l3_sre_at_google/) (Aug 2026)
- [r/sre: LC grind or advanced K8s](https://www.reddit.com/r/sre/comments/1shvm3a/lc_grind_or_advanced_k8s_to_cry_alone/) (Apr 2026)
- [Prepfully: Google SRE guide](https://prepfully.com/interview-guides/google-site-reliability-engineer)
- [Coditioning: Google SRE interview questions](https://www.coditioning.com/blog/17/google-sre-interview-questions)
- [SRE Workbook: non-abstract large system design](https://sre.google/workbook/non-abstract-design/)
