# Cloud basics

Part of the [cloud track](../../tracks/cloud.md). When you've done this page, [cloud services](../2-intermediate/cloud-services.md) maps everything here across AWS, Google Cloud and Azure.

Pick one: AWS, GCP or Azure. The concepts transfer. In the beginner tier, aim to build and explain a small network, a VM and an IAM role by hand; peering, transit routing and managed Kubernetes can wait for the intermediate tier. AWS shows up most in the interview reports in this repo (Mastercard, Visa, Workday); Azure if you're targeting Microsoft.

## What to understand

- **Networking:** VPC/VNet, subnets (public vs private), route tables, internet gateway, NAT gateway, security groups vs network ACLs, peering and transit gateways, private endpoints. Workday Dublin asked about peering two VPCs in different regions and transit routing ([Jointaro, 2023](https://www.jointaro.com/interviews/companies/workday/experiences/senior-site-reliability-engineer-dublin-dublin-may-1-2023-declined-offer-neutral-bd238833/)).
- **IAM:** users vs roles, policies, least privilege, instance/workload identity instead of long-lived keys.
- **Compute:** VMs, autoscaling groups, managed Kubernetes (EKS/GKE/AKS), serverless at a basic level.
- **Storage:** block vs object vs file. Durability vs availability. Lifecycle rules.
- **Managed databases:** replicas, failover, backups and point-in-time restore. Test your restores.
- **Load balancers:** L4 vs L7, health checks, cross-zone.
- **Regions and zones:** what fails together. Multi-AZ is the default for anything that matters; multi-region is a cost and complexity decision.
- **Cost:** the bill is a reliability signal. NAT gateway data charges and cross-AZ traffic surprise people.

## Labs

1. Free tier account. Set a billing alert first.
2. Build a VPC with public and private subnets, a NAT gateway, a bastion or SSM access, and a VM in the private subnet running your app behind a load balancer.
3. Add a managed Postgres in the private subnet. Restore it from a snapshot to a new instance.
4. Give the VM a role to read one S3 bucket (or GCS bucket) and nothing else. Prove it can't read another.
5. Do it all again in Terraform (see [IaC](../2-intermediate/iac.md)), then tear it down.

## Self-check questions

1. A VM in a private subnet can't reach the internet. What do you check? `easy`

   <details>
   <summary>Answer</summary>

   In order: the subnet's route table has `0.0.0.0/0` pointing at a NAT gateway (not an internet gateway, which only works for public subnets); the NAT gateway lives in a public subnet whose route table points at an internet gateway; security group egress rules allow it; NACLs allow outbound and the return traffic on ephemeral ports; DNS resolution works in the VPC. Then test from the VM: `curl -v https://example.com` and `dig example.com`.

   </details>

2. Security group vs NACL? `easy`

   <details>
   <summary>Answer</summary>

   (AWS terms.) A security group attaches to an instance or interface, is stateful (return traffic is allowed automatically), and only has allow rules. A NACL attaches to a subnet, is stateless (you must allow return traffic on ephemeral ports explicitly), has allow and deny rules, and is evaluated in rule-number order. Most teams use security groups for almost everything and leave NACLs at the defaults.

   </details>

3. Why use roles instead of access keys on a VM? `easy`

   <details>
   <summary>Answer</summary>

   A role gives the VM short-lived credentials from the metadata service that rotate automatically, and there's nothing on disk to leak or forget to rotate. Access keys are long-lived; they end up in images, repos and logs, and revoking one means finding everywhere it was copied. Roles also make it clear which workload has which permissions.

   </details>

4. How would you make this app survive the loss of one availability zone? `easy`

   <details>
   <summary>Answer</summary>

   Run at least two (better three) instances spread across AZs behind a load balancer that spans them, with health checks. Use a managed database with a synchronous standby in another AZ (multi-AZ). Keep enough headroom that the remaining AZs can carry full load (N+1 by zone). Don't keep state on local disks, and check that dependencies like NAT gateways aren't single-AZ. Then test it by actually taking an AZ's instances away.

   </details>

## Links

- Free tiers: [AWS](https://aws.amazon.com/free/), [Google Cloud](https://cloud.google.com/free), [Azure](https://azure.microsoft.com/en-us/pricing/free-services).
- [AWS Well-Architected reliability pillar](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html).
