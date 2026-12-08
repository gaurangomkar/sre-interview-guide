# Googleyness and leadership

Google's behavioural round, which candidates usually call "Googleyness and Leadership" or "G&L". It's a full interview, scored like the technical ones, and it goes to the hiring committee with everything else. A weak G&L can sink an otherwise strong loop ([Coditioning](https://www.coditioning.com/blog/17/google-sre-interview-questions)).

This page has what Google says it looks for, a question bank grouped by attribute with what a strong answer shows, a story bank template, one fully worked story, and a rubric. For general STAR technique and an eight-story starter list, see the [STAR story bank](../star-bank.md).

## What Google says it assesses

In its "How we hire" video, Google's recruiters name four attributes it looks for in every role ([Google Careers, YouTube](https://www.youtube.com/watch?v=zhUgaKb0s5A)):

| Attribute | What the video says | Where it's tested in an SRE loop |
|---|---|---|
| General cognitive ability | how you learn and solve hard problems | every technical round |
| Role-related knowledge | the experience and skills for the role | the technical rounds |
| Leadership | "being a team player and navigating challenges to make an impact", not job titles | G&L, and how you drive the technical rounds |
| Googleyness | "comfort with ambiguity, bias to action, and a collaborative nature" | G&L |

Google's [interview tips page](https://www.google.com/about/careers/applications/interview-tips/) adds detail. It asks you to think about how you deal with ambiguous situations "when you have no visibility of the total picture", how you'd "address a conflict with someone you work with", what strategies you'd use "to influence teammates", and how you've used communication and decision-making "to mobilize others", including "helping a team succeed even when you weren't officially the leader". It also says interviewing is meant to be collaborative: ask the interviewer to clarify, question assumptions, and work through ideas with them.

So the round isn't about being likeable. It's evidence of four things, each backed by a specific story: you handle ambiguity, you act, you work well with people who disagree with you, and you lead without needing the title.

## How the round runs

Candidate reports differ in the details, so treat this as typical rather than fixed:

- About 45 minutes with one interviewer, the same length as the technical rounds.
- A mix of "tell me about a time" questions and hypotheticals ("what would you do if...").
- Several follow-ups per story. Expect "what did *you* do", "what would you do differently" and "what happened afterwards".
- A few minutes for your questions at the end.

## Question bank

Answer each out loud in two to three minutes, then open the notes.

### Ambiguity

<details>
<summary>"Tell me about a time you had to make a decision without all the information you wanted."</summary>

**Strong answers show:** what was unknown and why waiting wasn't an option; how you reduced the risk (a reversible step, a time-box, a canary); what you decided, and what you'd have changed if it went the other way; what you learned when the facts came in.

**Red flags:** waiting for certainty; a decision nobody could undo; no mention of what you did to limit the downside.

</details>

<details>
<summary>"You join a new team and the service you now own has no documentation, no SLOs and pages twice a night. What do you do in your first month?"</summary>

**Strong answers show:** listening before changing things (talk to the previous owners, read the last pages and postmortems); quick, safe wins (silence alerts that never need action, after checking); then measurement (an SLI that reflects users, a first SLO with the product owner); a plan you'd agree with your manager. Bonus: you'd write down what you learned so the next person doesn't start from zero.

**Red flags:** rewriting the service in week one; turning off alerts without understanding them.

</details>

<details>
<summary>"Tell me about a project where the goal changed halfway through."</summary>

**Strong answers show:** you noticed early, said so, and re-planned with the people affected rather than carrying on with the old plan; what you dropped and why.

</details>

### Bias to action

<details>
<summary>"Tell me about a time you saw a problem nobody owned and fixed it."</summary>

**Strong answers show:** why it mattered (numbers); that you checked whether someone did own it; what you did, including the boring parts; how you made sure it stayed fixed (handed it to an owner, wrote the runbook, added the alert).

**Red flags:** fixing it in production without telling anyone; "I just did it" with no thought for risk.

</details>

<details>
<summary>"Tell me about an incident where you mitigated before you knew the root cause."</summary>

**Strong answers show:** the user impact and how fast it was growing; the mitigation you chose and why it was safe (rollback, drain, feature flag); how you communicated; and that you then did find the root cause and fixed it properly. This is the SRE version of bias to action, and Google's own incident guidance puts mitigation first ([SRE book, Emergency Response](https://sre.google/sre-book/emergency-response/)).

</details>

### Collaboration and conflict

<details>
<summary>"Tell me about a time you disagreed with a teammate or another team. How was it resolved?"</summary>

**Strong answers show:** the disagreement was about something real; you understood their reasons (say what they were); you used data or a test rather than rank or volume; the outcome, even if you didn't get your way; and the working relationship afterwards.

**Red flags:** the other person is a villain; you "won"; nothing changed in how you work together.

</details>

<details>
<summary>"A product team wants to launch, and their service has used all of this quarter's error budget. They're senior to you and frustrated. What do you do?"</summary>

**Strong answers show:** the error budget policy is something both teams agreed in advance, so it's not your personal veto ([SRE Workbook, error budget policy](https://sre.google/workbook/error-budget-policy/)); you'd look for options (a smaller launch, a feature flag, a staged rollout with tight rollback triggers, fixing the top reliability issue first); you escalate together, with data, if you can't agree, rather than going around them. Tone: you want them to launch; you're helping them do it without hurting users.

**Red flags:** "rules are rules" with no options; giving in because they're senior.

</details>

<details>
<summary>"Tell me about a time you got feedback that was hard to hear."</summary>

**Strong answers show:** the actual feedback (not a humblebrag); your first reaction, honestly; what you changed; evidence it worked.

</details>

<details>
<summary>"Tell me about working with someone whose style was very different from yours."</summary>

**Strong answers show:** you adapted (how, specifically); you found what they were good at; the result for the work.

</details>

### Leadership without the title

<details>
<summary>"Tell me about a time you got another team to do something they weren't planning to do."</summary>

**Strong answers show:** why it mattered to *them*, not just to you; how you made it easy (you wrote the design doc, did the first change, offered to pair); how you got agreement (data, a pilot, their lead's support); what happened. This is the most common staff-level question, and it's asked at L4-L5 too.

</details>

<details>
<summary>"Tell me about a time you helped someone else grow."</summary>

**Strong answers show:** a specific person and skill; what you did (pairing, reviewing, giving them the hard part with support); what they can do now that they couldn't.

</details>

<details>
<summary>"Tell me about a time you led an incident or a project. What would you do differently?"</summary>

**Strong answers show:** the roles you set up (incident commander, communications, operations), how you kept people informed, how you handed over if it ran long, and an honest "differently". Google's incident management model is described in the [SRE book](https://sre.google/sre-book/managing-incidents/).

</details>

### Doing the right thing

<details>
<summary>"Tell me about a mistake you made in production."</summary>

**Strong answers show:** a real mistake with real impact; that you told people quickly; what you did to fix it; the change to the system (not "I'll be more careful") so it can't happen the same way again. Blameless doesn't mean nobody did anything; it means the fix is in the system.

**Red flags:** a mistake that was someone else's; no impact; "human error" as the root cause.

</details>

<details>
<summary>"You notice a colleague's change is about to go out with a risk they haven't seen. They're about to go on holiday. What do you do?"</summary>

**Strong answers show:** you tell them directly and quickly, with the evidence; you offer to help or hold the change; if you can't reach them, you use the normal path (their lead, the change process), not a silent revert.

</details>

<details>
<summary>"Tell me about a time you pushed back on your manager."</summary>

**Strong answers show:** respectful disagreement with reasons and data, a willingness to commit once it was decided, and what happened.

</details>

### Hypotheticals about users and inclusion

<details>
<summary>"How would you make sure a service you run works well for users in countries with slow networks?"</summary>

**Strong answers show:** you'd measure it (SLIs broken down by region and connection type, not only the global average); you'd test it (throttled network profiles); you'd look at the payload and round trips; and you'd care because averages hide the users who have it worst.

</details>

<details>
<summary>"A teammate rarely speaks in design reviews. What would you do?"</summary>

**Strong answers show:** you'd ask them privately what they think and make room for it (send the doc earlier, ask for written comments, invite them to present a part); you don't assume they've got nothing to say.

</details>

## Story bank template

Write 8-10 stories before the interview. Most questions above can be answered with one of them if you've written it well. Copy this table and fill it in.

| # | Story (one line) | Numbers | My actions (3-5 verbs) | Result | Ambiguity | Action | Collaboration | Leadership | Mistake | Follow-up I'm dreading |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | | | |
| 2 | | | | | | | | | | |

Tick each attribute column a story shows. You want every column ticked at least twice across the bank, so you never have to reuse the same story for two questions.

Good SRE stories to have:

1. An incident you led or mitigated.
2. Reducing toil or pages, with before and after numbers.
3. Persuading another team to change something.
4. A disagreement about reliability versus shipping.
5. Your own production mistake.
6. A decision you made without enough information.
7. Mentoring someone.
8. A project that went wrong, or changed goal.
9. Something you owned that wasn't your job.
10. Feedback you took on board.

## A worked story

This one is invented for the guide, to show the shape. Don't use it; write yours.

**Question:** "Tell me about a time you got another team to do something they weren't planning to do."

**Answer (about two and a half minutes spoken):**

> **Situation.** I was on the SRE team for a payments API, about 3,000 requests a second with a 99.95% availability SLO. Over one quarter, 60% of our error budget went on incidents caused by a single downstream dependency: the fraud-scoring service, owned by another team. Their timeouts were 30 seconds, ours were 2, so when they slowed down, our threads piled up.
>
> **Task.** Nobody asked me to fix it. My task was our SLO, and I couldn't meet it without them changing something.
>
> **Action.** First I made sure I understood their side. I read their last three postmortems and talked to their on-call. Their 30-second timeout was there because a few large merchants had slow scoring requests, and they'd been burned by timeouts before. So "just lower it" wasn't going to work. I wrote a two-page doc with our incident data: five incidents, 140 minutes of our budget, all with the same pattern. I proposed a small change: a 1.5-second deadline from us, a cached fallback score for low-value transactions when they're slow, and the long timeout kept only for their large-merchant path. I did the client-side change myself so their cost was close to zero, and I offered to run the rollout with their on-call. Their tech lead was sceptical about the fallback score, so we agreed a two-week shadow test: compute the fallback, don't use it, and compare.
>
> **Result.** The shadow test showed the fallback agreed with the real score 99.2% of the time for transactions under 50 euro. We shipped it. The next quarter, incidents from that dependency went from five to zero, and our budget use dropped to 20%. Their team later used the same pattern for two other callers.
>
> **Reflection.** I'd involve their tech lead before writing the doc, not after. The first meeting was spent on her objections to a plan she hadn't been part of.

**Follow-ups to expect, and short answers:**

- "What if they'd said no?" I'd have taken the data to both managers together and asked for a decision, and in the meantime added a circuit breaker on our side, which protects us but not them.
- "What was the hardest part?" Their sceptical tech lead, and she was right to be: the fallback could mis-score fraud. The shadow test answered her question with data rather than argument.
- "Why you and not your manager?" I had the incident data and the context. I kept my manager informed and asked her to back the proposal in their planning meeting.

What makes it work: numbers, the other team's reasons stated fairly, "I" for my actions, a test instead of an argument, a measured result, and a real reflection.

## Rubric

Score each story you practise. This rubric is mine, built from the attributes above; Google's own isn't public. As a rough guide, aim for mostly 4s and nothing below 3.

| | 1 | 3 | 5 |
|---|---|---|---|
| Ambiguity | needed full information, or didn't notice the uncertainty | made a call | made a call, limited the downside, and adjusted when facts arrived |
| Action | waited for permission or for someone else | acted when asked | acted on their own initiative, safely, and made it stick |
| Collaboration | conflict told as a fight to win | worked it out | understood the other side's reasons and used data; relationship better afterwards |
| Leadership | "we" throughout, no own decisions | led their own part | influenced people they didn't manage, and helped others grow |
| Ownership of mistakes | blamed others or "human error" | admitted it | owned it, fixed it, and changed the system |
| Structure | rambling | mostly clear | situation, actions and result in under three minutes, with numbers |

## What tends to go wrong

- One story used for three questions. Have enough stories.
- No numbers. "It improved a lot" isn't a result.
- Stories where you're the hero and everyone else is wrong.
- "We" all the way through. The interviewer can't score what you did.
- Hypotheticals answered with a rule ("I'd follow the policy") and no judgement.
- No questions at the end. Have two ready ([questions to ask](../questions-to-ask.md)).

## Self-check

<details>
<summary>1. Which four attributes does Google say it looks for in every candidate?</summary>

General cognitive ability, role-related knowledge, leadership and Googleyness.

</details>

<details>
<summary>2. What three traits does Google's hiring video list under Googleyness?</summary>

Comfort with ambiguity, bias to action, and a collaborative nature.

</details>

<details>
<summary>3. A story ends "and the root cause was human error". What's missing?</summary>

The system change. Why did the system let a person make that mistake, and what was changed so it can't happen the same way again?

</details>

<details>
<summary>4. How do you answer a hypothetical about pushing back on a senior person's launch?</summary>

Start from the agreed policy or data, not your opinion; offer options that let them ship safely; escalate together if you can't agree. Show you want them to succeed.

</details>

<details>
<summary>5. How many stories should you have, and how do you check they're enough?</summary>

Eight to ten, mapped in a table to the attributes, with each attribute covered by at least two different stories.

</details>

## Sources

- [How We Hire at Google](https://www.youtube.com/watch?v=zhUgaKb0s5A) (Google Careers, YouTube)
- [Google Careers: interview tips](https://www.google.com/about/careers/applications/interview-tips/) and [how we hire](https://www.google.com/about/careers/applications/how-we-hire/)
- [Coditioning: Google SRE interview questions](https://www.coditioning.com/blog/17/google-sre-interview-questions)
- SRE book: [Emergency Response](https://sre.google/sre-book/emergency-response/), [Managing Incidents](https://sre.google/sre-book/managing-incidents/); SRE Workbook: [error budget policy](https://sre.google/workbook/error-budget-policy/)
