# Coding round

## Two different bars

**Practical / operational coding** is the default for many SRE roles: log parsing, file operations, merging data, rate limiters, retry wrappers, aggregations. A Google Staff SRE-SE interviewer wrote on Reddit that SRE-SE coding is usually "real world" scripting (parse a log over the network, then add difficulty), with DSA used only when the candidate is between SE and SWE ([r/sre](https://www.reddit.com/r/sre/comments/1hzm5s3/sre_se_google/); the post has since been removed by moderators). The interviewer's wording can't be checked any more, so treat it as unverified. A Dec 2025 Google SRE candidate described a 45-minute screen that was exactly this kind of task: parse a file, then make the script production-ready ([toptechtransition](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4)). Practical scripting rounds outside Google look similar: two Python scripts, one flagging disk use over 80% and one health-checking HTTP endpoints, both exiting non-zero on failure (self-reported on X, [Mar 2026](https://x.com/fromcodetocloud/status/2037513336179556523)); and a script to archive files older than ten days to S3 (Zeta SRE 2, [r/devops, Sep 2025](https://www.reddit.com/r/devops/comments/1nhlgn0/)).

**LeetCode-style DSA** still appears, especially on software-leaning tracks. Google L3 SRE-SWE was reported as three coding rounds plus behavioural ([r/leetcode, Aug 2026](https://www.reddit.com/r/leetcode/comments/1w0czfm/l3_sre_at_google/)). One candidate interviewing after a layoff said "90% of the time" it was LeetCode, with only three companies doing system design ([r/sre](https://www.reddit.com/r/sre/comments/1shvm3a/lc_grind_or_advanced_k8s_to_cry_alone/)).

Find out which one you're getting (see [interview/README.md](../README.md)).

## Language

Python or Go. Bash is fine for one-liners, poor for a full problem. Practise in the environment you'll get: some Google rounds are in a shared doc with no IDE; Atlassian expects your own IDE and values tests ([SRE Craft guide](https://www.atlassian.com/dam/jcr%3A101aa8a4-c417-4388-b843-73747629191c/SRE_Craft_Guide.pdf)).

## Practical problem set

Do one a day. Write tests. Then add the follow-up. Worked solutions in Python with tests for the first nine are in [coding solutions](../coding-solutions.md); try each one yourself first.

| Problem | Follow-ups interviewers add |
|---|---|
| Count HTTP status codes in an access log | stream a file bigger than RAM; fetch it over HTTP; handle malformed lines; top-N per minute |
| Merge two CSVs on a key with rules | conflicting values; missing keys; sort by a computed field (Confluent and Meta PE reports have versions of this) |
| Rate limiter (token bucket) | per-user limits; sliding window; make it work across several hosts (Stripe, Uber, Atlassian, Booking.com reports) |
| Retry wrapper | exponential backoff with jitter; only retry idempotent calls; overall deadline |
| Idempotent payment handler | idempotency key; concurrent duplicate requests; what's stored and for how long |
| Buffered file writer | flush on size and on demand; circular buffer (a Datadog loop asked this, [LeetCode discuss](https://leetcode.com/discuss/post/6376092/datadog-interview-full-loop-seniormid-le-x8uq/)) |
| Log-query matcher | stream of queries and log lines, print which queries match each line (same Datadog report) |
| URL router / middleware | wildcard paths; precedence rules (Atlassian SRE report, [Jointaro](https://www.jointaro.com/interviews/companies/atlassian/experiences/site-reliability-engineer-united-states-april-18-2024-no-offer-negative-34e49f72/)) |
| Find bugs in a script | backup script, log parser (LinkedIn's code-review round, [Glassdoor](https://www.glassdoor.ca/Interview/LinkedIn-Site-Reliability-Engineer-Interview-Questions-EI_IE34865.0,8_KO9,34.htm)) |
| Fix failing tests in an unfamiliar repo | run the suite, reproduce, minimal fix (Stripe-style bug squash, [guide](https://aicodinground.com/guides/stripe-bug-bash-interview)) |

## DSA, if you need it

Stick to the common patterns: hash maps, two pointers, sliding window, BFS/DFS, heaps, intervals, simple DP. A curated list such as the [NeetCode roadmap](https://neetcode.io/roadmap) is enough; you don't need 500 problems.

## During the round

- Repeat the problem back and ask about input size, malformed input and expected output format.
- Say the simple approach first, then improve it.
- Write readable code with sensible names. Handle errors.
- Test with an example, an edge case and a bad input before saying you're done.
- Atlassian candidates have described "hidden" extra requirements revealed late. Keep your code easy to change.
