# Google SRE: 42-day study plan

Six weeks, about two hours a day, five or six days a week. It assumes you already work with Linux and production systems and have done the [intermediate tier](../../path/2-intermediate/) or the equivalent. If you're further back, start with the [12-month plan](../../plans/12-month-zero-to-hero.md) and come back here.

Before day 1, ask your recruiter which track you're on (see [the two tracks](README.md#the-two-tracks)). Days marked **SE** or **SWE** are for that track only; on the other track, do the alternative given.

## How to use it

- Do the day's work with the page closed where it says "from memory". Open the page afterwards and mark what you missed.
- Say everything out loud. The interview is spoken; reading silently doesn't train it.
- Keep one file of mistakes. Every gate starts by redoing the worst three.
- Each week ends with a **gate**. If you don't pass it, spend the spare day on the weak spot, and move on anyway after one extra day. Coming back to a topic a week later works better than grinding it.
- Time yourself. Interview rounds are 45 minutes, with about 35-40 minutes of real work.

```mermaid
flowchart LR
    W1[Week 1<br/>Linux and coding base] --> W2[Week 2<br/>Troubleshooting]
    W2 --> W3[Week 3<br/>NALSD]
    W3 --> W4[Week 4<br/>Coding depth]
    W4 --> W5[Week 5<br/>Googleyness and mixed]
    W5 --> W6[Week 6<br/>Mock loops]
```

## Week 1: baseline, Linux and coding

| Day | Do |
|---|---|
| 1 | Baseline. Record yourself doing the [Linux and live troubleshooting mock](../mocks.md#2-linux-and-live-troubleshooting-45-60-minutes) from the general scripts, with a friend reading it to you if you can. Don't open the Google [mock loop](mock-loop.md); save it for the gates. Then read [README.md](README.md) end to end. Write down the three things that scared you most. |
| 2 | [Deep dives](linux-deep-dives.md) 1 and 2 (boot, `ls -l`). Read, close the page, give the two-minute answers from memory. Run the "Prove it" commands on a Linux box. |
| 3 | Deep dives 3 and 4 (system calls, `malloc`). Same routine. Coding: [human-readable sizes](coding.md#1-human-readable-sizes) in 35 minutes in a plain editor, then compare with [the solution](../../coding/solutions/human_size.py). |
| 4 | Deep dive 5 (`read()` and `write()`). [Rapid-fire Linux](../rapid-fire-linux.md): 30 questions, answer before opening. Coding: [sessions per user](coding.md#2-sessions-per-user). |
| 5 | Deep dives 6 and 7 (NIC to socket, TCP edge cases). Run `ss -tin` and `nstat -az` and explain five fields from each. |
| 6 | Deep dives 8 and 9 (DNS, signals and tmux). Do [lab 17](../../labs/17-resolver-failure/). |
| 7 | **Gate 1.** Do the [deep-dive quiz](linux-deep-dives.md#quiz) without opening anything. Then pick two deep dives at random and give the two-minute answer, plus two "and then?" layers each. Pass: 8 of 10 on the quiz, and both answers without long pauses. |

## Week 2: troubleshooting

| Day | Do |
|---|---|
| 8 | Read [the loop](troubleshooting.md#the-loop-to-follow) and the [60-second checklist](../cheatsheets/linux-60-seconds.md). Work [scenario 1](troubleshooting.md#scenario-1-errors-and-timeouts-after-a-deploy), choosing each step before you open it. Score it with the [rubric](troubleshooting.md#score-yourself). |
| 9 | [Scenario 2](troubleshooting.md#scenario-2-you-cant-ssh-to-a-machine). Then [lab 16](../../labs/16-pid-exhaustion/). |
| 10 | [Scenario 3](troubleshooting.md#scenario-3-latency-is-high-but-cpu-and-memory-look-fine). Then [lab 15](../../labs/15-fd-exhaustion/). |
| 11 | [Scenario 4](troubleshooting.md#scenario-4-users-see-stale-data) and [scenario 5](troubleshooting.md#scenario-5-intermittent-502s-from-the-load-balancer). |
| 12 | Two scenarios from the [general bank](../troubleshooting-scenarios.md) with a friend reading the outputs to you. Hand them the scenario and ask them to answer only what you ask for. |
| 13 | One of [lab 08](../../labs/08-cpu-throttling/), [lab 09](../../labs/09-memory-pressure/) or [lab 11](../../labs/11-retry-storm/), worked like an incident: write down each check and what it told you. |
| 14 | **Gate 2.** The [mock loop](mock-loop.md#round-3-troubleshooting) troubleshooting round, with someone else as the interviewer if you can. Pass: mitigation within 20 minutes, and 3 or more on every row of the troubleshooting rubric. |

## Week 3: NALSD

| Day | Do |
|---|---|
| 15 | Read [the method](nalsd.md#the-method-as-the-sre-workbook-gives-it), [the rubric](nalsd.md#how-youre-graded) and [the reference numbers](nalsd.md#reference-numbers). Learn the reference numbers until you can write them from memory. |
| 16 | [Problem 1, image server](nalsd.md#1-image-server-sre-classroom). Do each stage on paper before opening it. |
| 17 | [Problem 2, pub-sub](nalsd.md#2-publish-subscribe-across-three-datacenters-sre-classroom). Same routine. |
| 18 | [Problem 3, config push](nalsd.md#3-push-a-config-change-to-200000-machines). Time yourself: 45 minutes, then open the answers. |
| 19 | [Problem 4, log search](nalsd.md#4-log-storage-and-search-5-tb-a-day), timed. |
| 20 | [Problem 5](nalsd.md#5-move-a-live-service-from-a-nosql-store-to-sql) or [problem 6](nalsd.md#6-a-unique-id-and-lock-service-across-three-regions), timed. Then one of the [general walkthroughs](../nalsd-walkthroughs.md) you haven't seen. |
| 21 | **Gate 3.** The [mock loop](mock-loop.md#round-4-nalsd) NALSD round on a problem you haven't worked. Pass: a costed design that survives losing a datacenter, arithmetic you can defend, and 3 or more on every rubric row. |

## Week 4: coding depth

| Day | Do |
|---|---|
| 22 | **SE:** [build a small ps](coding.md#3-build-a-small-ps) in 35 minutes. **SWE:** two mediums from [algorithms](../../path/2-intermediate/algorithms.md) in a plain editor, 20 minutes each. |
| 23 | **SE:** [du and find](coding.md#4-du-and-find). **SWE:** one medium, one hard. |
| 24 | **SE:** [tail -F](coding.md#5-tail--f). **SWE:** one medium, then the human-sizes problem as a warm-up for practical questions. |
| 25 | Both: [concurrency](coding.md#6-concurrency-health-check-500-endpoints). Explain the bound on in-flight work and what happens on a timeout. |
| 26 | Both: [run a command with a timeout](coding.md#7-bonus-run-a-command-with-a-timeout). Then redo the problem from this week you scored worst on. |
| 27 | Both: two problems from the [general coding solutions](../coding-solutions.md) you haven't done. Write the tests first. |
| 28 | **Gate 4.** The [mock loop](mock-loop.md#round-2-coding) coding round on a problem you haven't seen. Pass: working code in 35 minutes, one follow-up done, and 3 or more on every row of the coding rubric. |

## Week 5: Googleyness and mixed practice

| Day | Do |
|---|---|
| 29 | Read [Googleyness](googleyness.md). Fill in the [story bank template](googleyness.md#story-bank-template) for eight stories from your own work. Don't polish them yet. |
| 30 | Map the stories to the [question bank](googleyness.md#question-bank). Every attribute needs two stories. Find the gaps and dig for stories to fill them. |
| 31 | Tell four stories out loud, recorded, under three minutes each. Score each with the [rubric](googleyness.md#rubric). Rewrite the weakest. |
| 32 | Tell the other four. Practise three hypotheticals ("you disagree with a launch", "your on-call is drowning"). |
| 33 | Mixed: one troubleshooting scenario, one deep dive, one coding problem, 45 minutes each, back to back. This is what a loop day feels like. |
| 34 | Redo the three worst items in your mistakes file. |
| 35 | **Gate 5.** The [mock loop](mock-loop.md#round-5-googleyness-and-leadership) Googleyness round. Pass: every story at 3 or more on every row, and you used six different stories without repeating one. |

## Week 6: mock loops

| Day | Do |
|---|---|
| 36 | Full [mock loop](mock-loop.md), all rounds on one day, with breaks. Write the committee packet for yourself afterwards. |
| 37 | Fix the weakest round: redo its week's gate material. |
| 38 | Second full mock loop with a different interviewer and different problems. |
| 39 | Fix the weakest round again. Run any lab you haven't done. |
| 40 | Light day. Reference numbers, the 60-second checklist, your eight stories, each once. |
| 41 | One round of your choice, timed, then stop. |
| 42 | Rest. Check the interview logistics: time zone, link or address, ID, a pen and paper, water. |

If you have only three weeks, do days 2-6 and 8-11 in week 1, days 15-19 and 22-25 in week 2, and days 29-31 and 36-38 in week 3.

## Self-assessment by round

Score yourself after every gate and mock. Use the full rubric on each round's page; this table is the pass mark for each.

| Round | Rubric | Pass mark | If you're below it |
|---|---|---|---|
| Coding | [coding rubric](coding.md#rubric) | 3 or more on every row; working code inside 35 minutes | one problem a day for a week; always write the tests and the "make it production-ready" step |
| Troubleshooting | [troubleshooting rubric](troubleshooting.md#score-yourself) | 3 or more on every row; mitigation inside 20 minutes | the labs matching your wrong turns; a friend running scenarios from the [bank](../troubleshooting-scenarios.md) |
| Linux internals | [deep-dive quiz](linux-deep-dives.md#quiz), plus two random deep dives | 8 of 10; two layers deeper on request | rerun the "Prove it" commands for each weak dive; [rapid-fire](../rapid-fire-linux.md) every day |
| NALSD | [NALSD rubric](nalsd.md#how-youre-graded) | 3 or more on every row; numbers on every component | redo a worked problem with a twist (10 times the load, one fewer datacenter) |
| Googleyness | [Googleyness rubric](googleyness.md#rubric) | 3 or more on every row; mostly 4s | rewrite the weakest story; ask someone outside tech whether they followed it |

The [progress checklist](../../progress-checklist.md#google-sre-track) has the same gates as tick boxes.
