# Linux and live troubleshooting round

This is the distinctive SRE round and often the one that decides the loop.

## What it looks like

- **Conversation, not a terminal.** You name a command; the interviewer tells you the output; you form a hypothesis and pick the next step. You won't be handed a dashboard ([Prepfully](https://prepfully.com/interview-guides/google-site-reliability-engineer) describes Google's version this way).
- **Rapid-fire internals.** Meta PE has opened with "how to debug a Linux process" and then asked about 30 questions on commands, signals, memory and processes in 45 minutes ([r/leetcode](https://www.reddit.com/r/leetcode/comments/1nj3fvg/meta_production_engineer_e4_interview_experience/)).
- **Real broken box.** LinkedIn has run live debugging of an Apache server returning both 400s and 500s ([Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm)); Cloudflare has used a timed set of SSH challenges ([Jointaro](https://www.jointaro.com/interviews/companies/cloudflare/experiences/sre-engineer-san-francisco-california-december-10-2025-accepted-offer-positive-9bc458d3/)).
- **Incident case study.** Spotify and Bloomberg have used "service is down after a deploy" scenarios with information revealed as you ask for it ([Blind](https://www.teamblind.com/post/Spotify-case-study-round-for-onsite-interview-8Pacsain), [Reliability Whisperer](https://reliabilitywhisperer.substack.com/p/2025-bloomberg-senior-swesre-interview)). Atlassian's SRE Craft round starts with assessing the health of a system diagram before troubleshooting ([guide](https://www.atlassian.com/dam/jcr%3A101aa8a4-c417-4388-b843-73747629191c/SRE_Craft_Guide.pdf)).

## What's graded

Method, narration and not jumping to conclusions. Getting the "answer" matters less than showing you'd find it reliably.

## A method that works

1. **Scope.** Who's affected: everyone or some users? One region, one host, one endpoint? When did it start? What changed (deploy, config, traffic, dependency)?
2. **Mitigate if users are hurting.** Say it out loud: "if this lines up with a deploy I'd roll back first, then keep investigating".
3. **Check the host quickly** with the [60-second checklist](../cheatsheets/linux-60-seconds.md), using USE (utilisation, saturation, errors) per resource.
4. **If the host looks healthy, move outward:** dependencies, network, DNS, the load balancer, the database.
5. **Form one hypothesis at a time,** say what result would confirm or kill it, then test it.
6. **Close:** fix, verify with the user-facing signal, and say what you'd add (alert, test, runbook) so it doesn't recur.

## Topics they probe

From Prepfully's list and candidate reports: interrupts, signal masks, process states, hard vs soft links, inodes, load average, zombies, traceroute, what happens to tmux when SSH drops, fork/exec, file descriptors, virtual memory, page cache, OOM killer, `/proc`, how the shell runs a command, systemd. All covered in [Stage 0 Linux](../../stages/stage-0-foundations/linux.md).

## Practice

Work through the [scenario bank](../troubleshooting-scenarios.md) with a partner playing the system. Swap roles. The person playing the system learns as much as the candidate.
