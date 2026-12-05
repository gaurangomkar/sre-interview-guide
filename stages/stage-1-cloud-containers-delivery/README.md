# Stage 1: Cloud, containers, Kubernetes, IaC, CI/CD

Now the tools. Because you did Stage 0, most of this is Linux and networking with a new interface: a container is a process with namespaces and cgroups, a Kubernetes Service is iptables/IPVS rules and DNS, a "pod can't reach the database" is a routing or DNS problem.

**Time:** about 10 weeks part-time.

## Goals

- Use one cloud's compute, networking, IAM, storage and a managed database.
- Explain images, layers, namespaces, cgroups and resource limits.
- Deploy to Kubernetes and debug CrashLoopBackOff, a broken Service and a broken Ingress.
- Manage infrastructure with Terraform and understand state and drift.
- Build a pipeline that tests, deploys and can roll back.

## Topics

| Topic | What's in it |
|---|---|
| [Cloud](cloud.md) | pick one; VPC, IAM, compute, storage, managed DB, load balancers |
| [Containers](containers.md) | what a container really is; Dockerfiles; debugging |
| [Kubernetes](kubernetes.md) | the objects you'll actually use, and how to debug them |
| [IaC](iac.md) | Terraform state, modules, plan in CI; Ansible for config |
| [CI/CD](cicd.md) | pipelines, rolling/blue-green/canary, rollback |

## Stage labs

1. Containerise the Stage 0 app.
2. Deploy it to [kind](https://kind.sigs.k8s.io/) or [k3s](https://k3s.io/) with resource requests and limits, a Service, an Ingress, readiness and liveness probes.
3. Break it three ways: a bad probe path, a typo in the Service selector, a memory limit low enough to OOM. Write a short runbook entry for each.
4. Recreate the cloud side (a VM or managed cluster, a network, a database) with Terraform. Destroy it and bring it back.
5. Add a GitHub Actions (or GitLab CI) pipeline: lint, test, build, push, deploy. Make a bad release and roll it back.
6. Optional: move deploys to GitOps with Argo CD or Flux.

## Self-check (pass before Stage 2)

- Debug a crashlooping app someone else wrote (swap broken manifests with a friend, or use a broken-cluster exercise).

  <details>
  <summary>What good looks like</summary>

  Good looks like: you start from `kubectl describe` (Last State, exit code, Events) and `logs --previous`, separate "the app exits by itself" from "something kills it" (OOM, liveness probe), and fix the manifest rather than patching live. [Lab 04](../../labs/04-crashloopbackoff/) and [lab 03](../../labs/03-memory-leak-oomkill/) are ready-made versions of this.

  </details>

- Apply and destroy a Terraform stack safely, and explain what happens if someone changes a resource by hand.

  <details>
  <summary>What good looks like</summary>

  Good looks like: remote state with locking, `plan` reviewed before every `apply`, and `destroy` on a throwaway workspace. If someone changes a resource by hand, the next `plan` shows drift and would revert it. You either import or codify the change, or let Terraform put it back, but you decide on purpose instead of finding out during the next apply.

  </details>

- Show a pipeline that deploys and rolls back.

  <details>
  <summary>What good looks like</summary>

  Good looks like: a pipeline that builds an immutable, versioned artifact, deploys it, checks health automatically after deploying, and can redeploy the previous version with one action. Show the rollback actually happening, not only the button. [Lab 06](../../labs/06-bad-deploy-rollback/) covers the Kubernetes side.

  </details>

## A note on scope

Kubernetes comes up a lot outside Google: Microsoft, Visa, GitLab, Elastic, Salesforce Dublin and Mastercard reports all mention it (see the [comparison table](../../companies/README.md)). But Google SRE-SE and some Apple teams didn't ask it at all; one Apple candidate wrote "No IaC or K8s questions... the whole process can be completely different from team to team" ([Blind](https://www.teamblind.com/post/apple-sre-interview-experience-offer-uwt0l2vp)). Interviews test production troubleshooting, not CKA trivia.
