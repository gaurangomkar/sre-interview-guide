# Security track: zero to staff

Security for people who run systems, not for penetration testers. It starts with file permissions and ends with designing secrets, identity and supply chain controls for a whole organisation, which is what staff SRE interviews ask about.

**Total time:** roughly 2 months part-time from zero; 2-3 weeks for steps 7-9 if you already run production systems.
**You need:** a Linux VM, Docker, and a free-tier cloud account for step 7.

| Step | Page or lab | Tier | Time |
|---|---|---|---|
| 1 | [Users, permissions, sudo and packages](../path/1-beginner/linux-users-permissions-packages.md) | 1 | 6-8 h |
| 2 | [Networking](../path/1-beginner/networking.md), especially DNS and TLS | 1 | 10-15 h |
| 3 | [SSH keys, tunnels and hardening](../path/2-intermediate/linux-admin.md#ssh) | 2 | 3-4 h |
| 4 | [Security basics for SREs](../path/2-intermediate/security-basics.md) | 2 | 8-10 h |
| 5 | [Lab 05: TLS certificate expiry](../labs/05-tls-cert-expiry/README.md) | 2 | 1 h |
| 6 | [CI/CD](../path/2-intermediate/cicd.md): secrets, OIDC and runner security | 2 | 3-4 h |
| 7 | [Cloud services](../path/2-intermediate/cloud-services.md): identity models, and [Kubernetes operations](../path/2-intermediate/kubernetes-ops.md): RBAC and NetworkPolicy | 2 | 6-8 h |
| 8 | [Security and supply chain](../path/4-staff/security-and-supply-chain.md) | 4 | 15-20 h |
| 9 | [Networking internals: TLS handshake cost](../path/4-staff/networking-internals.md#tls-handshake-cost) and [cloud and multi-region](../path/4-staff/cloud-and-multi-region.md) | 4 | 6-8 h |

## Step by step

### 1. Users, permissions, sudo and packages

- **Prerequisites:** the [Linux track](linux.md) step 1.
- **You'll learn:** users, groups, permission bits, setuid, safe sudo rules, package signatures.
- **Checkpoint:** you can grant one user the right to restart one service and nothing else, and explain why `chmod 777` is never the fix.

### 2. Networking

- **Prerequisites:** step 1.
- **You'll learn:** TCP, DNS and what TLS protects; how HTTP and load balancers sit in front of services.
- **Checkpoint:** you can explain what a certificate proves, and what an attacker on the same Wi-Fi can and can't see of an HTTPS request.

### 3. SSH

- **Prerequisites:** steps 1-2.
- **You'll learn:** key pairs, agent forwarding risks, `~/.ssh/config`, tunnels, and the server settings to change on day one.
- **Checkpoint:** a VM that accepts only key logins, refuses root, and is reachable only through a bastion with `ProxyJump`.

### 4. Security basics

- **Prerequisites:** steps 1-3.
- **You'll learn:** the OWASP Top 10, injection, hashing versus encryption, password storage, TLS and certificates, server hardening, firewalls with nftables, SELinux and AppArmor, secrets handling, CVEs and patching.
- **Checkpoint:** the page's six exercises, including reading a certificate's names and expiry with `openssl` and writing a default-deny nftables ruleset.

### 5. Lab 05: TLS certificate expiry

- **Prerequisites:** step 4 and Docker.
- **You'll practise:** diagnosing an expired certificate from client errors and renewing it with an internal CA.
- **Checkpoint:** `check.sh` passes, and you can say how you'd stop this happening again with shorter certificate lifetimes coming.

### 6. CI/CD security

- **Prerequisites:** step 4.
- **You'll learn:** why long-lived keys in CI leak, OIDC federation, pinning actions and plugins, self-hosted runner risks.
- **Checkpoint:** a GitHub Actions workflow that deploys to your cloud account with no stored credentials.

### 7. Cloud and Kubernetes identity

- **Prerequisites:** steps 4-6 and the [cloud track](cloud.md) to step 3.
- **You'll learn:** IAM roles versus users, workload identity, Kubernetes RBAC, service accounts, NetworkPolicy.
- **Checkpoint:** a pod that reads one bucket and nothing else, with no keys anywhere, and a namespace where pods can only talk to the pods they need.

### 8. Security and supply chain

- **Prerequisites:** steps 4-7.
- **You'll learn:** where secrets leak, service identity and mTLS, least privilege that survives on-call, egress control, audit logs, SBOMs, provenance and signing, CVE response as an operational process.
- **Checkpoint:** the page's interview questions out loud, including how you'd respond to a critical CVE in a base image used by 300 services.

### 9. Security at scale

- **Prerequisites:** step 8.
- **You'll learn:** the cost of TLS at high connection rates, and how identity, keys and secrets behave across regions and during a provider outage.
- **Checkpoint:** you can design certificate issuance and rotation for thousands of services, including what happens when the CA is unreachable.

## You've finished the track when

- You can harden a Linux server and explain each setting.
- You can explain TLS, hashing, encryption and password storage correctly, without hand-waving.
- You can design secrets, identity and CI credentials with nothing long-lived to leak.
- You can run the response to a critical CVE across a fleet and explain how you'd know you were done.
