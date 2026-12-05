# FAQ

Questions that come up again and again in SRE threads on Reddit, X and LinkedIn. Where an answer depends on someone else's data, it links to it. Where it's my opinion, it says so.

## Career switching

### Can I become an SRE without a CS degree?

Yes. Most SRE job ads ask for experience running production systems, not a degree, and Google's own SRE book describes hiring a large share of SREs for skills like "UNIX system internals and networking (Layer 1 to Layer 3)" on top of near-SWE coding ([SRE book, chapter 1](https://sre.google/sre-book/introduction/)). What you can't skip is the material in the [beginner tier](path/1-beginner/README.md). Interviews test Linux, networking and coding whether or not you have a degree.

### I'm in support / sysadmin / QA / backend. What's my fastest route?

My opinion, based on the threads collected for this guide:

- **Sysadmin or support:** you already have the troubleshooting instinct. Your gap is usually coding and cloud. Spend most of your time on [programming](path/1-beginner/programming.md) and the [intermediate tier](path/2-intermediate/README.md).
- **Backend developer:** you have the coding. Your gap is Linux internals, networking and operating something at 3 am. Do the beginner-tier self-checks honestly, then the [labs](labs/README.md).
- **QA:** you know how to break things on purpose and write it down, which is half of chaos engineering. Build the [running project](path/README.md#the-running-project) and put it on GitHub.

The most common route people describe is an internal move: join a company in an adjacent role, volunteer for on-call and incident work, and move across. The r/sre FAQ puts it as championing production health, and says "being oncall and flailing during some major outages can be a fast track" ([r/sre FAQ](https://www.reddit.com/r/sre/comments/1kqlh9u/faq_how_does_one_become_an_sre/)).

### DevOps engineer, platform engineer, SRE, production engineer: what's the difference?

The titles overlap so much at most companies that the job description matters more than the title. The rough differences:

- **SRE:** owns reliability of services against SLOs, with on-call and a mandate to push back on launches. Google's version is in the [SRE book](https://sre.google/sre-book/introduction/); the [Workbook](https://sre.google/workbook/how-sre-relates/) has a chapter on how SRE relates to DevOps.
- **Platform engineer:** builds the internal platform (CI/CD, Kubernetes, paved roads) that other teams deploy on.
- **DevOps engineer:** usually pipelines, infrastructure as code and cloud. Sometimes it means exactly the same as SRE.
- **Production engineer:** Meta's title, closest to SRE with a heavier Linux and systems bar ([Meta page](companies/meta.md)).

In interviews this matters because the rounds differ. Read the company page and ask the recruiter.

### Do I need certifications?

They help get past a CV filter, especially for cloud roles and in some regions. They don't get you through a troubleshooting round. If you do one, the hands-on exams ([CKA](https://www.cncf.io/training/certification/cka/), for example) are worth more than multiple-choice ones, because the preparation is closer to the work.

### How long does it take?

The [12-month plan](plans/12-month-zero-to-hero.md) assumes 8-12 hours a week from close to zero. If you already work in production, the [8-12 week intensive](plans/8-12-week-interview-intensive.md) is aimed at you. Either way, the measure is the self-checks, not the calendar.

### Do I need to grind LeetCode?

It depends on the track. For Google SRE-SWE, yes: you're held to the SWE coding bar. For most SRE, DevOps and platform roles, coding rounds are practical (parse a log, call an API, automate a task). Not everywhere, though: one 2026 r/sre commenter who interviewed at eight companies said it was LeetCode "90% of the time" ([r/sre](https://www.reddit.com/r/sre/comments/1shvm3a/lc_grind_or_advanced_k8s_to_cry_alone/)). Check the [company page](companies/README.md) and ask the recruiter. See [coding round](interview/rounds/coding.md).

## What's the difference between the SRE-SE and SRE-SWE tracks?

These are Google's two SRE hiring tracks.

- **SRE-SWE (Software Engineering):** hired through the standard software engineer process, so coding rounds are at the SWE bar (data structures and algorithms), plus NALSD and behavioural. Can usually move to a SWE role later.
- **SRE-SE (Systems Engineering):** coding is more practical scripting; Linux internals, troubleshooting and networking carry more weight. NALSD and behavioural rounds are shared.

The split goes back to how Google describes its SRE hiring: 50-60% hired as software engineers, and 40-50% who were "very close" to the SWE bar and had extra systems skills, most often Unix internals and networking ([SRE book, chapter 1](https://sre.google/sre-book/introduction/)). The book also says they had "found no practical difference in performance between engineers from the two tracks".

Reports from candidates that look contradictory ("it was all LeetCode" and "it was all Linux") are usually both true, because they're from different tracks ([Coditioning](https://www.coditioning.com/blog/17/google-sre-interview-questions)). More detail and recent reports are on the [Google page](companies/google.md).

**Which one should you aim for?** If you're comfortable with algorithm problems at the SWE bar, SWE keeps more doors open. If your strength is systems and you'd rather spend prep time on Linux and troubleshooting, SE plays to it. Ask the recruiter which track the role is before you start preparing; people regularly prepare for the wrong one.

Other companies mostly don't split SRE like this, but the same tension shows up. Meta's PE role leans towards systems (Linux, kernel, networking). Replies in a Jan 2026 r/sre thread said it's one interview bar across PE teams and that moving from PE to SWE means interviewing again; I could only read those replies through search snippets, so treat that as unverified ([r/sre](https://www.reddit.com/r/sre/comments/1q11sgz/google_sreswe_to_meta_pe/)).

## Levels and salary

I'm not putting salary numbers in this repo, because they go out of date quickly and depend on location, level and company. Use these instead, and check the date and sample size on whatever you look at:

- **[Levels.fyi: Site Reliability Engineer](https://www.levels.fyi/t/software-engineer/title/site-reliability-engineer)** has self-reported total compensation (base, stock, bonus) by company, level and location. It skews towards large US tech companies. Use the location filter for your city.
- **[Levels.fyi](https://www.levels.fyi/)** also maps level names between companies, which helps when one company's "Senior" is another's "SRE II".
- **[Stack Overflow Developer Survey 2025: work](https://survey.stackoverflow.co/2025/work)** has median salary by role and country. SRE isn't a separate role there; "DevOps engineer or professional" is the closest.
- **Glassdoor** company pages have salary reports by title and location, with smaller samples per role. Several company pages in [companies/](companies/README.md) link to the Glassdoor interview page for that company.

Some practical points that apply to every source:

- Compare total compensation, not base. Stock can be most of it at large tech companies.
- Level matters more than title. Ask the recruiter which level the role is and what the band is; many will tell you.
- On-call pay differs a lot between companies and countries. Ask about it directly; it's a fair question.

## Using this guide

### Where do I start if I already work as an SRE?

Take the [beginner](path/1-beginner/README.md) and [intermediate](path/2-intermediate/README.md) tier self-checks without opening the answers. Whatever you can't answer out loud is where to start. Then go to the [interview track](interview/README.md).

### What if my company isn't listed, or its page is wrong?

Read [CONTRIBUTING.md](CONTRIBUTING.md) and open an issue or a pull request. Public sources only, please: a link to a candidate report, a blog post or an official careers page.

### Are the labs safe to run on my laptop?

Yes. They only use Docker containers and a local kind cluster, and each one has a `cleanup.sh`. Lab 02 fills a 64 MB tmpfs volume (memory, not your disk). See [labs/README.md](labs/README.md).
