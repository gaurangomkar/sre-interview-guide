# Cloud services: AWS, Google Cloud and Azure side by side

Part of the [cloud track](../../tracks/cloud.md). **Prerequisites:** [cloud basics](../1-beginner/cloud-basics.md) and [networking](../1-beginner/networking.md). Cloud basics teaches the concepts on one provider. This page maps the services you'll actually operate across the three big providers, explains the parts that differ in ways that cause incidents (identity, networking, managed databases, limits), and gives you exercises to do on whichever provider your target employer uses.

**Time:** 12-16 hours, plus lab time on a free-tier account with a billing alert set.

## The equivalence table

Names from Google Cloud's own [comparison of AWS, Azure and Google Cloud services](https://cloud.google.com/docs/get-started/aws-azure-gcp-service-comparison), checked on 6 December 2026. "Equivalent" means "fills the same role", not "behaves identically"; the differences are where incidents come from.

| Category | AWS | Google Cloud | Azure |
|---|---|---|---|
| Virtual machines | EC2 | Compute Engine | Virtual Machines |
| VM autoscaling | EC2 Auto Scaling | Compute Engine autoscaler (managed instance groups) | Virtual Machine Scale Sets |
| Block storage | EBS | Hyperdisk / Persistent Disk | Managed Disks |
| Object storage | S3 | Cloud Storage | Blob Storage |
| File storage | EFS | Filestore | Azure Files |
| Managed Kubernetes | EKS | GKE | AKS |
| Container registry | ECR | Artifact Registry | Container Registry |
| Containers without servers | Fargate, App Runner | Cloud Run | Container Apps, Container Instances |
| Functions | Lambda | Cloud Run functions | Azure Functions |
| Virtual network | VPC | VPC | Virtual Network (VNet) |
| NAT | NAT Gateway | Cloud NAT | NAT Gateway |
| Load balancing | Elastic Load Balancing (ALB, NLB) | Cloud Load Balancing | Load Balancer, Application Gateway |
| DNS | Route 53 | Cloud DNS | Azure DNS |
| CDN | CloudFront | Cloud CDN | Front Door |
| Private access to services | PrivateLink | Private Service Connect | Private Link |
| Hub networking | Transit Gateway, Cloud WAN | Network Connectivity Center | Virtual WAN |
| Dedicated link to on-prem | Direct Connect | Cloud Interconnect | ExpressRoute |
| Site-to-site VPN | AWS VPN | Cloud VPN | VPN Gateway |
| WAF and DDoS | WAF, Shield | Cloud Armor | Web Application Firewall, DDoS Protection |
| Managed relational | RDS, Aurora | Cloud SQL, AlloyDB, Spanner | Azure Database for PostgreSQL/MySQL, Azure SQL Database |
| Key-value / document | DynamoDB, DocumentDB | Firestore, Bigtable | Cosmos DB |
| In-memory cache | ElastiCache | Memorystore | Azure Cache |
| Queues | SQS, SNS | Cloud Tasks, Pub/Sub | Service Bus, Queue Storage |
| Streaming | Kinesis Data Streams (also MSK for Kafka) | Pub/Sub | Event Hubs |
| Events | EventBridge | Eventarc | Event Grid |
| Identity and access | IAM | IAM | Microsoft Entra ID with Azure RBAC |
| Secrets | Secrets Manager, Parameter Store | Secret Manager | Key Vault |
| Keys | KMS, CloudHSM | Cloud KMS, Cloud HSM | Key Vault, Managed HSM |
| Metrics and alerts | CloudWatch | Cloud Monitoring | Azure Monitor |
| Logs | CloudWatch Logs | Cloud Logging | Azure Monitor Logs |
| Traces | Application Signals (X-Ray) | Cloud Trace | Application Insights |
| Audit log of API calls | CloudTrail | Cloud Audit Logs | Activity Log |
| Policy guardrails | AWS Config, Service Control Policies | Organization Policy Service | Azure Policy |
| Account hierarchy | Organizations (accounts, OUs) | Resource Manager (organisation, folders, projects) | Management groups, subscriptions, resource groups |
| Native IaC | CloudFormation | Infrastructure Manager (runs Terraform) | ARM templates, Bicep |
| Backup | AWS Backup | Backup and DR Service | Azure Backup |

Infrastructure Manager is Google's managed service for deploying Terraform configurations ([overview](https://cloud.google.com/infrastructure-manager/docs/overview)); Bicep is Azure's declarative language that compiles to ARM templates ([Bicep](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/overview)). Most SRE teams use Terraform or OpenTofu across all three anyway (see [IaC](iac.md)).

## Identity: the part that differs most

All three let you grant a principal a set of permissions on a scope. The models differ enough that people coming from one provider make mistakes on another.

**AWS IAM.** Policies are JSON documents of allowed or denied actions on resources. They attach to users, groups and roles (identity-based) or to resources such as S3 buckets and KMS keys (resource-based). Everything is denied by default, an allow grants, and an explicit deny in any applicable policy overrides any allow ([policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)). Workloads assume **roles** and get temporary credentials: EC2 through the instance metadata service (require IMDSv2, the session-based version, [instance metadata](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html)), EKS pods through IRSA or Pod Identity. Accounts are the strongest isolation boundary, and Service Control Policies at the organisation level cap what any identity in an account can do.

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:GetObject"],
    "Resource": "arn:aws:s3:::invoices-prod/*"
  }]
}
```

**Google Cloud IAM.** You grant **roles** (bundles of permissions) to **principals** (users, groups, service accounts) on a resource: organisation, folder, project or an individual resource. Grants inherit downwards, so a role on a folder applies to every project in it ([IAM overview](https://cloud.google.com/iam/docs/overview)). Workloads run as service accounts; GKE uses Workload Identity Federation to map Kubernetes service accounts to them. Avoid service account keys (JSON files); they're long-lived credentials.

**Azure.** Identities live in Microsoft Entra ID (formerly Azure AD). Azure RBAC grants a role definition to a security principal at a scope (management group, subscription, resource group or resource); a role assignment is those three things together ([Azure RBAC](https://learn.microsoft.com/en-us/azure/role-based-access-control/overview)). Workloads use **managed identities** instead of stored secrets.

What to carry between them:

- Workloads get short-lived credentials from the platform (roles, service accounts, managed identities), never long-lived keys in code or images.
- Grant at the narrowest scope that works; inheritance makes broad grants spread further than you expect.
- The audit log (CloudTrail, Cloud Audit Logs, Activity Log) answers "who changed this?". Know where it is before you need it.

## Networking differences that bite

- **VPC scope.** An AWS VPC and an Azure VNet are regional; subnets live in one AZ (AWS) or span the region (Azure). A Google Cloud VPC is global, and its subnets are regional. "Peer the two regions" is a real task on AWS and Azure and often unnecessary on Google Cloud.
- **Firewalls.** AWS has security groups (stateful, on interfaces) and NACLs (stateless, on subnets). Google Cloud uses VPC firewall rules and policies, targeted by network tags or service accounts. Azure uses network security groups on subnets or NICs. The [cloud basics self-check](../1-beginner/cloud-basics.md) covers security groups versus NACLs.
- **Egress to the internet** from private subnets goes through a NAT gateway. NAT has per-destination connection limits and charges per GB; a chatty service calling a public API through NAT is a classic surprise on both the bill and the error graph (port exhaustion).
- **Reaching managed services privately** (the database, the object store) without the internet: VPC endpoints and PrivateLink, Private Service Connect, Private Link. Without them, traffic to S3 from a private subnet goes through the NAT gateway and you pay for it.
- **Cross-zone and cross-region traffic is billed.** A service in zone A talking to a database in zone B all day costs money on AWS and Google Cloud.

## Managed databases and storage

- **Multi-AZ.** RDS Multi-AZ, Cloud SQL high availability and Azure's zone-redundant options keep a standby in another zone and fail over automatically. Connections drop during the switch, which can take from tens of seconds to minutes; measure it on yours with a forced failover. Apps need to reconnect and retry.
- **Read replicas** are asynchronous, so reads can be stale ([data stores](data-stores.md) explains why).
- **Backups and point-in-time recovery** are built in, but restores create a new instance with a new endpoint. Practise the restore, including pointing the app at it.
- **Object storage** is not a filesystem. S3 now gives strong read-after-write consistency for PUTs and DELETEs in all regions ([S3 overview](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html)), but there's no rename, listing large prefixes is slow, and request rates per prefix have limits. Turn on versioning for anything you can't recreate, and block public access at the account level.

## Regions, zones and quotas

- AWS says each region has at least three Availability Zones ([AZs](https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-availability-zones.html)). Spread across three zones so losing one leaves two-thirds of capacity, and size for that.
- **Quotas and limits** stop scale-ups during incidents more often than people expect: vCPUs per region, IPs per subnet, load balancers per account, API rate limits on the control plane. Check them before a launch, and know how to request increases (it can take days).
- **Control plane versus data plane.** Running instances keep serving when a provider's API is degraded, but you can't launch, scale or change anything. Recovery plans that depend on control-plane calls in the middle of a regional event are fragile. The [cloud internals page](../4-staff/cloud-and-multi-region.md) covers static stability.

## Cost as a reliability signal

The bill shows architecture problems early: NAT data processing charges point at traffic that should use private endpoints, cross-AZ charges at chatty placement, a spike in log ingestion at a debug flag left on. Set budgets and alerts per account or project, tag resources by team and service, and look at the bill monthly with the same curiosity as a dashboard.

## Exercises

Pick one provider. Use the free tier and set a billing alert first.

1. Using the table, name the three services you'd use on each provider for "containers behind a load balancer, with secrets, logs and metrics", and one difference you'd check before migrating between two of them.

   <details>
   <summary>Example answer</summary>

   AWS: EKS (or ECS/Fargate), an ALB, Secrets Manager, CloudWatch. Google Cloud: GKE (or Cloud Run), Cloud Load Balancing, Secret Manager, Cloud Monitoring and Logging. Azure: AKS (or Container Apps), Application Gateway, Key Vault, Azure Monitor. A difference to check: how workloads get credentials (IRSA or Pod Identity on EKS, Workload Identity Federation on GKE, managed identities with workload identity on AKS), because every service that reads a secret depends on it.

   </details>

2. Write an AWS IAM policy (or the equivalent role grant on your provider) that lets an app read objects under `invoices/` in one bucket and nothing else. How do you prove it can't read another bucket?

   <details>
   <summary>Solution</summary>

   The policy above with `"Resource": "arn:aws:s3:::BUCKET/invoices/*"`. Attach it to the app's role. Prove it from the instance: `aws s3 cp s3://BUCKET/invoices/a.pdf .` works, `aws s3 cp s3://OTHER/x .` and `aws s3 ls s3://BUCKET/` return AccessDenied (listing needs `s3:ListBucket` on the bucket itself, which you didn't grant). The IAM policy simulator or `aws iam simulate-principal-policy` checks it without touching data. On Google Cloud, grant `roles/storage.objectViewer` on the bucket with an IAM condition on the object name prefix.

   </details>

3. Build a VPC with public and private subnets in two zones, a NAT gateway, and a VM in a private subnet. Then make S3 (or Cloud Storage) reachable from the VM without going through NAT.

   <details>
   <summary>Solution</summary>

   On AWS: a gateway VPC endpoint for S3 added to the private subnets' route tables. Check with VPC flow logs or the NAT gateway's `BytesOutToDestination` metric that object downloads no longer go through NAT. On Google Cloud: turn on Private Google Access on the subnet. On Azure: a service endpoint or a private endpoint for the storage account.

   </details>

4. Your service's error rate spikes when calling a third-party API from private subnets, with errors like "connection reset" and timeouts, only at peak. The API's status page is green. What do you suspect?

   <details>
   <summary>Solution</summary>

   NAT gateway port exhaustion: a NAT gateway has a limited number of simultaneous connections to one destination IP and port, and at peak, without connection reuse, the service opens more than it allows. Check the NAT gateway's error and dropped-packet metrics (on AWS, `ErrorPortAllocation`). Fix with HTTP keep-alive and connection pooling in the client, more NAT IPs, or spreading across NAT gateways.

   </details>

5. Restore your managed database to a point 10 minutes ago, connect the app to it, and time the whole thing.

   <details>
   <summary>What to notice</summary>

   The restore creates a new instance with a new endpoint, so the app's configuration (or a DNS alias you control) has to change. The total time (restore plus config change plus app restart) is your real RTO for "someone dropped a table", and it's usually much longer than the database restore alone. Write the steps down as a runbook.

   </details>

6. An engineer wants to deploy into a new region for a launch next week. What do you check?

   <details>
   <summary>Solution</summary>

   Quotas in the new region (vCPUs, IPs, load balancers, managed database instances), service availability (not every service or instance type exists in every region), data residency rules, the latency to dependencies that stay in the old region, how secrets and images get there (replicated registries and secrets), DNS and certificates, and that monitoring and alerts cover the new region. Request quota increases now; they can take days.

   </details>

## Interview questions

1. Explain how an AWS IAM request is evaluated when an identity policy allows an action and a bucket policy denies it. `medium`

   <details>
   <summary>Answer</summary>

   It's denied. Evaluation starts from deny-by-default; an allow in an identity or resource policy can grant access, but an explicit deny in any applicable policy overrides every allow. Organisation SCPs and permissions boundaries can further restrict, never expand.

   </details>

2. How is a Google Cloud VPC different from an AWS VPC, and why does it matter? `medium`

   <details>
   <summary>Answer</summary>

   A Google Cloud VPC is a global resource with regional subnets, so instances in different regions on the same VPC can talk over internal IPs without peering. An AWS VPC is regional, with subnets per AZ; cross-region needs peering or Transit Gateway. It changes multi-region design, firewall rule scope and how you think about blast radius.

   </details>

3. Why prefer roles, service accounts or managed identities over access keys for workloads? `easy`

   <details>
   <summary>Answer</summary>

   They give short-lived credentials that the platform rotates automatically, with nothing stored on disk or in images to leak. Access keys are long-lived, get copied into repos, images and CI logs, and revoking one means finding every copy.

   </details>

4. A deployment script that worked yesterday fails today with "rate exceeded" from the cloud API. What happened and what do you change? `medium`

   <details>
   <summary>Answer</summary>

   The account hit a control-plane API rate limit, often because something else is calling the same API heavily (another team's automation, an autoscaler, a misbehaving controller) or the script grew. Check which principals are making the calls in the audit log. Change the script to retry with exponential backoff and jitter, batch calls, and cache describe results. Ask for a limit increase only after reducing waste.

   </details>

5. How would you make a service survive the loss of one zone on any of the three providers? `medium`

   <details>
   <summary>Answer</summary>

   Instances or pods spread over at least three zones behind a regional load balancer with health checks; enough headroom that two zones can carry full load; a managed database with a synchronous standby in another zone; no zonal single points (one NAT gateway, a single-zone cache, a disk that can't move); and a regular test of the failover. Make sure the recovery doesn't need control-plane calls that might be degraded during the same event.

   </details>

6. What surprises on a cloud bill point to reliability or design problems? `hard`

   <details>
   <summary>Answer</summary>

   Example answer: High NAT data processing means traffic to managed services is going through NAT instead of private endpoints, which is also a throughput limit and a single point. Cross-AZ transfer means chatty services aren't zone-aware, which also adds latency. Log ingestion spikes usually mean a debug level or an error loop. Idle load balancers and unattached disks mean cleanup isn't automated, so nobody knows what's in use. Rising API request charges can be a retry loop. Each one is worth an alert, not just a finance review.

   </details>

## Checkpoint: you can now

- translate an architecture between AWS, Google Cloud and Azure using the right service names
- explain how identity works on each provider and give workloads credentials without keys
- explain the networking differences that matter: VPC scope, firewalls, NAT, private endpoints and transfer costs
- operate managed databases and object storage with backups and restores you've tested
- plan for quotas, zones and control-plane dependencies, and read the bill as a reliability signal

**Next:** [IaC](iac.md) to build all of this from code, then [cloud internals and multi-region](../4-staff/cloud-and-multi-region.md) at staff depth.
