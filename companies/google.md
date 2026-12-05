# Google

**Evidence:** strong · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer, Software (SRE-SWE); Site Reliability Engineer, Systems (SRE-SE)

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

## What's tested

- **Practical coding:** parse a log, count status codes (a 2026 comment mentioned counting 400s from a flat file, [r/sre](https://www.reddit.com/r/sre/comments/1shvm3a/lc_grind_or_advanced_k8s_to_cry_alone/)), then extend it.
- **Linux:** interrupts, signal masks, process states, hard vs soft links, inodes, load average, zombies, traceroute, what happens to tmux when SSH drops ([Prepfully](https://prepfully.com/interview-guides/google-site-reliability-engineer)).
- **Troubleshooting:** back-and-forth; you ask for command output, they give it. No dashboard.
- **NALSD:** non-abstract design with real numbers, for example joining logs written in several datacenters ([SRE Workbook ch. 12](https://sre.google/workbook/non-abstract-design/), [Prepfully](https://prepfully.com/interview-guides/google-site-reliability-engineer)).
- **Googleyness:** a weak values round can sink a strong technical loop ([Coditioning](https://www.coditioning.com/blog/17/google-sre-interview-questions)).
- Kubernetes and IaC don't reliably come up.

## Prep tips

- SE: [Stage 0 Linux](../stages/stage-0-foundations/linux.md), the [scenario bank](../interview/troubleshooting-scenarios.md), and practical coding daily.
- SWE: DSA (mediums, some hards) in a plain doc, plus NALSD.
- Both: work the [NALSD walkthroughs](../interview/nalsd-walkthroughs.md) with arithmetic out loud. Read Workbook chapter 12 twice.

## Sources

- [r/sre: SRE SE @google](https://www.reddit.com/r/sre/comments/1hzm5s3/sre_se_google/) (Jan 2025; removed by moderators since)
- [r/leetcode: L3 SRE at Google](https://www.reddit.com/r/leetcode/comments/1w0czfm/l3_sre_at_google/) (Aug 2026)
- [r/sre: LC grind or advanced K8s](https://www.reddit.com/r/sre/comments/1shvm3a/lc_grind_or_advanced_k8s_to_cry_alone/) (Apr 2026)
- [Prepfully: Google SRE guide](https://prepfully.com/interview-guides/google-site-reliability-engineer)
- [Coditioning: Google SRE interview questions](https://www.coditioning.com/blog/17/google-sre-interview-questions)
- [SRE Workbook: non-abstract large system design](https://sre.google/workbook/non-abstract-design/)
