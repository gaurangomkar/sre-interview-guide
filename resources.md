# Resources

Things worth your time, grouped by what they're good for. I link to these instead of copying them.

## Free books

- [Site Reliability Engineering](https://sre.google/sre-book/table-of-contents/) and [The Site Reliability Workbook](https://sre.google/workbook/table-of-contents/), free at [sre.google/books](https://sre.google/books/), along with *Building Secure and Reliable Systems*. Read them as context for how one company thought about SRE, not as a playbook. The r/sre FAQ quotes someone pointing out that "even Google didn't actually work like that" ([thread](https://www.reddit.com/r/sre/comments/1kqlh9u/faq_how_does_one_become_an_sre/)).
- [High Performance Browser Networking](https://hpbn.co/).
- [Pro Git](https://git-scm.com/book/en/v2).
- [Automate the Boring Stuff with Python](https://automatetheboringstuff.com/).

## Paid books worth buying

- *Designing Data-Intensive Applications*, Martin Kleppmann ([site](https://dataintensive.net/)).
- *Release It!*, Michael Nygard ([publisher](https://pragprog.com/titles/mnee2/release-it-second-edition/)).
- *UNIX and Linux System Administration Handbook* (check your library).

## Courses and curricula

- [School of SRE](https://linkedin.github.io/school-of-sre/) ([repo](https://github.com/linkedin/school-of-sre)): LinkedIn's beginner curriculum. Strong on Linux, networking, Python and Git; lighter on modern SLO practice and current interviews.
- [Linux Journey](https://linuxjourney.com/), [OverTheWire Bandit](https://overthewire.org/wargames/bandit/).
- [SadServers](https://sadservers.com/): broken Linux servers to fix in the browser. An Apple offer write-up on Blind called it "leetcode for Linux".
- [Kubernetes tutorials](https://kubernetes.io/docs/tutorials/), [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way).
- [Terraform tutorials](https://developer.hashicorp.com/terraform/tutorials).

## Roadmaps

- [sub-zero.dev SRE roadmap](https://sub-zero.dev/guides/sre-roadmap): the best short prose roadmap I found. Same order as this guide, and it insists each step should end with something you ran and broke.
- [roadmap.sh DevOps](https://roadmap.sh/devops): good tool order; light on reliability practice.
- X threads with 12-month plans, for example [Willie The SRE Guy](https://x.com/willie_sre/status/2053435036251128258) and [CodeCrafters](https://x.com/CodeCrafters11/status/2088244730576371743).

## Other repos (link, don't copy)

| Repo | Good for |
|---|---|
| [bregman-arie/devops-exercises](https://github.com/bregman-arie/devops-exercises) | a huge drill bank of questions and exercises. Its own FAQ warns not to assume your interview will include similar questions. |
| [mxssl/sre-interview-prep-guide](https://github.com/mxssl/sre-interview-prep-guide) | a checklist of links by topic |
| [dastergon/awesome-sre](https://github.com/dastergon/awesome-sre) | curated SRE reading |
| [upgundecha/howtheysre](https://github.com/upgundecha/howtheysre) | how companies practise SRE |
| [mawero83/google-sre-skills](https://github.com/mawero83/google-sre-skills) | agent playbooks grounded in sre.google; use once you already operate systems |
| [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer) | system design building blocks (product-style) |
| [alex/what-happens-when](https://github.com/alex/what-happens-when) | the URL question, answered in depth |
| [danluu/post-mortems](https://github.com/danluu/post-mortems) | public postmortems |
| [chassing/linux-sysadmin-interview-questions](https://github.com/chassing/linux-sysadmin-interview-questions) | Linux sysadmin questions from easy to hard, no answers; good for beginner-tier self-testing |
| [trimstray/test-your-sysadmin-skills](https://github.com/trimstray/test-your-sysadmin-skills) | similar questions with answers for many of them; last updated 2024 |
| [trimstray/the-book-of-secret-knowledge](https://github.com/trimstray/the-book-of-secret-knowledge) | a very large list of CLI tools, one-liners and references |
| [jlevy/the-art-of-command-line](https://github.com/jlevy/the-art-of-command-line) | command-line fluency on one page |
| [MichaelCade/90DaysOfDevOps](https://github.com/MichaelCade/90DaysOfDevOps) | a day-by-day DevOps learning journal; useful alongside the intermediate tier |
| [milanm/DevOps-Roadmap](https://github.com/milanm/DevOps-Roadmap) | another tool-ordered roadmap with links |

## Performance and debugging

- [Brendan Gregg: Linux performance](https://www.brendangregg.com/linuxperf.html), [USE method](https://www.brendangregg.com/usemethod.html), [60-second analysis](https://netflixtechblog.com/linux-performance-analysis-in-60-000-milliseconds-accc10403c55).
- [biriukov.dev on shell internals](https://biriukov.dev/docs/fd-pipe-session-terminal/0-sre-should-know-about-gnu-linux-shell-related-internals-file-descriptors-pipes-terminals-user-sessions-process-groups-and-daemons).

## Interview guides used for the company pages

- [TechScreen: SRE interview guide 2026](https://techscreen.app/articles/site-reliability-engineer-interview-guide-2026)
- [Prepfully: Google SRE](https://prepfully.com/interview-guides/google-site-reliability-engineer)
- [Coditioning: Google SRE interview questions](https://www.coditioning.com/blog/17/google-sre-interview-questions)
- [Atlassian SRE Craft guide (PDF)](https://www.atlassian.com/dam/jcr%3A101aa8a4-c417-4388-b843-73747629191c/SRE_Craft_Guide.pdf)
- Candidate reports on Reddit, Blind, Jointaro, Glassdoor, LeetCode Discuss and Reliability Whisperer, cited on each [company page](companies/README.md).
