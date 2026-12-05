# Mock interview scripts

Do these with a friend, a colleague or a study group. The interviewer reads the script; the candidate doesn't see it beforehand. If you're the candidate, stop reading here. Record the session if you can and watch it back. You'll notice things you'd never believe you do, like going silent for two minutes while you think.

There's one script per round type, then two combined formats, then a scoring sheet for each round. Score straight after the mock, before you talk about how it went, so the conversation doesn't soften the scores.

## Rules for the interviewer

- Read the prompt as written. Don't add hints the script doesn't give you.
- Answer only what you're asked. If the candidate runs `df -h`, give them `df -h` output, not a summary.
- When the candidate goes quiet for more than about 30 seconds, say "What are you thinking?" once. That's what a real interviewer would do.
- Use the follow-ups in order. Skip one if the candidate has already covered it.
- Keep time. Stop at the end even if they're mid-sentence; a real loop won't give extra minutes.

## 1. Coding (practical), 45 minutes

**Prompt (read out):** "Here's a sample of an access log. Each line is: timestamp, client IP, method, path, status, response time in milliseconds. Write a script that prints, for each minute, the five paths with the most 5xx responses. Use any language."

Paste this sample in the shared editor:

```text
2026-03-01T10:00:01Z 10.0.0.1 GET /api/orders 200 41
2026-03-01T10:00:02Z 10.0.0.2 GET /api/orders 503 1002
2026-03-01T10:00:02Z 10.0.0.3 POST /api/pay 500 87
2026-03-01T10:00:59Z 10.0.0.2 GET /api/orders 503 998
2026-03-01T10:01:03Z 10.0.0.4 GET /health 200 2
2026-03-01T10:01:04Z 10.0.0.1 POST /api/pay 502 30
```

**Follow-ups, in order:**

1. "Some lines are malformed. What does your script do with them?" (Looking for: skip and count them, don't crash, report the count at the end.)
2. "The file is 50 GB. What changes?" (Stream line by line, don't load it into memory. The per-minute dictionary is small. Maybe split by minute and parallelise.)
3. "Now also print p99 response time per path per minute." (Keep the values or use a histogram or sketch; explain the memory cost.)
4. "How would you test this?" (Small fixture files, an empty file, a malformed line, a boundary at minute change.)
5. "This runs every minute on 200 hosts. Would you still use a script?" (Probably not: ship logs or emit metrics and let the monitoring system do it.)

**Rubric:**

| | 1 | 3 | 5 |
|---|---|---|---|
| Clarifies | starts typing | asks about the format | asks about format, size, bad lines and output before coding |
| Working code | doesn't run | runs on the sample | runs, handles bad lines, readable names |
| Scale | no idea | "use more memory" | streams, knows what grows with input size |
| Testing | none | "I'd test it" | names specific edge cases |
| Talks while coding | silent | some | explains decisions as they're made |

## 2. Linux and live troubleshooting, 45-60 minutes

**Before starting:** the interviewer picks one root cause and writes it down. Pick from below or from the [scenario bank](troubleshooting-scenarios.md). Have realistic command output ready for that root cause, or better, run the matching [lab](../labs/README.md) and paste real output.

| Root cause | Opening line to read out | Matching lab |
|---|---|---|
| A deleted log file held open fills the disk | "Users report the app returns 500s on writes. Reads look fine." | [02](../labs/02-disk-full-inodes/) |
| One of four backends has an expired certificate | "About a quarter of requests fail. Customers say they see a security warning." | [05](../labs/05-tls-cert-expiry/) |
| A memory leak; the container is OOMKilled every 20 minutes | "Latency spikes every so often, and the on-call says pods are restarting." | [03](../labs/03-memory-leak-oomkill/) |
| The last deploy changed the Service selector | "The new release finished an hour ago. Since then the service returns 503 for everything." | [06](../labs/06-bad-deploy-rollback/) |
| An NFS mount hangs | "The server is very slow. Load average is 80 on a 16-core box." | none |

**Follow-ups, in order:**

1. (After 5 minutes) "What's your current hypothesis?" (They should have one, and it should be testable.)
2. (Once they find the cause) "Customers are still affected. What do you do right now?" (Mitigate before fixing.)
3. "How do you know it's fixed?" (A specific check, not "it looks better".)
4. "How would you stop this happening again?" (Alerting, a guardrail, a test. Not "be more careful".)
5. "Who do you tell, and what do you say?"

**Rubric:**

| | 1 | 3 | 5 |
|---|---|---|---|
| Scoping | runs commands straight away | asks some questions | asks what changed, who's affected and since when before touching anything |
| Method | random commands | mostly ordered | states a hypothesis, tests it, narrows down; USE or a similar method |
| Tool fluency | needs help with basic commands | knows the common tools | reads output accurately and picks the right tool for each question |
| Mitigation | never mentioned | after the full root cause | as soon as there's a safe option |
| Communication | silent | narrates sometimes | narrates throughout and says what each result rules out |
| Close | stops at "found it" | verifies | verifies and proposes prevention and follow-ups |

## 3. Networking, 30 minutes

**Prompt (read out):** "Walk me through what happens when I type `https://shop.example.com` into a browser and press Enter, up to the page appearing. Go as deep as you like; I'll stop you."

Let them go for about 5 minutes. Then go into whichever layer they skimmed.

**Follow-ups (pick 4):**

1. "The browser says the name can't be resolved, but it works from your laptop. What do you check?" (Which resolver each one uses, `/etc/resolv.conf`, `dig @resolver`, search domains, split-horizon DNS.)
2. "TCP connects but the request hangs for 30 seconds, then fails." (MTU and path MTU discovery being blocked, a firewall dropping larger packets, TLS stuck, backend accept queue full.)
3. "What's in a TLS handshake, and what can go wrong?" (SNI, cert chain, expiry, hostname mismatch, missing intermediate, clock skew, protocol or cipher mismatch.)
4. "What's the difference between an L4 and an L7 load balancer? When would you use each?"
5. "Clients get connection resets under load. Where do you look?" (Accept backlog, `somaxconn`, conntrack table full, ephemeral port exhaustion, idle timeouts that don't match between hops.)
6. "Explain what `TIME_WAIT` is and when it becomes a problem."

**Rubric:**

| | 1 | 3 | 5 |
|---|---|---|---|
| Coverage | skips DNS or TLS | all layers, thin | all layers, says where each can fail |
| Depth | definitions only | some failure modes | real failure modes with the command to confirm each |
| Tools | none | `ping`, `curl` | `dig`, `curl -v`, `ss`, `tcpdump`, `openssl s_client` used appropriately |
| Reasoning | guesses | partly systematic | works from the symptom to the layer, and says why |

## 4. Design / NALSD, 60 minutes

**Prompt:** pick one from the [walkthroughs](nalsd-walkthroughs.md) the candidate hasn't read. Read only the prompt line. Give numbers only when asked; if they never ask, say at minute 10: "What scale are we talking about?"

**Follow-ups, at roughly these times:**

1. (Minute 15) "How many machines do you need? Show me the arithmetic."
2. (Minute 25) "What's the bottleneck?"
3. (Minute 35, the twist) "Traffic is now 10x" or "You've lost a region. What happens to requests in flight?"
4. (Minute 45) "How do you know it's healthy? What are your SLIs, and what pages someone?"
5. (Minute 50) "How do you roll out a change to this system safely?"

**Rubric:**

| | 1 | 3 | 5 |
|---|---|---|---|
| Requirements | none | some | writes down requirements and states assumptions out loud |
| Numbers | none | rough figures | arithmetic shown, units correct, sanity-checked |
| Bottleneck | not identified | identified after a prompt | found unprompted and explained |
| Failure domains | ignored | one failure mode | machine, rack, zone and region failures, with what users would see |
| Operations | none | mentions monitoring | SLIs, alerts, rollout and capacity plan |
| Twist | design falls apart | patched | handled with changed numbers and a clear trade-off |

## 5. Behavioural, 30-45 minutes

Use the [STAR bank](star-bank.md) for the candidate's own preparation. The interviewer picks four of these:

1. "Tell me about the worst incident you've been part of."
2. "Tell me about a time you disagreed with a decision about reliability. What happened?"
3. "Tell me about a time you reduced toil or on-call load."
4. "Tell me about a mistake you made in production."
5. "Tell me about a time you had to push back on a product team's deadline."
6. "Tell me about something you automated that went wrong."

**Follow-ups for every story:**

- "What did *you* do, specifically?" (Watch for "we" all the way through.)
- "What was the measurable result?"
- "What would you do differently now?"
- "Who disagreed with you, and how did you handle it?"

**Rubric:**

| | 1 | 3 | 5 |
|---|---|---|---|
| Structure | rambles | mostly STAR | clear situation, their action and a result within 2-3 minutes |
| Ownership | "we" throughout | some "I" | specific about their own decisions |
| Impact | none | vague | numbers (minutes of downtime, pages per week, cost) |
| Reflection | blames others | some learning | names what they'd change and what they changed afterwards |
| Blameless thinking | blames a person | neutral | talks about systems and incentives, not people |

## Combined formats

### 45-minute screen

| Minutes | Section |
|---|---|
| 0-5 | Intro. Candidate gives a 2-minute background. |
| 5-20 | Coding: the prompt from section 1 and follow-ups 1-2. |
| 20-35 | Troubleshooting: one root cause from section 2, follow-ups 1-3. |
| 35-43 | Behavioural: one question from section 5 with all four follow-ups. |
| 43-45 | Candidate's questions. |

### Full mock loop (half a day)

Run sections 1, 2, 4 and 5 back to back with a different interviewer for each if you can, 10-minute breaks between. Section 3 can replace section 1 for tracks with light coding. This is tiring on purpose; real onsite loops are too.

## After the mock

1. Fill in the rubric for the round. Add one sentence of evidence per row ("didn't ask what changed until minute 12").
2. Total the scores. Anything at 1 is the thing to practise first.
3. Pick the matching material: [the tiers](../path/README.md) for knowledge gaps, the [labs](../labs/README.md) for troubleshooting method, the [walkthroughs](nalsd-walkthroughs.md) for design numbers.
4. Track the result in the [progress checklist](../progress-checklist.md).

Do at least four mocks before a real loop, with at least two different interviewers.
