# Questions to ask your interviewers

Most rounds end with "do you have any questions for me?" Use it. You learn whether the job is one you want, and good questions show you know what SRE work looks like in practice.

The questions below are suggestions, grouped by who you're talking to. Pick two or three per round; don't read a list. A question you actually care about beats a clever one.

## What you're trying to find out

SRE jobs with the same title vary a lot. The things that most change your day:

- **How much of the job is operations versus engineering.** Google's SRE book describes a goal of keeping toil below 50% of each SRE's time ([Eliminating Toil](https://sre.google/sre-book/eliminating-toil/)). Many teams don't track it at all.
- **What on-call is like.** How often you're on call, how often you get paged, and what happens after a bad week. The same book suggests at most two incidents per 12-hour shift as an upper bound, with a median near zero ([Being On-Call](https://sre.google/sre-book/being-on-call/)).
- **Whether the team can say no.** Can SRE push back on a launch, hand a noisy service back, or spend error budget on reliability work? Or is SRE a renamed ops team that takes every ticket?
- **Where the job leads.** What a senior or staff engineer does here, and whether anyone has been promoted on the team recently.

## Recruiter or first screen

- What does the interview loop look like, and which rounds are coding, design, troubleshooting or behavioural?
- Is the coding round practical scripting or algorithm problems? What language can I use?
- Which team is this for, or is team matching after the offer?
- What level are you hiring for, and how is level decided?

These are logistics questions. Asking them early is normal and helps you prepare (see [interview/README.md](README.md)).

## Hiring manager

- What would you want me to have done after six months?
- What are the biggest reliability problems the team has right now?
- How is the team's time split between project work, on-call and tickets? Is that measured?
- How is on-call set up: rotation size, primary and secondary, follow-the-sun, compensation?
- Roughly how many pages does a typical on-call week bring? What happened the last time it was a bad week?
- Does the team have SLOs, and what happens when a service burns through its error budget?
- How does SRE work with product engineering teams? Who owns a service in production?
- What's the last thing the team pushed back on, and how did it go?
- How do people grow here? What does a staff SRE on this team work on?
- Why is this role open?

## SRE or engineer peer

- What did you get paged for last week?
- Walk me through a recent incident. What changed afterwards?
- What does a normal day look like when you're not on call?
- What part of the stack do you wish you could rewrite?
- How long does it take for a change to reach production? What happens when a deploy goes wrong?
- How much of the infrastructure is code (Terraform, Kubernetes manifests, config management) versus click-ops?
- Which runbooks are good and which ones are out of date?
- What do you like most here, and what would you change?

## Staff, principal or director

- What's the biggest reliability risk to the business over the next year or two?
- Where do you want SRE to be in two years, and what's in the way?
- How are reliability investments prioritised against features? Who decides?
- What does a staff SRE's impact look like here? Can you give an example of someone doing it well?
- How do you measure whether the SRE organisation is working?
- What's a technical decision you'd make differently if you could?

For staff-level loops, see also [the staff loop guide](staff-loop.md).

## Reading the answers

Some answers are worth a follow-up. These are signs, not verdicts; every team has rough edges.

| You hear | Worth asking |
|---|---|
| "We don't really track toil or pages." | How do you know when on-call is getting worse? |
| "SRE handles all production issues." | Who fixes the code when the bug is in the app? |
| "We're working on SLOs." | What's stopping you, and would this role own that? |
| A long pause on "what happened after the last bad on-call week?" | Is there a way to hand a noisy service back or pause launches? |
| "Everyone is on call for everything." | How big is the rotation, and how many services? |
| Clear numbers on pages, rotation size and project time | Good sign: the team measures its own load. |

## Things not to ask in an interview round

- Salary and benefits detail with engineers. Ask the recruiter.
- Anything answered on the first page of the company's careers site.
- "What does the company do?"

## At the offer stage

Once you have an offer, you can ask for things you couldn't earlier:

- A call with someone on the team who isn't on the interview panel.
- The on-call schedule and compensation in writing.
- The team's last quarter of page counts or incident stats, if they keep them.
