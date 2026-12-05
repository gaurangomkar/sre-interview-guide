# Meta (Production Engineer)

**Evidence:** strong · **Last checked:** 5 Dec 2026 · **Titles:** Production Engineer (PE), Meta's SRE equivalent

> **Confirm the loop with your recruiter.** Rounds change by team, level and location.

## Round by round (typical)

1. **Recruiter call.**
2. **Screen:** coding plus troubleshooting.
3. **Onsite / virtual loop:**
   - **Coding:** LeetCode-style problems, plus file and CSV processing.
   - **Troubleshooting / Linux internals:** one E4 candidate's round opened with "website isn't working" and "how to debug a Linux process", then about 30 questions on commands, signals, memory and processes in 45 minutes ([r/leetcode, Sep 2025](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/)).
   - **System design (infrastructure):** the same candidate got "distribute a file to a very large number of nodes, with minimal cost", verbal only, no diagrams, after preparing product-style design.
   - **Behavioural:** 4-5 scenarios with about 15 follow-ups; STAR helped (same report).

The PE bar is largely the same across PE teams and leans more toward systems fundamentals than Google SRE-SWE. PEs usually can't switch to SWE without interviewing ([r/sre, Jan 2026](https://www.reddit.com/r/sre/comments/1q11sgz/google_sreswe_to_meta_pe/)).

## What's tested

- Linux internals in depth: processes, signals, memory, filesystems, networking.
- Structured live debugging. Another candidate described open-ended "suppose you get no output, then what?" follow-ups after preparing with OS textbooks and Brendan Gregg's material ([r/leetcode, Mar 2025](https://www.reddit.com/r/leetcode/comments/1j9bcik/meta_production_interview_experience_rant/)).
- Cost-aware infrastructure design, not Facebook-product design.
- Values with deep follow-ups.

## Prep tips

- [Stage 0 Linux](../stages/stage-0-foundations/linux.md) until you can answer 30 rapid-fire questions without notes.
- [File distribution walkthrough](../interview/nalsd-walkthroughs.md#2-distribute-a-file-to-10000-nodes-cheaply), out loud, no diagram.
- Meta-tagged LeetCode mediums plus CSV-merge-style problems.
- Stories that survive three "why"s.

## Sources

- [r/leetcode: Meta PE E4 interview experience](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/) (Sep 2025)
- [r/leetcode: Meta production interview rant](https://www.reddit.com/r/leetcode/comments/1j9bcik/meta_production_interview_experience_rant/) (Mar 2025)
- [r/sre: Google SRE-SWE to Meta PE](https://www.reddit.com/r/sre/comments/1q11sgz/google_sreswe_to_meta_pe/) (Jan 2026)
