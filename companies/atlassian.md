# Atlassian

**Evidence:** strong (official interview guide) · **Last checked:** 5 Dec 2026 · **Titles:** Site Reliability Engineer, Senior/Principal SRE

> **Confirm the loop with your recruiter.** The official guide is dated 2023; check it's still current for your role.

## Round by round

From Atlassian's own [SRE Craft interview guide](https://www.atlassian.com/dam/jcr%3A101aa8a4-c417-4388-b843-73747629191c/SRE_Craft_Guide.pdf):

| Round | Length | What happens |
|---|---|---|
| Coding | 60 min | Write and run code in your own IDE (or CodePair), screen shared. Tests matter; the guide suggests brushing up on TDD. Show alternative approaches and why you picked one. |
| System design | 60 min | Design a solution starting simple and adding complexity. Clarify first; performance and reliability count. |
| **SRE Craft** | 60 min | Given a generic system diagram: assess its health, troubleshoot a problem they present, then discuss reliability metrics and practices. Interactive; think aloud. |
| Management | 60 min | Scenario-based: driving outcomes, applying lessons, managing conflict, initiative. |
| Values | 45 min | Behavioural questions mapped to Atlassian's five values. The guide lists example prompts for each. |

After the interviews, a separate hiring committee makes the decision from the written feedback ([engineering interview handbook](https://www.atlassian.com/company/careers/resources/interviewing/engineering)). The handbook also says design questions "ladder": follow-ups get harder or easier depending on how you do.

**Candidate report (US, Apr 2024, [Jointaro](https://www.jointaro.com/interviews/companies/atlassian/experiences/site-reliability-engineer-united-states-april-18-2024-no-offer-negative-34e49f72/)):** two screens, a prep call and six rounds. Coding was a middleware URL router and a multi-user rate limiter. The candidate felt each problem had an extra, opinionated requirement you couldn't see coming.

## What's tested

The Craft round (health assessment, troubleshooting, metrics), clean adaptable code with tests, practical design, values.

## Prep tips

- For Craft: practise looking at a system diagram and saying what you'd measure on each box (golden signals, saturation, dependencies) before you get a problem.
- Write code that's easy to extend; expect a late requirement change.
- Map stories to the five values using the prompts in the guide.

## Sources

- [Atlassian SRE Craft interview guide (PDF)](https://www.atlassian.com/dam/jcr%3A101aa8a4-c417-4388-b843-73747629191c/SRE_Craft_Guide.pdf)
- [Atlassian engineering interview handbook](https://www.atlassian.com/company/careers/resources/interviewing/engineering)
- [Jointaro: Atlassian SRE, US](https://www.jointaro.com/interviews/companies/atlassian/experiences/site-reliability-engineer-united-states-april-18-2024-no-offer-negative-34e49f72/) (Apr 2024)
