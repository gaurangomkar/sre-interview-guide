# sre-interview-guide

A study path for site reliability engineering, from "I've never used Linux properly" to staff-level depth, with an interview track at the end and round-by-round notes on how 36 companies run their SRE loops.

I'm a Lead SRE. I put this together because the existing material splits into two piles: link lists and question banks for people who already know the job, and tool roadmaps that skip the parts interviews actually test (troubleshooting method, networking, SLO math, numbered design). This repo tries to be one ordered path with labs you run and break yourself.

## Who it's for

- **Career changers and early-career engineers** coming from support, sysadmin, QA or backend work. Start at the [beginner tier](path/1-beginner/README.md).
- **DevOps/platform engineers** who know the tools but keep failing the Linux or troubleshooting round. Take the beginner and intermediate self-checks, then go to the interview track.
- **Working SREs preparing for a move.** Use the [8-12 week intensive](plans/8-12-week-interview-intensive.md) and the [company pages](companies/README.md).

## How to use it

1. Pick a plan: the [12-month zero-to-hero plan](plans/12-month-zero-to-hero.md) (part-time, about 8-12 hours a week) or the [8-12 week interview intensive](plans/8-12-week-interview-intensive.md).
2. Work through the tiers in order, or follow a [learning track](tracks/README.md) to learn one subject (Linux, say) from zero to staff depth in a single ordered path. The fourth, staff depth, is optional unless you're aiming for staff roles. Each tier README lists learning goals, a reading list, labs, self-checks and a "you're ready when" bar. Don't move on until you can pass the self-checks out loud, without notes.
3. Do the [labs](labs/README.md). Break-and-fix labs run on Docker and kind on your own machine. Reading about a full disk is not the same as filling one and finding out why `du` and `df` disagree.
4. Tick things off in the [progress checklist](progress-checklist.md). Every self-check question has a folded answer under it; try it out loud first.
5. When you have a target company, read its page in [companies/](companies/README.md), then confirm the actual loop with your recruiter. Loops change by team, level and location.

## Roadmap

```mermaid
flowchart TD
    B["<b>Beginner</b><br>Linux, networking, scripting,<br>Git, cloud basics, monitoring basics"]
    I["<b>Intermediate</b><br>containers, Kubernetes, IaC, CI/CD,<br>observability, SLOs, incident response"]
    A["<b>Advanced / staff</b><br>distributed systems, NALSD, reliability strategy,<br>capacity, chaos, toil, leadership"]
    S["<b>Staff depth</b><br>Linux, networking and Kubernetes internals,<br>distributed systems, observability, capacity math,<br>databases, security, multi-region, incident leadership"]
    IT["<b>Interview track</b><br>rounds, question banks, mocks,<br>company pages, staff loop"]
    B -->|ready bar| I
    I -->|ready bar| A
    A -->|ready bar| S
    I --> IT
    A --> IT
    S --> IT
    L1["Labs 02, 05"] -.-> B
    L2["Labs 01, 03, 04, 06, 07"] -.-> I
```

| Tier | Focus | You can... |
|---|---|---|
| [1. Beginner](path/1-beginner/README.md) | Linux, networking, shell, Git, Python, one cloud, monitoring basics | diagnose a slow or unreachable host with a method, not guesses |
| [2. Intermediate](path/2-intermediate/README.md) | containers, Kubernetes, Terraform, CI/CD, observability, SLOs, incidents | deploy, break and fix an app in a cluster, page on burn rate, run an incident and write the postmortem |
| [3. Advanced / staff](path/3-advanced/README.md) | distributed systems, NALSD, strategy, capacity, chaos, toil, leadership, AI in ops | size a system with real numbers, review it the way a staff SRE would, and lead other teams on reliability |
| [4. Staff depth](path/4-staff/README.md) | Linux, networking and Kubernetes internals, distributed systems at scale, observability, capacity math, runtimes, delivery, IaC, chaos, databases, security and supply chain, cloud multi-region, incident leadership | answer "how does that work underneath?" until the interviewer runs out of follow-ups |
| [Interview track](interview/README.md) | the five round types, banks, mocks, [commonly reported questions](interview/common-questions.md) | walk into a named company's loop knowing what it weights |

The order matters. The most common advice I found from people on Reddit, X and LinkedIn was the same: don't start with Kubernetes. Linux and networking first. The beginner tier is there for that reason. See [path/README.md](path/README.md) for every page in each tier.

## Interview track

- [Round types](interview/README.md): coding, Linux and live troubleshooting, networking, design/NALSD, behavioural
- [Google SRE track](interview/google/README.md): how Google's loop and hiring committee work, a 42-day plan, NALSD worked stage by stage, branching troubleshooting, Linux deep dives, SE-style coding with tests, Googleyness, and a timed mock loop
- [Troubleshooting scenario bank](interview/troubleshooting-scenarios.md)
- [Kubernetes scenario bank](interview/kubernetes-scenarios.md): 20 problems from Pending pods to broken webhooks, tagged by difficulty
- [Rapid-fire Linux questions](interview/rapid-fire-linux.md): about 100 short Q&As tagged by difficulty
- [Flashcards](interview/flashcards/README.md): every tagged question as an Anki-importable CSV
- [Outage index](interview/outage-index.md): public outages grouped by what went wrong
- [Coding solutions](interview/coding-solutions.md): nine practical problems solved in Python, with [tests](coding/README.md) that run in CI
- [Questions to ask your interviewers](interview/questions-to-ask.md)
- [NALSD walkthroughs with numbers](interview/nalsd-walkthroughs.md)
- [STAR story bank](interview/star-bank.md)
- [Cheat sheets](interview/cheatsheets/)
- [Mock interview scripts](interview/mocks.md) with an interviewer script and scoring rubric for each round
- [The staff SRE loop](interview/staff-loop.md): what staff loops have been reported to test, with worked example answers

## Labs

| Lab | What breaks |
|---|---|
| [01 DNS failure](labs/01-dns-failure/) | cluster DNS can't resolve external names |
| [02 Disk full and inodes](labs/02-disk-full-inodes/) | a deleted file still held open, then thousands of tiny files |
| [03 Memory leak and OOMKill](labs/03-memory-leak-oomkill/) | a cache that never evicts |
| [04 CrashLoopBackOff](labs/04-crashloopbackoff/) | two bugs, one hiding the other |
| [05 TLS certificate expiry](labs/05-tls-cert-expiry/) | an expired cert, then a reload nobody did |
| [06 Bad deploy and rollback](labs/06-bad-deploy-rollback/) | a release that passes its probe and fails every request |
| [07 Noisy alert and SLO burn](labs/07-slo-burn-alerting/) | an alert that pages on every single 500 |
| [15 File descriptor exhaustion](labs/15-fd-exhaustion/) | a socket leaked on an error path, until `connect()` fails with EMFILE |
| [16 PID exhaustion](labs/16-pid-exhaustion/) | a thread per request stuck on a dependency, until nothing can fork |
| [17 Dead DNS server](labs/17-resolver-failure/) | the first nameserver never answers, so every lookup takes 5 seconds |

Labs 08-14 (staff and Ansible) are listed in [labs/README.md](labs/README.md).

## Companies

[companies/README.md](companies/README.md) has the comparison table for all 36 companies: coding style, how much Linux, design style, how often Kubernetes comes up, the round that stands out, and how good the evidence is. Each company page is graded **strong**, **moderate** or **thin**. Thin pages say what isn't known instead of guessing.

## Also in here

- [Glossary](glossary.md) of the terms used across the guide
- [FAQ](faq.md): switching careers into SRE, Google's SE vs SWE tracks, where to find level and salary data
- [SOURCES.md](SOURCES.md): every Reddit, X, GitHub and official source checked for this guide, with what was and wasn't verified, and the primary sources behind the staff tier

## What this is not

- Not a copy of other repos. Where someone has already done a good job, I link to it. See [resources.md](resources.md).
- Not a certification guide. Certs can help you get past a CV filter. They don't get you through a troubleshooting round.
- Not a transcript of real interview questions. Company pages summarise public candidate reports and say where each claim comes from.

## Contributing

Interview reports, corrections and dead links are all welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first, especially the part about sources.

## License

[MIT](LICENSE).
