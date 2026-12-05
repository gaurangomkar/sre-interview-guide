# Spotify

**Evidence:** moderate (senior engineer loops, reliability-heavy) · **Last checked:** 5 Dec 2026 · **Titles:** Senior Engineer (infrastructure/reliability), SRE titles less common

> **Confirm the loop with your recruiter.** Reports found are for senior engineer roles with a strong reliability flavour, not roles titled SRE.

## Round by round

**Onsite, May 2025 ([Blind debrief](https://www.teamblind.com/post/how-did-i-do-on-my-spotify-interview-rd4youtk), [case-study thread](https://www.teamblind.com/post/Spotify-case-study-round-for-onsite-interview-8Pacsain)):**

1. **Values.**
2. **Case study:** debug a production incident. The interviewer reveals dashboards, command output and code as you ask. Infrastructure-level mitigations (firewall rules, nginx tricks) can be fair game.
3. **Coding:** a graph traversal framed as filesystem dedupe with hard links, so OS APIs matter.
4. **System design:** a monitoring and alerting system, with a self-hosted vs managed follow-up.

## What's tested

Incident handling with partial information, practical coding that touches the OS, observability design.

## Prep tips

- Run the [60-minute troubleshooting mock](../interview/mocks.md) where information is revealed only on request.
- Know hard links, inodes and how to walk a filesystem safely ([Stage 0 Linux](../stages/stage-0-foundations/linux.md)).
- Design a monitoring system end to end: collection, storage, cardinality, alert routing, and when you'd buy instead of build.

## Sources

- [Blind: how did I do on my Spotify interview](https://www.teamblind.com/post/how-did-i-do-on-my-spotify-interview-rd4youtk) (May 2025)
- [Blind: Spotify case study round](https://www.teamblind.com/post/Spotify-case-study-round-for-onsite-interview-8Pacsain) (May 2025)
