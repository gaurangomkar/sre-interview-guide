# Interview track

Start this once you've passed the intermediate tier. If you already work in production, run it alongside the advanced tier. The goal is to walk into a specific company's loop knowing what it tests and having practised each round under time.

## Step 1: find out which track you're interviewing for

This matters more than anything else on this page. Reports that look contradictory ("it was all LeetCode", "it was all Linux") are usually both true because they're different tracks ([Coditioning](https://www.coditioning.com/blog/17/google-sre-interview-questions) says exactly this about Google).

| Track | Coding bar | Linux/troubleshooting | Design |
|---|---|---|---|
| Google SRE-SWE | SWE-level DSA | some | NALSD |
| Google SRE-SE | practical scripting | central | NALSD |
| Meta Production Engineer | LeetCode plus file/CSV work | central, internals-heavy | infra, often verbal |
| DevOps / platform at most companies | light to practical | Kubernetes and cloud heavy | infra |
| Payments companies (Stripe, PayPal, Mastercard, Visa) | varies | request path, TLS, timeouts | money-safe design (idempotency, retries) |

Ask the recruiter: what rounds, how long, which language, is coding practical or algorithmic, is there a take-home, is design product-style or infrastructure, and who's on the panel. Ask for it in writing if they'll give it.

## Step 2: practise the five round types

A typical senior SRE loop is a recruiter or hiring-manager screen, a technical screen, then four or five rounds covering troubleshooting, coding, design, reliability concepts and behavioural ([TechScreen 2026](https://techscreen.app/articles/site-reliability-engineer-interview-guide-2026)). The round that most often decides it is a live troubleshooting drill.

| Round | Page | Practise with |
|---|---|---|
| Coding | [rounds/coding.md](rounds/coding.md) | [worked solutions with tests](coding-solutions.md); practical problems daily; DSA if your track needs it |
| Linux and live troubleshooting | [rounds/linux-troubleshooting.md](rounds/linux-troubleshooting.md) | [scenario bank](troubleshooting-scenarios.md), [Kubernetes scenarios](kubernetes-scenarios.md), [60-second checklist](cheatsheets/linux-60-seconds.md), [rapid-fire questions](rapid-fire-linux.md) |
| Networking | [rounds/networking.md](rounds/networking.md) | request-path walkthroughs |
| Design / NALSD | [rounds/design.md](rounds/design.md) | [walkthroughs with numbers](nalsd-walkthroughs.md) |
| Behavioural | [rounds/behavioural.md](rounds/behavioural.md) | [STAR bank](star-bank.md) |

Interviewing for staff? Read [the staff SRE loop](staff-loop.md): what's been reported from staff loops, what the rounds look for, and worked example answers.

For questions candidates have actually reported, grouped by topic and linked to their sources, see [commonly reported questions](common-questions.md). To revise on your phone, import the [flashcards](flashcards/README.md) into Anki. For "tell me about an outage you've studied", use the [outage index](outage-index.md).

SLOs, observability and incidents don't usually get their own round; they show up inside troubleshooting, design and behavioural. Know the [error-budget math](cheatsheets/error-budget-math.md) cold.

At the end of each round you'll be asked what questions you have. [Questions to ask](questions-to-ask.md) has suggestions by interviewer type and what the answers tell you.

## Interviewing at Google?

Use the [Google SRE track](google/README.md). It covers how the loop and hiring committee work, a [42-day plan](google/study-plan.md), and a page per round: [NALSD](google/nalsd.md), [troubleshooting](google/troubleshooting.md), [Linux deep dives](google/linux-deep-dives.md), [coding](google/coding.md) and [Googleyness](google/googleyness.md), plus a [timed mock loop](google/mock-loop.md).

## Step 3: study your target companies

Read 2-3 pages in [companies/](../companies/README.md). Each page says how good its evidence is. Then confirm with the recruiter.

## Step 4: mocks

[mocks.md](mocks.md) has an interviewer script, follow-ups and a scoring rubric for each of the five round types, plus a 45-minute screen and a full mock loop. Do at least four before a real loop.

## Cheat sheets

- [Linux 60-second checklist](cheatsheets/linux-60-seconds.md)
- [Kubernetes first checks](cheatsheets/kubernetes-first-checks.md)
- [Error-budget math](cheatsheets/error-budget-math.md)
- [Interview one-pager](cheatsheets/interview-one-pager.md)

## What people commonly get wrong

From Reddit, X and LinkedIn threads collected for this guide:

- Preparing only product-style system design for an SRE/PE loop.
- Preparing the wrong Google track.
- Memorising commands without a method for using them.
- Jumping to a conclusion in troubleshooting instead of scoping first.
- Treating certifications as preparation. They help with screening; the interview tests debugging.
- Having no incident stories, or stories where the root cause comes before the mitigation.
