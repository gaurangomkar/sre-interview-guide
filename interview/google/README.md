# Google SRE interview track

Everything in this guide that's specific to Google's SRE loop, in the order you'd use it. Start here, then follow the [day-by-day plan](study-plan.md).

Google's process changes by track, level, team and location. Treat this page as a map, and confirm the details with your recruiter.

## Contents

- [The two tracks](#the-two-tracks)
- [The loop](#the-loop)
- [How the decision is made](#how-the-decision-is-made)
- [Levels](#levels)
- [Logistics that catch people out](#logistics-that-catch-people-out)
- [The pages, round by round](#the-pages-round-by-round)
- [Are you ready?](#are-you-ready)
- [Sources](#sources)

## The two tracks

Google hires SREs on two ladders. The SRE book says 50-60% of SREs were hired through the standard Software Engineer process, and the rest were "very close to the Google Software Engineering qualifications (i.e., 85–99% of the skill set required)" with extra skills that are rare in software engineers, most often "UNIX system internals and networking (Layer 1 to Layer 3)" ([SRE book, Introduction](https://sre.google/sre-book/introduction/)). Today these are usually called:

| | SRE-SWE (Software Engineer, SRE) | SRE-SE (Systems Engineer, SRE) |
|---|---|---|
| Coding bar | the SWE bar: data structures and algorithms | practical: scripting, parsing, a small Unix tool, then make it production-ready |
| Linux and networking | asked, weighted less | central: internals and troubleshooting rounds |
| NALSD | yes | yes |
| Googleyness and leadership | yes | yes |
| Moving teams later | candidates report SRE-SWE can move to SWE teams | candidates report moving to SWE needs a separate process |

The last row comes from candidate and employee posts, not from Google, so check it with your recruiter if it matters to you. One Dublin SRE-SE candidate who passed found plenty of open SRE-SWE roles but no SRE-SE ones, and later wrote that Google wouldn't consider them for SRE-SWE without a new interview ([r/sre](https://www.reddit.com/r/sre/comments/1nq6ysc/google_srese_team_match/)).

**Ask your recruiter which track you're on before you prepare anything.** Reports that say "it was all LeetCode" and "it was all Linux" are usually both true, for different tracks ([Coditioning](https://www.coditioning.com/blog/17/google-sre-interview-questions)).

## The loop

```mermaid
flowchart LR
    A[Apply<br/>up to 3 jobs per 30 days] --> B[Hiring Assessment<br/>sometimes]
    B --> C[Recruiter call]
    C --> D[Technical screen<br/>45 min]
    D --> E[Loop<br/>4-5 interviews]
    E --> F[Hiring committee]
    F --> G[Team match]
    G --> H[Senior review<br/>and offer]
```

- **Applications:** "you can apply for up to three jobs every 30 days" ([Google Careers: how we hire](https://www.google.com/about/careers/applications/how-we-hire/)).
- **Assessment:** "you may be asked to take the Google Hiring Assessment, designed to measure workstyle skills", and sometimes a role-related one such as a coding exercise (same page).
- **Screen:** one or two 45-minute technical interviews. SE candidates report practical coding or Linux; SWE candidates report data structures and algorithms. See [companies/google.md](../../companies/google.md#recent-reports-2024-2026) for recent reports.
- **The loop:** "four or five interviews, each with an engineer. Each SRE interviewer has a specified topic to cover—e.g., programming, UNIX internals, networks, or troubleshooting", and one interview is non-abstract large system design ([;login:, "Hiring Site Reliability Engineers", June 2015](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers)). Candidates in 2024-2026 describe the same rounds, plus Googleyness and leadership.
- **In person:** "We've reintroduced in-person interviews for some roles. In many cases, you'll complete initial interviews virtually before coming onsite" ([Google Careers: interview tips](https://www.google.com/about/careers/applications/interview-tips/)). Sundar Pichai said in June 2025 that Google would "introduce at least one round of in-person interviews for people just to make sure the fundamentals are there" ([Lex Fridman Podcast #471 transcript](https://lexfridman.com/sundar-pichai-transcript/)). Practise on a whiteboard or paper, not only in an editor.

What each round looks like in practice:

| Round | What happens | Practise with |
|---|---|---|
| Coding (SE) | a practical task in a shared doc, often parse something or build a small tool, then extend it and handle bad input, scale and failures | [coding.md](coding.md) |
| Coding (SWE) | data structures and algorithms at the SWE bar | [algorithms](../../path/2-intermediate/algorithms.md), [coding solutions](../coding-solutions.md) |
| Troubleshooting | a simulated incident in conversation: you ask for output, they give it, you justify the next step | [troubleshooting.md](troubleshooting.md) |
| Linux and networking internals | "explain what happens when..." and follow-ups that go a layer deeper each time | [linux-deep-dives.md](linux-deep-dives.md), [rapid-fire questions](../rapid-fire-linux.md) |
| NALSD | design a concrete system with real numbers, "right down to the hardware" | [nalsd.md](nalsd.md) |
| Googleyness and leadership | behavioural and hypothetical questions | [googleyness.md](googleyness.md) |

## How the decision is made

No single interviewer decides, and neither does the hiring manager. From the ;login: article, written by Google SREs:

- Each interviewer writes "a hire/no-hire recommendation along with detailed written feedback".
- The decision "is not made by a manager; instead, it's made by a hiring committee before going to senior management for approval". Committee members come "from across the organization, including multiple locations and teams within SRE".
- The committee "has access to past scores and hiring decisions for each interviewer", so it can weight each interviewer's feedback by their track record.
- If feedback is borderline, the recruiter can ask for more interviews, or check that the panel was senior enough for your experience.

interviewing.io adds that the packet also holds your résumé, the recruiter's notes and any referral notes, and that the committee decides your level as well as hire or no hire ([interviewing.io: Google's hiring process](https://interviewing.io/guides/hiring-process/google)).

Google says it assesses four attributes in every candidate: general cognitive ability, role-related knowledge, leadership and Googleyness ([How We Hire at Google](https://www.youtube.com/watch?v=zhUgaKb0s5A)). The [Googleyness page](googleyness.md#what-google-says-it-assesses) has the details.

What this means for you:

- **Your interviewer writes notes for strangers.** Say your reasoning, numbers and trade-offs out loud so they end up in the write-up. A right answer you never explained looks like a guess.
- **Every round counts,** including the behavioural one: a weak Googleyness round can sink a strong loop ([Coditioning](https://www.coditioning.com/blog/17/google-sre-interview-questions)).
- **Level is decided from the same evidence.** interviewing.io reports candidates being offered a level below the one they interviewed for when the signal was good but not strong enough. Show senior behaviour (scoping, trade-offs, driving the conversation) in every round, not just the behavioural one.

## Levels

Google's engineering levels are usually given as L3 (entry, "Software Engineer II"), L4 ("Software Engineer III"), L5 (Senior), L6 (Staff) and L7 (Senior Staff) ([levels.fyi](https://www.levels.fyi/companies/google/salaries/software-engineer)). One EMEA candidate interviewing for "SWE III (SRE)", which is L4, described a scripting screen, a troubleshooting round run as a simulated incident, a Linux round and Googleyness ([toptechtransition](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)).

There's no public Google rubric by level. This is what this guide's pages look for at each level; it's my reading of the reports, not Google's:

| | L3-L4 | L5 | L6 |
|---|---|---|---|
| Coding | working, tested code; handles the follow-ups | clean code first time; raises edge cases and production concerns before asked | the same, plus how it'd run as a service and be operated by others |
| Troubleshooting | a method, the right commands, mitigation before root cause | drives the conversation; ranks hypotheses by likelihood and cost to test | also the systemic fix and how to stop the class of problem |
| NALSD | a working design with correct arithmetic | gets to "feasible" and "resilient" without prompting; costs it | owns the trade-offs; changes the design when the requirements change |
| Googleyness | clear STAR stories about your own work | stories where you led without authority | stories that changed how a team or several teams work |

The [staff SRE loop](../staff-loop.md) page has more on L6 and above.

## Logistics that catch people out

- **Language:** use the language you're best at. The 2015 article says candidates don't need to use one of Google's own languages. For SE coding, Python or Go are the common choices.
- **No IDE:** coding is often in a shared doc without autocomplete or a run button ([companies/google.md](../../companies/google.md)). Practise in a plain editor and say what you'd test.
- **Team match:** after the committee, you're matched with a team. It can take weeks or months. One Dublin SRE-SE candidate waited over three months, was told the scores stay valid for up to 24 months, and a year later still had no match ([r/sre](https://www.reddit.com/r/sre/comments/1nq6ysc/google_srese_team_match/)). Keep other processes going.
- **Accommodations:** Google's interview tips page says to set up any assistive technology you need, or tell them about "any other accommodation" and they'll help.

## The pages, round by round

| Page | What's in it |
|---|---|
| [Study plan](study-plan.md) | 42 days, day by day, with a gate at the end of each week and self-assessment rubrics per round |
| [NALSD](nalsd.md) | the Workbook method, a grading rubric, reference numbers, and six problems worked stage by stage |
| [Troubleshooting](troubleshooting.md) | five branching incidents: you choose the next step, then open what the interviewer would show you |
| [Linux deep dives](linux-deep-dives.md) | nine "explain what happens when..." answers, from boot to DNS, with commands that prove each layer |
| [Coding](coding.md) | SE-style problems with tested solutions in [coding/](../../coding/), and the follow-ups interviewers add |
| [Googleyness](googleyness.md) | the attributes, a question bank, a story-bank template, a worked story and a rubric |
| [Mock loop](mock-loop.md) | timed interviewer scripts for a full SE or SWE loop, with scoring and a committee-style write-up |
| [Labs 15-17](../../labs/) | break-and-fix labs for descriptor exhaustion, PID exhaustion and a dead DNS server, plus labs 01-14 |
| [Flashcards](../flashcards/README.md) | the self-check and quiz questions from these pages, in `sre-guide-google.csv` |

The general pages still apply: [rapid-fire Linux](../rapid-fire-linux.md), the [60-second checklist](../cheatsheets/linux-60-seconds.md), the [error-budget math](../cheatsheets/error-budget-math.md) and the [STAR bank](../star-bank.md).

## Are you ready?

You're ready when you can do all of these without notes, out loud, inside the time:

- [ ] Solve two of the [coding problems](coding.md) you haven't seen, in 35 minutes each, in a plain editor, including at least one follow-up.
- [ ] Work two [troubleshooting scenarios](troubleshooting.md) with a friend playing the interviewer, reaching mitigation in under 20 minutes.
- [ ] Give the two-minute answer for any [deep dive](linux-deep-dives.md), then go two layers deeper when asked "and then?".
- [ ] Take one [NALSD problem](nalsd.md) from requirements to a costed, resilient design in 45 minutes, with arithmetic you'd defend.
- [ ] Tell six stories from your [story bank](googleyness.md#story-bank-template), each in under three minutes, covering all four attributes.
- [ ] Score "hire" or better on every round of the [mock loop](mock-loop.md) with two different mock interviewers.

The [progress checklist](../../progress-checklist.md#google-sre-track) has the same list with the labs.

## Sources

- [SRE book: Introduction](https://sre.google/sre-book/introduction/)
- [;login:, June 2015: "Hiring Site Reliability Engineers"](https://www.usenix.org/publications/login/june15/hiring-site-reliability-engineers) (Chris Jones, Todd Underwood and Shylaja Nukala, Google)
- [Google Careers: how we hire](https://www.google.com/about/careers/applications/how-we-hire/) and [interview tips](https://www.google.com/about/careers/applications/interview-tips/)
- [How We Hire at Google](https://www.youtube.com/watch?v=zhUgaKb0s5A) (Google Careers, YouTube)
- [Lex Fridman Podcast #471: Sundar Pichai, transcript](https://lexfridman.com/sundar-pichai-transcript/) (June 2025)
- [interviewing.io: Google's hiring process](https://interviewing.io/guides/hiring-process/google)
- [levels.fyi: Google software engineer levels](https://www.levels.fyi/companies/google/salaries/software-engineer)
- [r/sre: Google SRE-SE team match](https://www.reddit.com/r/sre/comments/1nq6ysc/google_srese_team_match/)
- [Coditioning: Google SRE interview questions](https://www.coditioning.com/blog/17/google-sre-interview-questions)
- [toptechtransition: Google SRE interview](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4) (Dec 2025)
- Candidate reports collected on [companies/google.md](../../companies/google.md)
