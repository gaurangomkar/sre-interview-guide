# Cloud track: zero to staff

From your first virtual network to designing multi-region systems that survive a provider's regional failure. The track works on AWS, Google Cloud or Azure; pick the provider your target employer uses and use the [equivalence table](../path/2-intermediate/cloud-services.md#the-equivalence-table) to translate.

**Total time:** roughly 2-3 months part-time from zero networking knowledge; 3-4 weeks for steps 4-8 if you already run production on a cloud.
**You need:** a free-tier account with a billing alert set before anything else, and later Terraform or OpenTofu.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Networking](../path/1-beginner/networking.md) | 1 | 10-15 h |
| 2 | [Cloud basics](../path/1-beginner/cloud-basics.md) | 1 | 10-15 h |
| 3 | [Cloud services: AWS, Google Cloud and Azure side by side](../path/2-intermediate/cloud-services.md) | 2 | 12-16 h |
| 4 | [Infrastructure as code](../path/2-intermediate/iac.md) | 2 | 10-15 h |
| 5 | [Kubernetes operations](../path/2-intermediate/kubernetes-ops.md) on a managed cluster | 2 | see that page |
| 6 | [Cloud internals and multi-region](../path/4-staff/cloud-and-multi-region.md) | 4 | 15-20 h |
| 7 | [IaC at scale](../path/4-staff/iac-at-scale.md) and [security and supply chain](../path/4-staff/security-and-supply-chain.md) (identity, secrets, workload identity) | 4 | 15-20 h |
| 8 | [Capacity planning math](../path/4-staff/capacity-planning-math.md) and [NALSD walkthroughs](../interview/nalsd-walkthroughs.md) | 4 | 10-15 h |

## Step by step

### 1. Networking

- **Prerequisites:** the [Linux track](linux.md) steps 1-5.
- **You'll learn:** IP addressing and CIDR, routing, DNS, TCP and TLS, HTTP, load balancing basics.
- **Checkpoint:** you can split a /16 into subnets for three zones with public and private ranges, and explain what happens when you type a URL.

### 2. Cloud basics

- **Prerequisites:** step 1.
- **You'll learn:** VPCs, subnets, route tables, internet and NAT gateways, security groups and NACLs, IAM roles, storage types, managed databases, load balancers, regions and zones, cost.
- **Checkpoint:** the page's four self-check questions, and lab 2 built by hand in the console.

### 3. Cloud services side by side

- **Prerequisites:** step 2.
- **You'll learn:** the service map across the three providers, identity models, networking differences, managed database and storage behaviour, quotas, control versus data plane, the bill as a signal.
- **Checkpoint:** the page's six exercises on your chosen provider.

### 4. Infrastructure as code

- **Prerequisites:** step 3.
- **You'll learn:** Terraform state, locking, modules, plan in CI, drift; Ansible for configuration.
- **Checkpoint:** rebuild step 2's lab from Terraform, destroy it and rebuild it again with no manual steps.

### 5. Managed Kubernetes

- **Prerequisites:** step 4 and the [Kubernetes track](kubernetes.md) to step 3.
- **You'll learn:** how EKS, GKE or AKS wire cluster identity to cloud IAM, load balancers to Services, and disks to PVCs.
- **Checkpoint:** a pod reads from a bucket using workload identity, with no keys anywhere.

### 6. Cloud internals and multi-region

- **Prerequisites:** steps 3-5.
- **You'll learn:** how regions, zones and cells are built; control plane versus data plane; static stability; global services; DNS and anycast failover; multi-region patterns; real provider outages.
- **Checkpoint:** you can audit a failover runbook for control-plane calls and explain the AWS October 2025 DynamoDB outage's lessons.

### 7. IaC at scale and cloud security

- **Prerequisites:** step 6.
- **You'll learn:** splitting state, policy as code, GitOps, drift; least privilege, workload identity, secrets, audit logs.
- **Checkpoint:** you can design account or project structure and IAM guardrails for 50 teams.

### 8. Capacity and design

- **Prerequisites:** steps 6-7.
- **You'll practise:** sizing a multi-zone, multi-region design with numbers, including headroom for losing a zone.
- **Checkpoint:** a 45-minute mock design with a cost estimate and a failure-mode walk-through.

## You've finished the track when

- You can build a production-shaped network, compute and database stack from code on one provider and explain its equivalent on the other two.
- You can explain how identity, networking and quotas differ across providers, and where each has caused outages.
- You can design for zone and region failure without depending on the control plane during the event.
