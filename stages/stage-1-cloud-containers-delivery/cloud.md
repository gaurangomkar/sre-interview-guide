# Cloud

Pick one: AWS, GCP or Azure. The concepts transfer. AWS shows up most in the interview reports in this repo (Mastercard, Visa, Workday); Azure if you're targeting Microsoft.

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
5. Do it all again in Terraform (see [IaC](iac.md)), then tear it down.

## Self-check questions

1. A VM in a private subnet can't reach the internet. What do you check?
2. Security group vs NACL?
3. Why use roles instead of access keys on a VM?
4. How would you make this app survive the loss of one availability zone?

## Links

- Free tiers: [AWS](https://aws.amazon.com/free/), [Google Cloud](https://cloud.google.com/free), [Azure](https://azure.microsoft.com/en-us/pricing/free-services).
- [AWS Well-Architected reliability pillar](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html).
