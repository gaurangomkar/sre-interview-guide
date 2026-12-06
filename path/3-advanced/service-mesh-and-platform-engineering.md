# Service mesh and platform engineering

Part of the [Kubernetes track](../../tracks/kubernetes.md) and the [networking track](../../tracks/networking.md). **Prerequisites:** [Kubernetes operations](../2-intermediate/kubernetes-ops.md), [networking](../1-beginner/networking.md) and [observability](../2-intermediate/observability.md). **Time:** 6-8 hours.

Two topics that come up in senior interviews at companies running many services on Kubernetes. A service mesh moves networking concerns (encryption, retries, traffic splitting, telemetry) out of application code into infrastructure. Platform engineering is the practice of building an internal product that lets application teams ship without becoming Kubernetes experts. Both are things SREs often end up owning, and both have a way of becoming the outage.

## Service mesh

### The problem it solves

With a few services, each team can put TLS, retries, timeouts and metrics into its own code. With hundreds of services in five languages, you get five retry implementations with different bugs, TLS that half the teams skipped, and no consistent picture of who calls whom. A mesh puts a proxy on the path of every service-to-service call and configures all of them centrally, so these behaviours are the same everywhere and change without redeploying applications.

What a mesh typically gives you:

- **Mutual TLS** between services, with certificates issued and rotated automatically, and an identity for each workload (usually derived from its Kubernetes service account) that authorisation policies can use.
- **Traffic management:** timeouts, retries with budgets, circuit breaking, weighted routing for canaries, mirroring traffic to a new version.
- **Telemetry:** request rate, errors and latency for every pair of services, without code changes, plus trace headers propagated between hops (applications still have to forward them).
- **Policy:** "only the checkout service may call payments", enforced by the proxies.

### How it's built

Every mesh has a **control plane** (it computes configuration and issues certificates) and a **data plane** (the proxies that carry traffic). The data plane shapes differ:

| Model | How it works | Examples |
|---|---|---|
| Sidecar | a proxy container in every pod; iptables rules redirect the pod's traffic through it | Istio (Envoy) in sidecar mode, Linkerd (its own Rust proxy) |
| Per-node proxy plus optional L7 proxies | a shared proxy on each node handles mTLS and L4; separate proxies handle HTTP-level features only where you need them | Istio ambient mode (ztunnel plus waypoint proxies), GA in Istio 1.24 ([announcement](https://istio.io/latest/blog/2024/ambient-reaches-ga/)) |
| eBPF in the kernel plus a per-node Envoy | the CNI handles L3/L4 in eBPF; L7 goes through Envoy on the node | Cilium service mesh |

Sidecars are the most mature and give each pod its own proxy, at the cost of CPU and memory in every pod, extra latency on every hop, and lifecycle problems (below). The per-node models cut that overhead and avoid restarting pods to upgrade the proxy, but a node-level proxy is shared, so its failure or overload affects every pod on the node.

Kubernetes' own **Gateway API** now has a mesh profile (the GAMMA initiative), so the same `HTTPRoute` resources can describe both north-south traffic at the edge and east-west traffic inside the mesh.

### How meshes fail

These come up in interviews as "tell me about a time" or as scenarios:

- **Sidecar startup and shutdown order.** The app starts before its proxy is ready and its first calls fail; or on shutdown the proxy exits first and in-flight requests are cut. Kubernetes native sidecars (init containers with `restartPolicy: Always`, stable since 1.33 per the [sidecar containers docs](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/)) start before and stop after the main containers, which fixes most of this. Jobs that never finish because the sidecar keeps running are the same family of problem.
- **Retries multiplying.** If the client library retries 3 times and the mesh also retries 3 times at each of three hops, one failing request can become dozens at the bottom of the call chain. That's a retry storm ([lab 11](../../labs/11-retry-storm/) shows one). Retry in one layer, with a budget.
- **Certificate expiry.** The mesh's root or intermediate CA expires, or the control plane can't issue certificates, and workloads fail mTLS as their certificates lapse. [Security and supply chain](../4-staff/security-and-supply-chain.md) covers the rotation planning.
- **Control plane outage.** Proxies keep their last configuration, so traffic usually keeps flowing (static stability), but new pods can't get configuration or certificates. Know which of those your mesh does.
- **Resource overhead.** Proxies need CPU and memory. With tight limits they throttle and add latency to every request, and on a cluster with thousands of pods the sidecars can be a large share of total requests.
- **Opaque errors.** Users see 503s and nobody knows whether the app or the proxy generated them.

### Debugging through Envoy

Envoy is the data plane for Istio, Cilium's L7 path, and many gateways. Its access logs carry **response flags** that say why the proxy failed a request (defined in Envoy's [stream info](https://github.com/envoyproxy/envoy/blob/main/envoy/stream_info/stream_info.h)):

| Flag | Meaning | Usually |
|---|---|---|
| `UH` | no healthy upstream | every endpoint failed health checks, or the Service has no ready pods |
| `UF` | upstream connection failure | the pod refused or reset the connection; often mTLS mismatch or the app not listening |
| `UO` | upstream overflow | a circuit breaker limit (max connections or pending requests) tripped |
| `URX` | upstream retry limit exceeded | the request was retried and every attempt failed |
| `NR` | no route found | routing configuration doesn't match the host or path |

A 503 with `UH` points at endpoints; with `UO`, at circuit-breaker settings that are too tight for the load; with no flag at all, the application itself returned 503. In Istio, `istioctl proxy-status` shows whether each proxy has the latest config, and `istioctl proxy-config clusters|routes|endpoints <pod>` shows what one proxy actually believes.

### Do you need one?

A mesh is a large piece of infrastructure to run. Arguments for: a compliance requirement for encryption in transit everywhere, many languages, a need for consistent canaries and per-route telemetry. Arguments against: a small number of services, a team without capacity to own another control plane, or needs that a CNI with network policies and encryption, plus a good client library, already cover. A reasonable interview answer names the specific requirement first and the tool second.

## Platform engineering

### What it is

A platform team builds the internal tools and paved paths that application teams use to build, deploy and run their services: a way to create a new service from a template, a standard CI/CD pipeline, clusters and databases on request, default dashboards and alerts, secrets handling. The result is often called an **internal developer platform**, and the portal in front of it is often [Backstage](https://backstage.io/) (a CNCF incubating project, originally from Spotify).

The core ideas:

- **Platform as a product.** Application developers are the customers. The platform team does user research, has a roadmap, measures adoption and satisfaction, and treats documentation as part of the product. A platform people are forced to use but avoid whenever they can has failed.
- **Golden paths.** The supported, easiest way to do a common task: "create a Go service with a pipeline, dashboards and an SLO in ten minutes". Teams can leave the path, but then they own what they built.
- **Self-service with guardrails.** Teams provision what they need through an API or a pull request, and policies enforce the rules (cost limits, encryption, approved regions) without a ticket queue.
- **Thinnest viable platform.** From the book *Team Topologies*: start with the smallest thing that helps (sometimes a wiki page of conventions) and grow it only where teams are struggling. Platform teams that build a grand abstraction before talking to users tend to build the wrong one.

### How it relates to SRE

They overlap heavily, and in many companies the same people do both. A useful distinction: SRE is about the reliability of services, measured with SLOs; platform engineering is about the productivity of the teams building them, measured with things like lead time for changes, time to onboard a new service, and developer satisfaction. Reliability built into the platform (default SLOs, standard alerts, safe deploys, sensible resource requests) reaches every team that uses it, which is why SREs often move into platform roles.

The platform is also production. If the deploy pipeline, the internal portal or the shared cluster is down, nobody ships. Platform teams need SLOs for their own services, on-call, and postmortems like any other.

### Measuring a platform

- **Adoption:** what fraction of services use the golden path, and is it rising without mandates?
- **Delivery:** the [DORA metrics](https://dora.dev/guides/dora-metrics-four-keys/) (deployment frequency, lead time, change failure rate, time to restore) for teams on and off the platform.
- **Onboarding:** time from "new service" to first production deploy.
- **Satisfaction:** a short, regular developer survey, and support ticket volume by topic.
- **Cost:** infrastructure spend per service or per request, visible to the teams that cause it.

## Exercises

1. A request through the mesh returns 503 and the sidecar's access log shows `UO`. What happened and what do you check?

   <details>
   <summary>Solution</summary>

   The proxy's circuit breaker rejected the request because a limit (maximum connections, pending requests or concurrent requests to that upstream) was reached. Check the destination's circuit-breaker settings (in Istio, the `DestinationRule` connection pool settings) against the actual concurrency at peak, and whether the upstream got slower (slower responses mean more requests in flight at the same rate). Raising the limit hides the problem if the upstream really is overloaded; fix the latency or add capacity first.

   </details>

2. After enabling the mesh, a batch Job's pods never complete, although the main container exits successfully. Why, and how do you fix it?

   <details>
   <summary>Solution</summary>

   The sidecar proxy is a regular container that keeps running, so the pod never reaches a completed state. Use Kubernetes native sidecars (the proxy declared as an init container with `restartPolicy: Always`), which are stopped automatically when the main containers finish; most meshes can inject their proxy that way. On older clusters, the workaround was having the job tell the proxy to exit when it finished.

   </details>

3. Your company has 40 services in two languages and a security requirement for encryption in transit. Make the case for and against a service mesh.

   <details>
   <summary>Example answer</summary>

   For: mTLS everywhere with automatic rotation, without changing 40 codebases; workload identity for authorisation policies; consistent telemetry. Against: a control plane to run and upgrade, proxy overhead, a new class of failures, and a team that must learn it. Alternatives: CNI-level encryption (WireGuard or IPsec in Cilium or Calico) meets "encryption in transit" with much less machinery, but gives no per-request identity or L7 features. If the requirement is only encryption, start with the CNI; if you also need identity-based policy and traffic splitting, the mesh earns its cost.

   </details>

4. You're asked to set up a platform team. What do you do in the first 90 days?

   <details>
   <summary>Example answer</summary>

   Talk to application teams first: what slows them down, what they copy-paste, where they wait on tickets. Pick one or two pains that many teams share (often "create a new service with CI/CD and monitoring" or "get a database") and build the thinnest version that works, with one or two friendly teams as early users. Write it down as a golden path with docs. Measure the before and after (time to first deploy, tickets). Set an SLO and on-call for what you've built. Resist building a portal or a big abstraction until the paths underneath are solid.

   </details>

## Interview questions

1. What does a service mesh do, and what does it cost? `easy`

   <details>
   <summary>Answer</summary>

   It puts a proxy on every service-to-service call and configures them centrally to provide mTLS with workload identity, retries, timeouts, circuit breaking, traffic splitting and uniform telemetry, without application changes. The costs are CPU, memory and latency from the proxies, a control plane to operate and upgrade, new failure modes (certificate expiry, proxy lifecycle, config errors that affect every service at once), and the learning curve.

   </details>

2. Sidecar versus ambient (per-node) mesh: what are the trade-offs? `medium`

   <details>
   <summary>Answer</summary>

   Sidecars give per-pod isolation and full L7 features everywhere, but every pod pays the proxy's CPU and memory, upgrading the proxy means restarting pods, and startup and shutdown ordering needs care. Per-node models like Istio ambient run a shared L4 proxy on each node for mTLS and add L7 proxies only where needed, so overhead is much lower and proxy upgrades don't touch application pods. The shared proxy is a bigger blast radius: if it fails or is overloaded, all pods on that node are affected, and noisy neighbours share it.

   </details>

3. Users see intermittent 503s through the mesh. How do you work out whether the app or the mesh is responsible? `medium`

   <details>
   <summary>Answer</summary>

   Look at the response flags in the proxies' access logs on both sides. A 503 with `UH`, `UF`, `UO`, `URX` or `NR` was generated by the proxy, and the flag says why: no healthy endpoints, connection failure, circuit breaker, retries exhausted, no route. A 503 with no flag came from the application. Compare the client-side and server-side proxy logs for the same request (trace ID) to find which hop failed, then check `proxy-status` for stale configuration and the endpoints the proxy knows about.

   </details>

4. How is platform engineering different from SRE, and how do they work together? `easy`

   <details>
   <summary>Answer</summary>

   Platform engineering builds internal products (paved paths, self-service infrastructure, pipelines, portals) that make application teams productive; its customers are developers. SRE is responsible for the reliability of services in production, using SLOs, incident response and reducing toil. They meet in the platform: reliability practices built into the golden path (default SLOs and alerts, safe deploys, sane resource settings) reach every team, and the platform itself needs SRE practices because it's production for everyone who ships.

   </details>

5. How would you measure whether an internal platform is succeeding? `medium`

   <details>
   <summary>Answer</summary>

   Voluntary adoption of the golden paths, DORA metrics for teams on the platform compared with those off it, time from new service to first production deploy, developer satisfaction surveys, support ticket volume and themes, and the platform's own SLOs. Watch for vanity metrics like number of features shipped; a platform people use reluctantly or work around is failing even if it's feature-rich.

   </details>

6. Your mesh's control plane is down. What still works and what doesn't? `hard`

   <details>
   <summary>Answer</summary>

   Existing proxies keep their last-known configuration and certificates, so traffic between running pods generally keeps flowing. What breaks: new pods can't get configuration or a certificate, so scale-ups and deploys fail or come up without mesh connectivity; configuration changes don't propagate; and when existing workload certificates reach expiry they can't be renewed, so mTLS starts failing after their lifetime (often hours). That's why certificate lifetime and control plane availability are linked, and why the control plane needs its own SLO, multiple replicas and an alert well before certificates would expire.

   </details>

## Checkpoint: you can now

- Explain what a service mesh provides and compare sidecar, ambient and eBPF data planes.
- Diagnose mesh failures from Envoy response flags and proxy state.
- Argue for or against a mesh from specific requirements.
- Explain platform engineering, golden paths and platform as a product, and how to measure a platform.

**Next:** [security and supply chain](../4-staff/security-and-supply-chain.md) for mesh identity and certificate rotation at scale, or [team practices](team-practices.md).
