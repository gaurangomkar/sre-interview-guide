# Cloud internals and multi-region design

Every cloud outage post-mortem tells the same story in a different accent: something shared turned out to be more shared than people thought. A staff SRE is expected to know where the real failure boundaries are in the cloud they run on, which dependencies quietly cross those boundaries, and what a multi-region design really costs. This page uses AWS for most examples because it publishes detailed fault-isolation guidance and long post-incident summaries. The same questions apply on Google Cloud and Azure.

## How it works underneath

### Regions, zones and what "isolated" means

- An AWS **Availability Zone** is one or more data centres with separate power, cooling and networking. AWS says zones in a Region are "meaningfully distant from each other, up to 60 miles (about 100 km)", but close enough for synchronous replication with single-digit millisecond latency, and that generators and cooling aren't shared across zones ([AWS Fault Isolation Boundaries: Availability Zones](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html)).
- Azure describes an availability zone as "a logical grouping of one or more physically separate datacenters within a region", usually within 100 km of each other ([Azure availability zones](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)). Google Cloud says spreading across zones in a region reduces the risk of one infrastructure outage hitting everything, and spreading across regions gives "an even higher degree of failure independence" ([Google Cloud regions and zones](https://cloud.google.com/compute/docs/regions-zones)).
- **Zone names are per account.** On AWS, `us-east-1a` in your account may not be the same physical zone as `us-east-1a` in another account; the **AZ ID** (for example `use1-az1`) is the same for everyone ([AZ IDs](https://docs.aws.amazon.com/ram/latest/userguide/working-with-az-ids.html)). When a provider says one zone is impaired, or when you coordinate with a vendor, use AZ IDs.
- A zone is a fault boundary for physical events. It is not a boundary for software: regional services (the regional control planes, regional endpoints such as DynamoDB's) span all zones in a Region, so a bad deploy or a regional dependency failing hits every zone at once. That's why multi-AZ protects against a power cut but not against most of the big public outages.

### Control planes and data planes

- AWS separates most services into a **control plane** (the APIs that create, read, update, delete and list resources) and a **data plane** (what the resource does once it exists: an instance running, S3 serving objects, Route 53 answering DNS queries). AWS states that data planes are "intentionally simpler than control planes, resulting in fewer dependencies", so a dependency on a data plane is likely to be more available than a dependency on a control plane ([control planes and data planes](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/control-planes-and-data-planes.html)).
- The design rule that follows: **don't put control-plane calls on your recovery path.** If failover needs launching instances, creating DNS records or changing IAM, it depends on the parts that are most likely to be impaired during a large event.
- **Static stability** is the practical form of that rule: keep working, without making changes, when a dependency fails. The AWS example is pre-provisioning. With three zones, losing one costs a third of capacity; waiting for Auto Scaling to replace it depends on the EC2 control plane, so you run enough spare capacity in the other two zones up front ([static stability](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/static-stability.html)). In practice: run at about 150% of the needed capacity across three zones, or accept degradation.

### Global services have a home region

- Some AWS services are global in scope, but their control plane lives in one Region while their data plane is distributed. AWS warns that using a global service's control plane in runtime operations or recovery workflows "can introduce single points of failure" ([global services](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/global-services.html)).
- The whitepaper's table, for the main `aws` partition: IAM, Organizations, Route 53, CloudFront, ACM for CloudFront and Shield Advanced have their control plane in `us-east-1`; Application Recovery Controller and Global Accelerator have theirs in `us-west-2`. So "we're multi-region" can still mean "our failover needs a Route 53 record change, which needs us-east-1".
- The fix is to pre-create everything the failover needs and flip it through data-plane operations: Route 53 health checks evaluated by the Route 53 data plane, or ARC routing controls, rather than editing records during the incident.

### DNS failover and global load balancing

- **Route 53 health checks** run from checkers in several locations, at a 10- or 30-second interval, and an endpoint is unhealthy after it fails a chosen number of consecutive checks. Route 53 then aggregates across checkers: if more than 18% report healthy, the endpoint is healthy ([how Route 53 determines health](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/dns-failover-determining-health-of-endpoints.html)). The low threshold is deliberate; it stops a problem in one checker region from failing your endpoint.
- **TTL is a floor on failover time, not a guarantee.** After the record changes, resolvers keep the old answer until its TTL runs out, and some clients cache longer than the TTL (JVMs with their own DNS cache, connection pools that never re-resolve, long-lived HTTP/2 and gRPC connections). Measure real failover time end to end from client fleets, don't compute it from the TTL.
- **ARC routing controls** are on/off switches attached to health checks. Each ARC cluster "is a data plane of endpoints in five AWS Regions" ([routing control](https://docs.aws.amazon.com/r53recovery/latest/dg/routing-control.html)), and you change a routing control through those cluster endpoints, not the ARC control plane, so the switch still works when one Region is impaired. Safety rules can stop you turning off every cell at once.
- **Anycast front doors** avoid DNS caching altogether. AWS Global Accelerator gives you static IPs "anycast from the AWS edge network" ([Global Accelerator](https://docs.aws.amazon.com/global-accelerator/latest/dg/what-is-global-accelerator.html)); Google Cloud's external Application Load Balancer serves backends in many regions behind a single external IP ([Application Load Balancer](https://cloud.google.com/load-balancing/docs/https)). Failover happens at the edge by shifting traffic to healthy backends, in seconds, without clients re-resolving. The trade-off: the front door itself is a shared dependency, and its config changes are now global changes.
- Health checks must test what matters. A health check that returns 200 from a process whose database is unreachable keeps sending traffic to a dead region; one that checks every dependency fails all regions together when a shared dependency blips. Check the local stack deeply, and treat shared dependencies separately.

### Multi-region patterns and their costs

- AWS's disaster recovery whitepaper describes four strategies from cheapest to most expensive: **backup and restore**, **pilot light**, **warm standby** and **multi-site active/active** ([DR options in the cloud](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html)). The first three are active/passive: one Region serves traffic, the other waits.
- **Active/passive** is simpler for data (one writer) but the standby region rots unless you exercise it. The failover path is the least-tested code you own. Run real traffic through it regularly, or at least run game days.
- **Active/active** needs an answer for every piece of state: which region owns writes for a given key (home region per user or tenant), how conflicts resolve if both write, and what happens to in-flight work when a region disappears. Replication across regions is asynchronous at any useful latency, so a regional failure loses the replication lag's worth of writes unless you accept cross-region latency on every commit.
- **Capacity**: each surviving region must absorb the failed region's traffic. Two regions at 50% each, three at 67%. Account for warm-up: caches empty, connection pools cold, autoscaling lagging, and the provider's capacity in the target region under pressure from every other customer failing over at the same time.
- **Cost** is real: duplicated infrastructure, cross-region data transfer, and engineering time on every feature to keep it region-aware. Many services are better served by excellent multi-AZ design and a tested, slower regional recovery. Decide per service tier, from the business impact of a regional outage.

### Cells and blast radius

- **Cell-based architecture** splits a service into independent copies (cells), each serving a fixed slice of customers, with a thin routing layer in front. A bad deploy, a poison request or a noisy customer takes out one cell, not the service. Deploy cell by cell, as in [progressive delivery](progressive-delivery.md).
- The routing layer must be the simplest part of the system, with minimal dependencies and a static mapping it can serve from memory, or it becomes the new single point of failure.
- **Shuffle sharding** gives each customer a random combination of a few workers out of many, so two customers rarely share all of theirs and one bad customer can't take out everyone (see the [Amazon Builders' Library](https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/)).

## Debug commands and what to look for

```bash
# zone names vs AZ IDs in this account; compare IDs, not names
aws ec2 describe-availability-zones --region us-east-1 \
  --query 'AvailabilityZones[].[ZoneName,ZoneId,State]' --output table

# spread of nodes and pods across zones (look for one zone carrying most of the load)
kubectl get nodes -L topology.kubernetes.io/zone
kubectl get pods -o wide -A | awk '{print $8}' | sort | uniq -c   # then map node -> zone

# what TTL are clients really seeing? run from inside a client network, not your laptop
dig +noall +answer api.example.com
dig +trace api.example.com          # which nameservers answer, and is delegation sane?

# Route 53 health check as seen by each checker region
aws route53 get-health-check-status --health-check-id <id>

# ARC routing control state, read from a cluster data plane endpoint (works if a Region is down)
aws route53-recovery-cluster get-routing-control-state \
  --routing-control-arn <arn> --endpoint-url <cluster-endpoint> --region <endpoint-region>

# end-to-end timing from a client: DNS, connect, TLS, first byte
curl -so /dev/null -w 'dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer}\n' https://api.example.com/healthz
```

What to look for:

- Different `ZoneId` lists between accounts that are supposed to be "in the same zones".
- Clients still connecting to the old region minutes after a DNS change: long-lived connections or client-side DNS caches, not the TTL.
- A health check that is green while users fail, because it checks the process and not the path users take.
- Pod spread that looks even by count but not by traffic (one zone holding the hot shards, or all replicas of one StatefulSet in two zones).
- Runbook steps that call `create-*`, `run-instances`, `change-resource-record-sets` or IAM APIs during failover: those are control-plane dependencies.

## Real outages and what they teach

- **AWS S3, us-east-1, 28 February 2017.** While debugging the S3 billing system, an engineer ran a command to remove a small number of servers; "one of the inputs to the command was entered incorrectly and a larger set of servers was removed than intended", including servers for the index and placement subsystems that every S3 request in the Region needed. The Service Health Dashboard couldn't be updated at first because its admin console depended on S3 ([AWS summary](https://aws.amazon.com/message/41926/)). Lessons: tools that remove capacity need rate limits and minimum-capacity checks, and your status page can't depend on the thing it reports on.
- **AWS Kinesis, us-east-1, 25 November 2020.** Adding capacity to the Kinesis front-end fleet made every server exceed "the maximum number of threads allowed by an operating system configuration", because each front-end server created a thread for every other server in the fleet. Shard-map construction failed and the front end couldn't route requests. Cognito, CloudWatch and others that depended on Kinesis were affected, and AWS couldn't update the Service Health Dashboard because the posting tool used Cognito ([AWS summary](https://aws.amazon.com/message/11201/)). Lessons: per-peer resources make fleet size a hidden limit (see [capacity planning](capacity-planning-math.md)); know your transitive dependencies, including those of your incident tooling.
- **AWS us-east-1, 7 December 2021.** An automated capacity-scaling activity "triggered an unexpected behavior from a large number of clients inside the internal network", and the surge of connections and retries overwhelmed the devices between AWS's internal network and the main network. The congestion also cut off real-time monitoring data, so operators worked from logs ([AWS summary](https://aws.amazon.com/message/12721/)). Lessons: retry storms (see the [retry storm lab](../../labs/11-retry-storm/README.md)), and monitoring that shares fate with what it monitors.
- **AWS DynamoDB, us-east-1, 19-20 October 2025.** A "latent race condition in the DynamoDB DNS management system" left an empty DNS record for `dynamodb.us-east-1.amazonaws.com`. A delayed DNS Enactor applied an old plan over a newer one after its freshness check had gone stale, and another Enactor's clean-up then deleted that old plan, removing all IP addresses for the endpoint. EC2's droplet management system, which depends on DynamoDB, then entered "a state of congestive collapse" while recovering leases; engineers throttled incoming work and restarted hosts. NLB health check failures followed. The event ran from 11:48 PM PDT on 19 October to 2:20 PM PDT on 20 October ([AWS summary](https://aws.amazon.com/message/101925/)). Lessons: check-then-act races in automation (a [fencing token](distributed-systems-at-scale.md) or compare-and-swap on the plan generation would prevent it), DNS as a single point of failure, and recovery paths that need their own backpressure.
- **Google Cloud, 12 June 2025.** A global policy data change hit a code path with no error handling or feature flag, and restarts during recovery overloaded Spanner. Covered in [progressive delivery](progressive-delivery.md) ([Google Cloud incident report](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW)). Lesson: data and config replicated globally in seconds skip all of your regional isolation.

The common thread: none of these was a data centre burning down. They were software, automation and hidden dependencies crossing boundaries. Zone and region design protects you from physical failure; cells, staged rollout, static stability and dependency hygiene protect you from the rest.

## Failure scenarios

1. **Failover depends on the control plane.** The runbook says "scale up the standby region's ASG and update the DNS record". During a large event, the EC2 and Route 53 control planes are slow or failing. Fix: warm standby with enough capacity already running, and failover through health checks or ARC routing controls prepared in advance.
2. **DNS failover takes 40 minutes, not 60 seconds.** The record TTL is 60 s, but the Java services cache DNS, the mobile app keeps HTTP/2 connections for hours, and a partner's resolver ignores TTLs. Fix: measure failover time from real clients in a drill; set client DNS caches and connection max-age deliberately; use an anycast front door for user traffic.
3. **"Multi-AZ" that isn't.** All replicas of a quorum system landed in two zones because one zone was out of the instance type at launch. Losing either zone loses quorum. Fix: topology spread with `whenUnsatisfiable: DoNotSchedule` for quorum workloads, capacity reservations, and an alert on spread.
4. **The surviving region can't take the load.** The passive region was sized at 30% "because we'd scale up". Every other customer is scaling up in the same region at the same time. Fix: capacity reservations or pre-provisioning for the critical tier, and load shedding so the survivor serves some traffic well rather than all traffic badly.
5. **Split brain across regions.** A network partition between regions makes each side think the other is down; both accept writes for the same users. Fix: a single write owner per key (home region), promotion that requires an external arbiter or a human, and a fenced, documented path to reconcile.
6. **Shared global dependency.** Two regions, fully independent, except both read feature flags from one SaaS endpoint, authenticate through one identity provider, and pull images from one registry region. Fix: a dependency inventory per service with the region each dependency lives in; cache or replicate what's needed at runtime; fail static if a global dependency is down.
7. **Cross-AZ bill shock and latency.** A chatty service calls a cache in another zone on every request; transfer costs and p99 latency both rise. Fix: zone-aware routing (topology-aware routing in Kubernetes, zonal endpoints), measured before and after; keep fallback across zones for failure.
8. **Health check flaps take down a region.** A deep health check includes a shared database; a 20-second blip marks every region unhealthy at once and DNS fails everything over to nowhere. Fix: health checks that test the local stack; defined behaviour when all targets are unhealthy (know what your DNS provider and load balancer do in that case, and test it); alarms on the health check itself.

## Interview questions

1. What does an Availability Zone protect you from, and what doesn't it protect you from? `hard`

   <details>
   <summary>Answer</summary>

   It protects against physical and facility failures: power, cooling, a fibre cut, a fire, a flood in one data centre or campus. AWS separates zones by a meaningful distance and doesn't share generators or cooling across them. It doesn't protect against anything regional or global: a regional control plane failing, a regional service endpoint (like the DynamoDB endpoint in October 2025), a bad deploy rolled out to every zone at once, a global config change, or your own bugs. Most large public outages were software or automation, not facilities. So multi-AZ is the baseline for every production service, and the next layer is limiting software blast radius: staged rollout by zone and cell, and static stability.

   </details>

2. Explain control plane vs data plane, and why it matters for your failover design. `hard`

   <details>
   <summary>Answer</summary>

   The control plane is the API that creates and changes resources; the data plane is the resource doing its job. Data planes have fewer dependencies and are designed to keep running when the control plane is impaired; instances keep running when you can't launch new ones, DNS keeps answering when you can't edit records. So failover must only need data-plane operations: capacity already running, records and health checks already created, routing switched by health checks or by ARC routing controls whose cluster endpoints are spread across five Regions. Some global services have their control plane in a single Region (IAM, Route 53 and CloudFront in us-east-1), so a recovery step that edits them depends on that Region. I'd audit the runbook for any create, update or delete call and remove it.

   </details>

3. What is static stability? Give an example of designing for it. `hard`

   <details>
   <summary>Answer</summary>

   Static stability means a system keeps working in its current state when a dependency fails, without needing to make changes to recover. Example: a service across three zones that needs 600 cores at peak runs 300 per zone (900 total), so losing a zone leaves 600 without launching anything. The cost is 50% extra capacity. Another example: services cache their configuration and credentials locally and keep using the last good values if the config service or the identity provider is unreachable, instead of failing closed. The test: unplug the dependency in a game day and see if anything changes for users.

   </details>

4. Your DNS-based failover is configured with a 60-second TTL. Leadership asks how long a regional failover takes. What do you tell them? `hard`

   <details>
   <summary>Answer</summary>

   That I don't know until we measure it, and 60 seconds is a lower bound for the DNS part. Total time is detection (health check interval times failure threshold, say 3 × 30 s), plus Route 53 propagating the change, plus resolver caches up to the TTL, plus client behaviour: language runtimes that cache DNS themselves, connection pools and long-lived HTTP/2 or gRPC connections that never re-resolve, and resolvers that stretch TTLs. Then the new region has to warm caches and scale. I'd run a drill, measure the traffic shift from client-side metrics, and fix the long tail: connection max-age, client DNS cache settings, or an anycast front door for user traffic so DNS isn't on the path.

   </details>

5. Active/passive or active/active for a payments service? Walk through the trade-offs. `hard`

   <details>
   <summary>Answer</summary>

   Payments need correctness first: no double charges, no lost authorisations. Active/active means two regions taking writes, so I'd need a single owner per key (for example per merchant or account, with a home region), idempotency keys on every request so retries across regions are safe, and a plan for what happens to writes in flight when a region dies. Active/passive keeps one writer and is easier to reason about, but the failover is rarely exercised and RPO equals cross-region replication lag unless we pay for synchronous commits across regions. A common answer is: active/active for the stateless and read paths, home-region ownership for writes, idempotency everywhere, and a human decision for promoting the write side, drilled quarterly. The cost of both regions sized for full load has to be accepted as the price of the RTO.

   </details>

6. Walk me through the AWS October 2025 DynamoDB outage and what you take from it as a platform engineer. `hard`

   <details>
   <summary>Answer</summary>

   Based on AWS's summary: DynamoDB's DNS management has a Planner that writes versioned plans and several Enactors that apply them. One Enactor was badly delayed; meanwhile another applied a newer plan and ran clean-up. The delayed one then applied its old plan, because the "is this newer?" check it made at the start was stale, and the clean-up deleted that old plan, leaving the regional endpoint's DNS record empty. Automation didn't repair it. Then EC2's droplet manager, which depends on DynamoDB, fell into congestive collapse recovering leases, and NLB health checks failed. My takeaways: check-then-act across a long delay is a race, so use compare-and-swap or fencing tokens on the generation at write time; DNS records for critical endpoints need guards against empty or drastically smaller answers; recovery paths need their own throttling; and dependency chains between internal services turn one failure into three.

   </details>

7. How would you find out which of your "multi-region" services actually depend on a single region? `hard`

   <details>
   <summary>Answer</summary>

   Build a dependency inventory and test it. Static analysis: endpoints and ARNs in config (anything with a fixed Region), IAM and STS endpoints, image registries, secrets stores, feature flag and auth SaaS endpoints, CI/CD. Runtime: VPC flow logs or service mesh telemetry to see which regions each service actually talks to, and DNS query logs. Then test: block one region's endpoints for a service in a game day (security groups, network policy or fault injection) and see what breaks. The output is a table of service, dependency, region and failure behaviour (fails closed, fails static, degrades). The usual surprises are identity, global control planes, a single-region S3 bucket for config, and the incident tooling itself.

   </details>

8. What's a cell-based architecture and when is it worth it? `hard`

   <details>
   <summary>Answer</summary>

   You split the service into several independent full stacks, each serving a fixed subset of customers, with a thin router that maps customer to cell. A failure, bad deploy or poison workload hits one cell's customers instead of all of them, and deploys go cell by cell. It's worth it when the service is critical, multi-tenant and big enough that a full outage is unacceptable but cells can be reasonably sized. Costs: more stacks to operate, uneven load between cells, migrating customers between cells, and the router becoming critical, so it must be simple, mostly static and have few dependencies. It doesn't help with problems shared by all cells, like a global config push, unless config also rolls out per cell.

   </details>

9. Your health checks are deep: they check the database, cache and two downstream APIs. Is that good? `hard`

   <details>
   <summary>Answer</summary>

   It depends what the health check controls. For taking one instance out of a load balancer, deep checks that include shared dependencies are dangerous: when the shared database blips, every instance fails at once and the load balancer has nothing to send traffic to. For regional DNS failover, a check that includes a dependency shared across regions fails every region together. So: liveness checks test only the process; instance readiness checks test local dependencies the instance can fix by moving traffic; regional failover checks test the region's own stack, ideally with a synthetic user transaction. Then make sure all-unhealthy has defined behaviour (fail open or a static error page) and alarm on health check state itself.

   </details>

10. How do you size capacity for a region to survive another region's failure? `hard`

    <details>
    <summary>Answer</summary>

    Start with N regions sharing load: each must handle its own plus its share of a failed region's, so with two regions each runs at most 50% of the combined peak, with three at about 67%. Then add headroom for failover conditions: cold caches (higher backend load for a while), retry traffic from clients that saw errors, and autoscaling lag. Don't count on launching capacity during the event; the target region will be busy with every other customer doing the same thing and control planes may be impaired. Use capacity reservations for the tier that must fail over, and load shedding with priorities so non-critical traffic is rejected first. Validate with a drill that moves real traffic, and track the cost so the business can choose per service.

    </details>

11. What is the difference between AZ names and AZ IDs, and when has it bitten someone? `hard`

    <details>
    <summary>Answer</summary>

    Zone names like `us-east-1a` are mapped per account, so the same name can be different physical zones in different accounts; AZ IDs like `use1-az1` are consistent. It bites when several accounts are meant to share zone layout: a shared VPC or a service in one account talking to a database in another "in the same zone" that's actually cross-zone, paying transfer costs and latency, or worse, a team that thinks they're spread across three zones when the other account's resources make it two. It also matters during an incident when AWS reports one zone ID as impaired and you need to know which of your subnets that is. I'd use AZ IDs in tooling and dashboards.

    </details>

12. A global configuration change took down all your regions at once. How do you redesign the delivery? `hard`

    <details>
    <summary>Answer</summary>

    Treat config like code: version it, validate it by loading it in the real consumer in a test harness, and roll it out in stages by region and cell with bake time and automatic rollback on health signals. Make consumers keep the last known good config and refuse a new one that fails validation or makes them crash (fail static). Give urgent changes a fast path that still goes through one canary region first. Guard against bad data, not just bad code: limits on how much a single change can alter (empty or much smaller sets are suspicious). Google Cloud's June 2025 incident and Cloudflare's July 2019 outage were both global data or config pushes that skipped the staged path.

    </details>

13. How do you test a regional failover without causing the outage you're trying to prevent? `hard`

    <details>
    <summary>Answer</summary>

    In steps. Start with tabletop exercises on the runbook to find control-plane calls and missing permissions. Then fail over a small slice of real traffic (a cell, an internal tenant, a percentage via weighted records or the front door) and measure. Then a full drill in a low-traffic window, announced, with abort criteria and a rollback that's been tested. Use the data-plane mechanisms you'd use in a real event, not a special test path. Measure detection, decision time, traffic shift time from client metrics, error rate during the shift, and time to full capacity. Once it's routine, do it unannounced to the service teams but known to incident command. A failover you've never run is a hope, not a plan.

    </details>

14. What should a multi-region status page and incident communication setup look like? `hard`

    <details>
    <summary>Answer</summary>

    It must not share fate with production. AWS couldn't update its own dashboard in 2017 (it depended on S3) or in 2020 (the tool used Cognito). So host it with a different provider or at least a different region and identity system, keep credentials for it in the break-glass path, and have a fallback channel (a social account, an email list) that's pre-approved. Incident chat, paging and runbooks should also survive the loss of the main region and the main identity provider. Test it in game days by posting from the backup path. See [incident leadership](incident-leadership.md) for the communication side.

    </details>

## Links

- AWS whitepapers: [Fault Isolation Boundaries](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html) ([control and data planes](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/control-planes-and-data-planes.html), [static stability](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/static-stability.html), [global services](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/global-services.html)), [disaster recovery options](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html)
- [Route 53 health checks](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/dns-failover-determining-health-of-endpoints.html), [ARC routing control](https://docs.aws.amazon.com/r53recovery/latest/dg/routing-control.html), [Global Accelerator](https://docs.aws.amazon.com/global-accelerator/latest/dg/what-is-global-accelerator.html), [shuffle sharding](https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/)
- [Google Cloud regions and zones](https://cloud.google.com/compute/docs/regions-zones), [Azure availability zones](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)
- Post-incident summaries: [AWS S3 2017](https://aws.amazon.com/message/41926/), [AWS Kinesis 2020](https://aws.amazon.com/message/11201/), [AWS us-east-1 2021](https://aws.amazon.com/message/12721/), [AWS DynamoDB 2025](https://aws.amazon.com/message/101925/), [Google Cloud 2025](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW)
