# Sources

What this guide relies on, and how well each source could be checked. Last full check: 5 Dec 2026.

## How the check was done

- **Links:** every URL in the repo was requested with `curl`, and the CI link checker ([lychee](https://lychee.cli.rs), config in `lychee.toml`) runs on every pull request. Some sites block automated requests; those are listed below and excluded from CI.
- **Reddit:** Reddit blocks scripted access, so original posts were read where possible and comments were checked through search-engine snippets. Where a claim depends on a comment I could only see that way, the page says so.
- **X:** posts were read through the X API, so the text below is what the author actually posted. All of them are self-reported and unverifiable beyond that.
- **GitHub:** stars and last-push dates come from the GitHub API on the date above.
- **Official docs:** Kubernetes, CA/Browser Forum, Let's Encrypt, Terraform, LWN and the Google SRE books were read directly.

Nothing here is a quote unless it's in quotation marks on the page that cites it. Interview reports are paraphrased.

**Status key:**

- **verified:** the post or page was read and says what the guide says.
- **via search:** the thread exists and search snippets match the claim, but I couldn't read it directly. Treat exact wording as approximate.
- **not re-checked:** cited in an earlier version and not re-read in this pass.
- **unverified:** couldn't be confirmed; the guide marks it as such.

## Corrections made in the Dec 2026 check

| Where | What changed | Source |
|---|---|---|
| [Meta](companies/meta.md), [FAQ](faq.md) | "PEs usually can't switch to SWE without interviewing" isn't in the cited post. Reworded to what the post says (Google SRE-SWE can move to SWE without new interviews; Meta PE looks heavy on Linux, kernel and networking) and marked the PE-to-SWE point as coming from replies seen only through search | [r/sre 1q11sgz](https://www.reddit.com/r/sre/comments/1q11sgz/) |
| [Google](companies/google.md), [coding round](interview/rounds/coding.md), [FAQ](faq.md) | "counting 400s from a flat file" couldn't be traced to a readable post; marked unverified and replaced with readable reports | [toptechtransition, Dec 2025](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4) |
| Beginner tier intro | Removed "candidates with AWS, Kubernetes and Terraform on their CV still fail Linux rounds", which the cited thread doesn't say; replaced with a report that describes a Linux round | [r/sre 1fhki82](https://www.reddit.com/r/sre/comments/1fhki82/) |
| [Linux](path/1-beginner/linux.md), [scenario 4](interview/troubleshooting-scenarios.md#4-a-process-is-stuck-in-d-state) | "SIGKILL never works on a D-state process" needed the `TASK_KILLABLE` nuance; scenario 4 contradicted itself | [LWN: TASK_KILLABLE](https://lwn.net/Articles/288056/) |
| [Kubernetes](path/2-intermediate/kubernetes.md), [cheat sheet](interview/cheatsheets/kubernetes-first-checks.md), scenario 11 | `kubectl get endpoints` → EndpointSlices; the v1 Endpoints API is deprecated since 1.33 | [Kubernetes blog, Apr 2025](https://kubernetes.io/blog/2025/04/24/endpoints-deprecation/) |
| [Kubernetes](path/2-intermediate/kubernetes.md) | Added the ingress-nginx retirement (best-effort maintenance ended March 2026) and Gateway API | [Kubernetes blog, Nov 2025](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/), [Gateway API](https://gateway-api.sigs.k8s.io/) |
| [Networking](path/1-beginner/networking.md), [lab 05](labs/05-tls-cert-expiry/) | Shrinking TLS certificate lifetimes | [CA/B Forum SC-081](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/), [Let's Encrypt](https://letsencrypt.org/2025/12/02/from-90-to-45/) |
| [IaC](path/2-intermediate/iac.md) | S3 state locking now uses a lock file; DynamoDB locking is deprecated. Added Terraform's licence change and OpenTofu | [Terraform S3 backend](https://developer.hashicorp.com/terraform/language/backend/s3), [OpenTofu](https://opentofu.org/) |
| [Labs table](labs/README.md), [README](README.md) | The inode lab uses about 2,000 files on a 2,048-inode tmpfs, not "a million" | [lab 02](labs/02-disk-full-inodes/) |
| [Resources](resources.md) | devops-exercises: its FAQ warns not to expect the same questions in interviews, rather than saying they "don't represent real interviews" | [devops-exercises FAQ](https://github.com/bregman-arie/devops-exercises/blob/master/faq.md) |

## Reddit

| Thread | Used for | Status |
|---|---|---|
| [r/sre 1fhki82](https://www.reddit.com/r/sre/comments/1fhki82/) (Sep 2024) | Google SRE-SE L4 rounds | verified |
| [r/sre 1hzm5s3](https://www.reddit.com/r/sre/comments/1hzm5s3/) (Jan 2025) | Google Staff SRE-SE interviewer on practical coding | unverified: removed by moderators |
| [r/sre 1shvm3a](https://www.reddit.com/r/sre/comments/1shvm3a/) (Apr 2026) | "90% of the time" LeetCode; 3 of 8 companies did system design | via search (comment by u/Street_Feeling1220, 12 Apr 2026) |
| [r/sre 1q11sgz](https://www.reddit.com/r/sre/comments/1q11sgz/) (Jan 2026) | Google SRE-SWE vs Meta PE | post verified; replies via search |
| [r/sre 1k5nbvb](https://www.reddit.com/r/sre/comments/1k5nbvb/) (Apr 2025) | Meta PE troubleshooting prep advice | via search |
| [r/sre 1rrc16o](https://www.reddit.com/r/sre/comments/1rrc16o/) | log parsing as practical coding practice | via search |
| [r/sre 1kqlh9u](https://www.reddit.com/r/sre/comments/1kqlh9u/) | r/sre FAQ quotes | via search (content matches; exact wording not seen directly) |
| [r/sre 1ecx60g](https://www.reddit.com/r/sre/comments/1ecx60g/), [1jtzym7](https://www.reddit.com/r/sre/comments/1jtzym7/), [1cp0fne](https://www.reddit.com/r/sre/comments/1cp0fne/) | Microsoft, Amazon, networking gap | not re-checked |
| [r/leetcode 1nj3fvg](https://www.reddit.com/r/leetcode/comments/1nj3fvg/) (Sep 2025) | Meta PE E4 loop | verified |
| [r/leetcode 1j9bcik](https://www.reddit.com/r/leetcode/comments/1j9bcik/) (2025) | Meta PE troubleshooting follow-ups | verified |
| [r/leetcode 1w0czfm](https://www.reddit.com/r/leetcode/comments/1w0czfm/) (Aug 2026) | Google L3 SRE-SWE: three coding rounds and behavioural | verified |
| [r/leetcode 1lc543q](https://www.reddit.com/r/leetcode/comments/1lc543q/) | Netflix: 45-minute SRE technical plus CodeSignal | verified |
| [r/cscareerquestionsEU 1i18h58](https://www.reddit.com/r/cscareerquestionsEU/comments/1i18h58/) | Meta PE phone screen, LRU cache variant | via search |
| [r/devops 1nhlgn0](https://www.reddit.com/r/devops/comments/1nhlgn0/) (Sep 2025) | Zeta SRE 2 questions | via search |
| [r/devops 1jrbvm2](https://www.reddit.com/r/devops/comments/1jrbvm2/) (Apr 2025) | coding rounds becoming infrastructure tasks | via search |
| [r/devops 1km7db7](https://www.reddit.com/r/devops/comments/1km7db7/) (May 2025) | live Docker/Kubernetes troubleshooting | via search |
| [r/devops 1li7dte](https://www.reddit.com/r/devops/comments/1li7dte/) (Jun 2025) | distributed key-value store design | via search |
| [r/devops 1r98h8f](https://www.reddit.com/r/devops/comments/1r98h8f/) (Feb 2026) | junior DevOps questions | via search |
| [r/devops 1pbi1cr](https://www.reddit.com/r/devops/comments/1pbi1cr/) | Visa | verified |
| [r/kubernetes 1twmuse](https://www.reddit.com/r/kubernetes/comments/1twmuse/) (Jun 2026) | Kubernetes concept questions | via search |
| [r/kubernetes 1eyjlog](https://www.reddit.com/r/kubernetes/comments/1eyjlog/) | "Linux, then containers, then Kubernetes" | via search (content matches) |
| [r/DevelEire 1pts05y](https://www.reddit.com/r/DevelEire/comments/1pts05y/), [194ye9u](https://www.reddit.com/r/DevelEire/comments/194ye9u/) | Workday, Intercom | verified |
| [r/stripe 1hovh2q](https://www.reddit.com/r/stripe/comments/1hovh2q/) | Stripe Integration Reliability Engineer rounds | via search |
| [r/ExperiencedDevs 1jrbuvi](https://www.reddit.com/r/ExperiencedDevs/comments/1jrbuvi/) (Apr 2025) | senior/staff SRE loops: easy-to-medium LeetCode as a bar, design and behavioural weigh more ([staff loop](interview/staff-loop.md)) | via search (comment by u/maybe_madison, 4 Apr 2025) |
| [r/ExperiencedDevs 1axr2hp](https://www.reddit.com/r/ExperiencedDevs/comments/1axr2hp/) (Feb 2024) | staff engineer loops generally: extra design and leadership panels | via search |
| [r/InterviewCoderHQ 1r0hr05](https://www.reddit.com/r/InterviewCoderHQ/comments/1r0hr05/), [r/cscareerquestions 1fad144](https://www.reddit.com/r/cscareerquestions/comments/1fad144/), [r/developersIndia 1gb5jm3](https://www.reddit.com/r/developersIndia/comments/1gb5jm3/) | Stripe SWE, Amazon SysDE, Razorpay | not re-checked |

## X

All read through the X API on 5 Dec 2026. All are self-reported; none can be checked further.

| Post | Used for | Kind |
|---|---|---|
| [@fromcodetocloud, 27 Mar 2026](https://x.com/fromcodetocloud/status/2037513336179556523) | two Python scripts in an SRE round (disk over 80%, HTTP health check) | first-hand |
| [@PrudhviNag32, 12 Feb 2026](https://x.com/PrudhviNag32/status/2021789741675688099) | pods stuck in `ContainerCreating` on 5,000+ nodes | first-hand |
| [@harsh_dev8086, 19 May 2024](https://x.com/harsh_dev8086/status/1792245127412646098) | tracking 500s on a dashboard | first-hand |
| [@immanuel_vibe, 28 Apr 2026](https://x.com/immanuel_vibe/status/2049188053764526571) | NALSD bandwidth maths (5 PB over 10 Gbps ≈ 46 days, which checks out) | advice, not first-hand; links to a commercial site |
| [@willie_sre, 10 May 2026](https://x.com/willie_sre/status/2053435036251128258) | example 12-month plan | roadmap |
| [@CodeCrafters11, 14 Aug 2026](https://x.com/CodeCrafters11/status/2088244730576371743) | example roadmap | roadmap |

Several other accounts posting "SRE interview questions" on X turned out to be selling coaching or courses. I didn't use them as evidence.

## GitHub

As of 5 Dec 2026, from the GitHub API.

| Repo | Stars | Last push | Notes |
|---|---|---|---|
| [bregman-arie/devops-exercises](https://github.com/bregman-arie/devops-exercises) | 87k | Dec 2025 | drill bank; not real interview questions by its own account |
| [mxssl/sre-interview-prep-guide](https://github.com/mxssl/sre-interview-prep-guide) | 9.3k | Dec 2026 | link checklist; prompted adding monitoring basics |
| [linkedin/school-of-sre](https://github.com/linkedin/school-of-sre) | 8.2k | Dec 2026 | beginner curriculum |
| [jlevy/the-art-of-command-line](https://github.com/jlevy/the-art-of-command-line) | 163k | Jun 2024 | |
| [trimstray/the-book-of-secret-knowledge](https://github.com/trimstray/the-book-of-secret-knowledge) | 264k | Nov 2024 | |
| [trimstray/test-your-sysadmin-skills](https://github.com/trimstray/test-your-sysadmin-skills) | 12k | Nov 2024 | |
| [chassing/linux-sysadmin-interview-questions](https://github.com/chassing/linux-sysadmin-interview-questions) | 5.4k | Mar 2024 | |
| [MichaelCade/90DaysOfDevOps](https://github.com/MichaelCade/90DaysOfDevOps) | 31k | Jun 2026 | |
| [milanm/DevOps-Roadmap](https://github.com/milanm/DevOps-Roadmap) | 21k | Nov 2026 | |
| [kelseyhightower/kubernetes-the-hard-way](https://github.com/kelseyhightower/kubernetes-the-hard-way), [donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer), [danluu/post-mortems](https://github.com/danluu/post-mortems), [alex/what-happens-when](https://github.com/alex/what-happens-when), [dastergon/awesome-sre](https://github.com/dastergon/awesome-sre), [upgundecha/howtheysre](https://github.com/upgundecha/howtheysre) | | | links checked |

The Google SRE books have no official GitHub repo; cite [sre.google/books](https://sre.google/books/) instead.

## Interview-report sites

| Site | Status |
|---|---|
| [Reliability Whisperer](https://reliabilitywhisperer.substack.com/) | read directly; the free part of each post was enough for what's cited. Posts are anonymous candidate write-ups |
| [toptechtransition](https://experiences.toptechtransition.com/e/google-site-reliability-engineer-interview-3f10d4) | read directly |
| Jointaro | blocks scripts (HTTP 429), excluded from CI. Spot-checked by hand: the Cloudflare Dec 2025 and Google Jul 2025 reports say what the guide says. The Sumo Logic (Feb 2025) and DeepL (Oct 2025) Staff SRE reports used on the [staff loop](interview/staff-loop.md) page were read on 6 Dec 2026. The rest weren't re-read in this pass |
| Glassdoor, LeetCode Discuss, Blind | block scripts (HTTP 403); excluded from CI; not re-read in this pass |
| Dataford, DataInterview | block scripts (HTTP 429); not re-read in this pass |
| devopsnetwork.in | now returns HTTP 402 (payment required). The Coinbase, Flipkart, Razorpay and Swiggy reports cited from it can't be checked without paying |
| bytes.swiggy.com | timed out; unverified |
| Atlassian SRE Craft guide, Coinbase blog, Netflix tech blog, Cloudflare Learning Center | block scripts (403/405) but load in a browser |

## Technical sources for the staff tier

The [staff depth](path/4-staff/README.md) pages make specific technical claims: defaults, limits, formulas and incident details. Each was checked against a primary source on 6 Dec 2026, by reading the page (or the kernel source) and matching the text. Where a page cites a number, the source is linked inline next to it. The main sources:

| Area | Primary sources | Used for |
|---|---|---|
| Linux scheduler, cgroups, memory | [kernel docs: cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html), [PSI](https://docs.kernel.org/accounting/psi.html), [EEVDF](https://docs.kernel.org/scheduler/sched-eevdf.html); kernel source (`mm/page-writeback.c`, `mm/oom_kill.c`); [proc(5)](https://man7.org/linux/man-pages/man5/proc.5.html) | `cpu.max` and `cpu.weight` defaults, `memory.high` vs `memory.max`, PSI, writeback defaults (10/20, 5 s, 30 s), OOM scoring, `oom_score_adj` range |
| Linux tooling | [Brendan Gregg: perf](https://www.brendangregg.com/perf.html), [eBPF](https://www.brendangregg.com/ebpf.html), [flame graphs](https://www.brendangregg.com/flamegraphs.html); [bcc](https://github.com/iovisor/bcc), [bpftrace](https://github.com/bpftrace/bpftrace) | tool names and one-liners |
| TCP/IP | [kernel ip-sysctl docs](https://docs.kernel.org/networking/ip-sysctl.html), `include/net/tcp.h`, RFC [9293](https://www.rfc-editor.org/rfc/rfc9293), [6298](https://www.rfc-editor.org/rfc/rfc6298), [6928](https://www.rfc-editor.org/rfc/rfc6928), [8985](https://www.rfc-editor.org/rfc/rfc8985), [9438](https://www.rfc-editor.org/rfc/rfc9438), [1191](https://www.rfc-editor.org/rfc/rfc1191), [4821](https://www.rfc-editor.org/rfc/rfc4821), [8899](https://www.rfc-editor.org/rfc/rfc8899), [8446](https://www.rfc-editor.org/rfc/rfc8446), [9000](https://www.rfc-editor.org/rfc/rfc9000) | `somaxconn` 4096 since 5.4, `tcp_tw_reuse`, `tcp_syn_retries`, `TCP_TIMEWAIT_LEN`, RTO minimum, initial window 10, `tcp_tw_recycle` removed in 4.12 |
| Conntrack and DNS | [nf_conntrack sysctl docs](https://docs.kernel.org/networking/nf_conntrack-sysctl.html), [resolv.conf(5)](https://man7.org/linux/man-pages/man5/resolv.conf.5.html), [kubernetes#56903](https://github.com/kubernetes/kubernetes/issues/56903), [NodeLocal DNSCache](https://kubernetes.io/docs/tasks/administer-cluster/nodelocaldns/) | table sizing and timeouts, `ndots`, the 5-second DNS delay |
| Kubernetes and etcd | [kubernetes.io docs](https://kubernetes.io/docs/) (large clusters, APF, QoS, eviction, kube-proxy modes, HPA, kubelet config, images, seccomp, user namespaces, admission webhook good practices), [etcd v3.6 docs](https://etcd.io/docs/v3.6/) (limits, maintenance, tuning, hardware, metrics) | scale limits, etcd quota and request size, compaction, QoS `oom_score_adj`, eviction defaults, IPVS deprecation, image GC thresholds |
| Container runtimes | [OCI runtime spec](https://github.com/opencontainers/runtime-spec), [containerd runtime v2](https://github.com/containerd/containerd/blob/main/docs/runtime-v2.md), [runc terminals and modes](https://github.com/opencontainers/runc/blob/main/docs/terminals.md), [overlayfs](https://docs.kernel.org/filesystems/overlayfs.html), [Docker seccomp](https://docs.docker.com/engine/security/seccomp/) and [capabilities](https://docs.docker.com/engine/containers/run/) | shim role, copy-up, about 44 blocked syscalls, 14 default capabilities |
| Distributed systems | Google SRE book chapters on [handling overload](https://sre.google/sre-book/handling-overload/), [cascading failures](https://sre.google/sre-book/addressing-cascading-failures/), [critical state](https://sre.google/sre-book/managing-critical-state/), [service best practices](https://sre.google/sre-book/service-best-practices/); [The Tail at Scale](https://www.barroso.org/publications/TheTailAtScale.pdf); [Raft](https://raft.github.io/); AWS Builders' Library; [Metastable Failures in the Wild (OSDI'22)](https://www.usenix.org/conference/osdi22/presentation/huang-lexiang) | retry budgets (3 attempts, 10%), adaptive throttling formula, criticality classes, N+2, five-replica guidance, the 63% fan-out figure and hedging numbers, 22 metastable failures / 4 of 15 AWS outages |
| Observability | [Prometheus storage](https://prometheus.io/docs/prometheus/latest/storage/), [instrumentation](https://prometheus.io/docs/practices/instrumentation/), [TSDB stats API](https://prometheus.io/docs/prometheus/latest/querying/api/), [Gorilla paper](https://www.vldb.org/pvldb/vol8/p1816-teller.pdf), [OpenTelemetry sampling](https://opentelemetry.io/docs/concepts/sampling/), [tail sampling processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor), [SRE workbook: alerting on SLOs](https://sre.google/workbook/alerting-on-slos/) | 1-2 bytes per sample and the sizing formula, 128 MB WAL segments, 2-hour blocks, cardinality guidance, 1.37 bytes per point, tail sampler defaults, burn-rate table |
| Delivery and IaC | [SRE workbook: canarying](https://sre.google/workbook/canarying-releases/), [Argo Rollouts](https://argo-rollouts.readthedocs.io/), [Flagger](https://docs.flagger.app/), [DORA metrics](https://dora.dev/guides/dora-metrics/), [Terraform docs](https://developer.hashicorp.com/terraform/docs), [OpenTofu state encryption](https://opentofu.org/docs/language/state/encryption/) | canary definition, rollout tools, the five DORA metrics, state locking and secrets, `moved`/`import`/`removed`, `-detailed-exitcode` |
| Queueing and capacity | [Little's law](https://en.wikipedia.org/wiki/Little%27s_law), [M/M/1 queue](https://en.wikipedia.org/wiki/M/M/1_queue), [Universal Scalability Law](https://www.perfdynamics.com/Manifesto/USLscalability.html), [Marc Brooker on utilisation](https://brooker.co.za/blog/2021/08/05/utilization.html) | formulas and the utilisation table (computed, not quoted) |
| Chaos | [Principles of Chaos Engineering](https://principlesofchaos.org/), [AWS FIS](https://docs.aws.amazon.com/fis/latest/userguide/what-is.html), [tc-netem(8)](https://man7.org/linux/man-pages/man8/tc-netem.8.html) | the four steps, stop conditions |
| Staff interviews | [StaffEng guides](https://staffeng.com/guides/) by Will Larson | signals and formats for staff-plus loops, archetypes |
| Linux depth | [io_uring(7)](https://man7.org/linux/man-pages/man7/io_uring.7.html), kernel `net/core/net-procfs.c`, [LWN: TASK_KILLABLE](https://lwn.net/Articles/288056/), [kernel docs: transparent hugepages](https://docs.kernel.org/admin-guide/mm/transhuge.html) | softnet_stat columns, io_uring rings, D state and `hung_task_panic`, THP modes |
| Networks at the edge | [AWS NAT gateway](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-troubleshooting.html), [NLB](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/network-load-balancers.html), [Cloud NAT](https://cloud.google.com/nat/docs/overview), [socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html), [RFC 4786](https://www.rfc-editor.org/rfc/rfc4786) | 55,000 connections per destination, 350 s idle timeouts, Cloud NAT port allocation, `SO_REUSEPORT`, anycast |
| Kubernetes operations | [version skew policy](https://kubernetes.io/releases/version-skew-policy/), [pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination), [topology spread](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/), [Cluster Autoscaler FAQ](https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/FAQ.md), [network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/), [auditing](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/) | kubelet skew, termination grace, scale-down thresholds, policy isolation, audit levels |
| Databases | PostgreSQL docs ([WAL](https://www.postgresql.org/docs/current/runtime-config-wal.html), [replication](https://www.postgresql.org/docs/current/runtime-config-replication.html), [vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html)), [PostgreSQL wiki: fsync errors](https://wiki.postgresql.org/wiki/Fsync_Errors), [Patroni](https://patroni.readthedocs.io/en/latest/), [PgBouncer](https://www.pgbouncer.org/config.html), [gh-ost](https://github.com/github/gh-ost) | `synchronous_commit` values, lag columns, slot limits, Patroni timings and watchdog, wraparound thresholds, pool modes |
| Security and supply chain | [Kubernetes Secrets good practices](https://kubernetes.io/docs/concepts/security/secrets-good-practices/), [SPIFFE](https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/), [SLSA v1.2](https://slsa.dev/spec/v1.2/), [Sigstore](https://docs.sigstore.dev/), [CISA KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog), [EPSS](https://www.first.org/epss/), NVD and GitHub advisories for the CVEs cited | encryption at rest defaults, SPIFFE IDs, SLSA build levels, Fulcio certificate lifetime, KEV and EPSS, Log4Shell, xz, tj-actions dates and versions |
| Cloud and multi-region | [AWS Fault Isolation Boundaries](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html), [AWS DR whitepaper](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html), [Route 53 health checks](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/dns-failover-determining-health-of-endpoints.html), [ARC routing control](https://docs.aws.amazon.com/r53recovery/latest/dg/routing-control.html), [Google Cloud regions and zones](https://cloud.google.com/compute/docs/regions-zones), [Azure availability zones](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview) | zone distance, control vs data plane, home regions of global services, the 18% health check rule, ARC's five-Region clusters, the four DR strategies |
| Incident leadership | Google SRE book ([Managing Incidents](https://sre.google/sre-book/managing-incidents/), [Postmortem Culture](https://sre.google/sre-book/postmortem-culture/)), [workbook: Incident Response](https://sre.google/workbook/incident-response/), [PagerDuty incident response docs](https://response.pagerduty.com/) | the three Cs, roles, when to declare, postmortem triggers, severity example, postmortem deadlines |

**Postmortems** cited in the staff tier, all read directly: [GitHub, Oct 2018](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/), [Roblox, Oct 2021](https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021), [AWS, Dec 2021](https://aws.amazon.com/message/12721/), [AWS S3, Feb 2017](https://aws.amazon.com/message/41926/), [Facebook, Oct 2021](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/), [Cloudflare, Jul 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/), [CrowdStrike, Jul 2024](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/), [Google Cloud, Jun 2025](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW), [OpenAI, Dec 2024](https://status.openai.com/incidents/ctrsv3lwd797), [AWS Kinesis, Nov 2020](https://aws.amazon.com/message/11201/), [AWS DynamoDB, Oct 2025](https://aws.amazon.com/message/101925/), [GitLab, Jan 2017](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/), [Sentry, wraparound](https://blog.sentry.io/transaction-id-wraparound-in-postgres/), [CircleCI, Jan 2023](https://circleci.com/blog/jan-4-2023-incident-report/), [Codecov, 2021](https://about.codecov.io/security-update/).

**Couldn't read directly, so not relied on:** the Bronson et al. HotOS'21 metastable-failures PDF (the link returns an HTML page; the OSDI'22 follow-up is cited instead), ACM Queue articles including Facebook's "Fail at Scale" and Google's DiRT write-up (HTTP 403), the CACM copy of The Tail at Scale (the author's PDF was used instead), the Weave Works conntrack blog post (403; the Kubernetes issue is cited instead), the MySQL reference manual (403, so the databases page uses PostgreSQL docs for specifics), and Atlassian's April 2022 post-incident review (405 to scripted fetches, so it isn't cited). The Terraform version that introduced write-only arguments isn't stated on the IaC page because it wasn't confirmed.

**Worked examples are computed, not quoted.** Sizing examples (Prometheus disk for 10,000 pods, quorum failure probabilities, zone headroom, Little's law examples) are arithmetic from the formulas above, with assumptions stated on the page.

## Sources for the learning tracks

The beginner and intermediate track pages added in Dec 2026 were checked against these on 6 Dec 2026. Commands and scripts on those pages were run on a Linux box while writing; the backup, retry and disk-check scripts on the shell scripting page pass ShellCheck. The Python coding solutions have a unittest suite that runs in CI.

| Area | Primary sources | Used for |
|---|---|---|
| Linux basics and admin | man7.org pages: [chmod(1)](https://man7.org/linux/man-pages/man1/chmod.1.html), [umask(2)](https://man7.org/linux/man-pages/man2/umask.2.html), [passwd(5)](https://man7.org/linux/man-pages/man5/passwd.5.html), [login.defs(5)](https://man7.org/linux/man-pages/man5/login.defs.5.html), [crontab(5)](https://man7.org/linux/man-pages/man5/crontab.5.html), [fstab(5)](https://man7.org/linux/man-pages/man5/fstab.5.html), [systemd.service(5)](https://man7.org/linux/man-pages/man5/systemd.service.5.html), [systemd.unit(5)](https://man7.org/linux/man-pages/man5/systemd.unit.5.html), [systemd.timer(5)](https://man7.org/linux/man-pages/man5/systemd.timer.5.html), [systemd-system.conf(5)](https://man7.org/linux/man-pages/man5/systemd-system.conf.5.html), [journald.conf(5)](https://man7.org/linux/man-pages/man5/journald.conf.5.html), [logrotate(8)](https://man7.org/linux/man-pages/man8/logrotate.8.html), [lvextend(8)](https://man7.org/linux/man-pages/man8/lvextend.8.html), [mdadm(8)](https://man7.org/linux/man-pages/man8/mdadm.8.html), [ssh(1)](https://man7.org/linux/man-pages/man1/ssh.1.html), [sshd_config(5)](https://man7.org/linux/man-pages/man5/sshd_config.5.html), [regex(7)](https://man7.org/linux/man-pages/man7/regex.7.html), [top(1)](https://man7.org/linux/man-pages/man1/top.1.html); [FHS 3.0](https://refspecs.linuxfoundation.org/FHS_3.0/fhs/index.html); [sudo and visudo docs](https://www.sudo.ws/docs/man/visudo.man/); [GNU sed manual](https://www.gnu.org/software/sed/manual/sed.html) | umask 022, sticky bit, UID_MIN 1000, cron day-of-month/day-of-week rule, fstab fields and `nofail`, `Restart=` values, start limit 5 in 10 s, `Persistent=`, journald `Storage=auto`, `copytruncate` loss window, `lvextend -r`, RAID levels, ssh `-L`/`-J`, `StrictModes`, `PermitRootLogin` default, sed `-i` |
| Virtualisation and hardware | [KVM API](https://docs.kernel.org/virt/kvm/api.html), [kernel RAS docs](https://docs.kernel.org/admin-guide/RAS/main.html), [AWS Nitro System](https://docs.aws.amazon.com/ec2/latest/instancetypes/ec2-nitro-instances.html) | `/dev/kvm`, EDAC counters, Nitro hypervisor |
| Coding solutions and questions to ask | [AWS Architecture Blog: Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/), [Stripe idempotent requests](https://docs.stripe.com/api/idempotent_requests), [Redis INCR rate limiter pattern](https://redis.io/docs/latest/commands/incr/), Google SRE book: [Eliminating Toil](https://sre.google/sre-book/eliminating-toil/) and [Being On-Call](https://sre.google/sre-book/being-on-call/) | full jitter beats no jitter on work and time; Stripe key pruning after at least 24 hours and errors on concurrent same-key requests; INCR plus EXPIRE limiter; toil goal below 50%; at most 2 incidents per 12-hour shift |
| Data stores, queues and lab 13 | PostgreSQL docs: [transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html), [MVCC](https://www.postgresql.org/docs/current/mvcc-intro.html), [EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html), [multicolumn indexes](https://www.postgresql.org/docs/current/indexes-multicolumn.html), [index-only scans](https://www.postgresql.org/docs/current/indexes-index-only-scans.html), [vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html), [high availability](https://www.postgresql.org/docs/current/warm-standby.html); MySQL 8.4: [InnoDB isolation levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html), [clustered indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html); Redis: [eviction](https://redis.io/docs/latest/develop/reference/eviction/), [redis.conf](https://raw.githubusercontent.com/redis/redis/unstable/redis.conf), [persistence](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/), [Pub/Sub](https://redis.io/docs/latest/develop/pubsub/), [Streams](https://redis.io/docs/latest/develop/data-types/streams/); Kafka 4.3: [introduction](https://kafka.apache.org/43/getting-started/introduction/), [design](https://kafka.apache.org/43/design/design/), [operations](https://kafka.apache.org/43/operations/basic-kafka-operations/), [broker](https://kafka.apache.org/43/configuration/broker-configs/), [producer](https://kafka.apache.org/43/configuration/producer-configs/) and [consumer](https://kafka.apache.org/43/configuration/consumer-configs/) configs, [rebalance protocol](https://kafka.apache.org/43/operations/consumer-rebalance-protocol/); [librdkafka configuration](https://github.com/confluentinc/librdkafka/blob/master/CONFIGURATION.md); AWS SQS: [visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html), [standard](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html) and [FIFO](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-fifo-queues.html) queues, [DLQs](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html); RabbitMQ: [confirms](https://www.rabbitmq.com/docs/confirms), [quorum queues](https://www.rabbitmq.com/docs/quorum-queues) | Read Committed (PostgreSQL) and Repeatable Read (InnoDB) defaults; clustered vs heap storage; leftmost-column rule; streaming replication async by default; Redis `noeviction` default and `everysec` AOF; Pub/Sub at-most-once; one consumer per partition per group; `num.partitions` 1 and auto-create on by default; `acks=all` and idempotence defaults; `min.insync.replicas` and replication factor defaults 1; retention 168 h; `max.poll.interval.ms` 5 min; KIP-848 GA in 4.0; partition-increase side effects; librdkafka metadata refresh 5 min; SQS 30 s default visibility, 12 h max, at-least-once standard queues. The EXPLAIN plans, lost-update and serialization-failure demos were run on PostgreSQL 17; lab 13 passes `test-all.sh` |

## Still unverified

- The "count 400s from a flat file" Google question.
- Anything sourced only from the removed r/sre 1hzm5s3 post.
- The replies in r/sre 1q11sgz about Meta PE-to-SWE moves.
- Reports on devopsnetwork.in (paywalled) and bytes.swiggy.com (timed out).
- A LinkedIn post retelling a friend's Google SRE loop (mentioned on the [Google page](companies/google.md) as second-hand).
