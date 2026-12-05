# Mock interview scripts

Do these with a friend, a colleague or a study group. The interviewer reads the script; the candidate doesn't see it beforehand. Record it if you can and watch it back.

## 45-minute mixed mock

| Minutes | Section |
|---|---|
| 0-5 | Intro. Candidate gives a 2-minute background. |
| 5-20 | **Practical coding.** "Here's an access log format. Print the top 5 paths by 5xx count per minute." Follow-up: "Now the file is 50 GB." |
| 20-35 | **Troubleshooting.** Pick a scenario from the [bank](troubleshooting-scenarios.md). Interviewer gives output only when asked. |
| 35-43 | **Behavioural.** "Tell me about an incident you handled." Then three follow-ups: "What would you do differently?", "Who disagreed with you?", "What did the postmortem change?" |
| 43-45 | Candidate's questions. |

## 60-minute troubleshooting mock

Interviewer picks a root cause before starting (write it down) and plays the system. Rules: only answer what's asked; give realistic output; don't hint.

Suggested root causes:

- A deleted log file held open by the app fills the disk; the app starts returning 500s when it can't write.
- One of four backends has an expired certificate, so 25% of requests fail TLS.
- A new deploy added a database call without a timeout; the database is slow; threads pile up.
- The Service selector was changed in the last deploy; pods are healthy but get no traffic.
- An NFS mount hangs; processes go into D state; load hits 80 on a 16-core box with idle CPU.

Score on: scoping, mitigation timing, method, narration, verification at the end. Not on speed.

## 60-minute NALSD mock

Pick a prompt from the [walkthroughs](nalsd-walkthroughs.md) that the candidate hasn't read. Interviewer interrupts at minute 35 with a twist: "traffic is now 10×" or "you've lost a region".

Score on: requirements written down, numbers stated as assumptions, arithmetic shown, bottleneck identified, failure story, operations.

## Scoring sheet

| | 1 (weak) | 3 | 5 (strong) |
|---|---|---|---|
| Scoping | dives in | asks some | asks who/when/what changed before acting |
| Method | random commands | mostly ordered | explicit method, one hypothesis at a time |
| Communication | silent | narrates sometimes | narrates throughout, checks in |
| Numbers (design) | none | some | assumptions stated, arithmetic shown |
| Mitigation | never mentioned | late | early and appropriate |
| Close | stops at "found it" | verifies | verifies and proposes prevention |
