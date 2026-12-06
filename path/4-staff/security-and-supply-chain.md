# Security and supply chain for SREs

SREs aren't usually the security team, but at staff level you own a lot of what security depends on: how secrets reach workloads, how services prove who they are to each other, what's allowed to run in production, and how fast the fleet can be patched when a critical CVE lands on a Friday. Interviewers use this area to check that you treat security controls as reliability features, with the same failure modes: expiry, rotation, blast radius, and the outage caused by the control itself.

## How it works underneath

### Secrets: where they live and how they leak

- A secret has a life: created, distributed to workloads, used, rotated, revoked. Most leaks happen in distribution and storage, not in the secrets manager: environment variables printed in logs or crash dumps, CI variables available to every job, Terraform state, container images with a `.env` baked in, and old copies nobody rotated.
- Kubernetes Secrets are, by default, stored unencrypted in etcd. Anyone with API access to read them, or with access to etcd, gets them, and anyone who can create a Pod in a namespace can read every Secret in that namespace by mounting it ([Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/)). Turn on encryption at rest with a KMS provider ([encrypting data at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)), and treat "create pods" as "read secrets" when you review RBAC.
- **Short-lived, dynamically issued credentials** beat long-lived static ones: a database credential issued per workload with a one-hour lease, cloud credentials from workload identity federation, CI credentials from OIDC for one job. A leaked short-lived credential expires on its own; a leaked static key works until someone notices.
- **Rotation is a deploy.** It fails in the same ways: the new secret doesn't reach every consumer before the old one is revoked. Rotate with an overlap (two valid credentials at once), confirm every consumer uses the new one (from the server's auth logs, not from the deploy system), then revoke the old.
- The CircleCI incident in January 2023 is the case study for why rotation must be routine: malware on an engineer's laptop stole a 2FA-backed SSO session cookie; the attacker exfiltrated customer environment variables, tokens and keys, and although the data was encrypted at rest, they extracted the keys from a running process. Every customer had to rotate every secret stored in CircleCI ([CircleCI incident report](https://circleci.com/blog/jan-4-2023-incident-report/)). Organisations that could rotate everything with one script did it in hours.

### Service identity and mTLS

- Inside a network, an IP address isn't an identity: pods move, NAT hides sources, and anything on the network can claim to be anything. **Mutual TLS** gives each workload a certificate, and both sides of every connection verify the other.
- **SPIFFE** standardises workload identity: a SPIFFE ID is a URI of the form `spiffe://<trust domain>/<workload identifier>`, for example `spiffe://acme.com/billing/payments`, carried in an SVID (an X.509 certificate or a JWT) ([SPIFFE concepts](https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/)). SPIRE, Istio and Linkerd issue these automatically.
- In Istio, an agent next to each proxy sends certificate signing requests to istiod and rotates keys and certificates automatically ([Istio security](https://istio.io/latest/docs/concepts/security/)). Short certificate lifetimes limit the damage of a stolen key but make the issuing CA a hard dependency: if it's down longer than a certificate's remaining life, services stop talking to each other.
- The operational risks are all about time: expiry (a root or intermediate CA nobody tracked), clock skew (a node whose clock is wrong rejects valid certificates), and trust-bundle rotation (replacing a root CA needs a period where both old and new are trusted everywhere). See the [TLS certificate lab](../../labs/05-tls-cert-expiry/) for the single-certificate version of this.
- Authorisation comes after authentication: mTLS proves "this is the payments service"; a policy (mesh authorisation, OPA, the app itself) decides whether payments may call this endpoint. Start with a default-deny policy per namespace in audit mode, read the logs, then enforce.

### Least privilege that survives contact with operations

- Least privilege fails in two directions: too broad, and an outage because someone removed a permission a rare path needed. Do it from data: cloud access logs and analysers show which permissions a role has actually used over 90 days; Kubernetes audit logs show which verbs a service account uses.
- Separate **read** from **write**, and **plan** from **apply**: humans get read by default and write through a pipeline or a time-boxed elevation with an audit trail. Production write access that's always on is an incident waiting for a stolen laptop.
- **Break-glass** access must exist, be tested, and page someone when used. An emergency account that nobody has logged into for a year probably doesn't work, or has a password in a wiki.
- In Kubernetes: no `cluster-admin` for workloads; service accounts per workload with `automountServiceAccountToken: false` where the app doesn't call the API; Pod Security Admission at `restricted` or `baseline` per namespace; no `hostPath`, `privileged` or `hostNetwork` outside a short reviewed list (see [container runtime internals](container-runtime-internals.md#isolation-what-actually-separates-containers)).

### Network segmentation and egress

- In Kubernetes, pods accept all traffic and can send anywhere by default. A pod becomes isolated for a direction only once some NetworkPolicy selects it with that direction in `policyTypes` ([network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/)). Policies are additive allow-lists, and they only work if the CNI plugin enforces them.
- Egress control is the more valuable half for incident containment: a compromised pod that can't reach the internet can't download tools or send data out. Route egress through a proxy or NAT with an allow-list of destinations per service, and log it. Remember DNS: allowing port 53 to anywhere is an exfiltration channel.
- Roll out like any risky change: a default-deny policy per namespace in audit or logging mode where the CNI supports it, a dependency map from flow logs, then enforcement namespace by namespace. The classic outage is a default-deny that forgot DNS or the metrics scraper.

### Audit logs and detection

- You can't investigate what you didn't log. Minimum: cloud control-plane audit logs (every account, every region, shipped to a separate account that production credentials can't modify), Kubernetes API audit logs, identity provider sign-ins, CI and source-control audit logs, and access to secrets managers.
- Kubernetes audit policy sets a level per rule: `None`, `Metadata`, `Request` or `RequestResponse` ([auditing](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)). Log Secret access at `Metadata` only, or the audit log itself becomes a place secrets leak to.
- SRE-owned detections that pay off: break-glass account use, production access outside the pipeline's roles, new IAM keys or users, disabled audit logging, Kubernetes `exec` into production pods, and admission-policy bypasses. Each should page or ticket a named owner, not land on a dashboard.

### Supply chain: SBOM, provenance, signing

- An **SBOM** lists what's inside an artifact: packages, versions, licences, hashes. The two common formats are SPDX, which is an international standard as ISO/IEC 5962:2021 ([SPDX](https://spdx.dev/about/overview/)), and CycloneDX, standardised by Ecma as ECMA-424 ([CycloneDX](https://cyclonedx.org/specification/overview/)). The value of an SBOM is answering "which of our running images contain library X at version Y?" in minutes during a CVE, which only works if SBOMs are generated at build time, stored, and joined to what's actually deployed.
- **Provenance** records how an artifact was built: source commit, build platform, build steps. **SLSA** defines a Build track with levels: L0 no guarantees, L1 provenance exists, L2 signed provenance generated by a hosted build platform (protecting against tampering after the build), L3 a hardened build platform (protecting against tampering during the build). Version 1.2 also adds a Source track ([SLSA build track](https://slsa.dev/spec/v1.2/build-track-basics)).
- **Signing** proves who produced an artifact. Sigstore's model: a client (Cosign) signs, the Fulcio certificate authority issues a certificate tied to an OIDC identity, and the signature is recorded in the Rekor transparency log ([Sigstore overview](https://docs.sigstore.dev/about/overview/)). Fulcio certificates are valid for 10 minutes ([Fulcio](https://docs.sigstore.dev/certificate_authority/overview/)), so there's no long-lived signing key to steal; verification checks the log instead.
- **Admission policy** closes the loop: the cluster only runs images signed by your build identity, with provenance from your build platform, from your registry. Roll it out in audit mode first; the failure mode is blocking a critical fix because the signing service is down, so decide what happens then (a break-glass exemption with an alert, not a silent bypass).
- **Dependencies of the build itself** are the newer attack surface:
  - Codecov's Bash Uploader script was modified to send `$(env)` from customers' CI runs to an attacker's server; Codecov counted 108 windows of time between 31 January and 1 April 2021 when the malicious version was served ([Codecov security update](https://about.codecov.io/security-update/)).
  - In March 2025, attackers retroactively moved multiple version tags of the `tj-actions/changed-files` GitHub Action to a malicious commit that printed CI secrets into workflow logs, affecting over 23,000 repositories (CVE-2025-30066, [GitHub advisory](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3)). Tags are mutable; GitHub's hardening guide recommends pinning actions to a full-length commit SHA ([security hardening for GitHub Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)).
  - The xz backdoor (CVE-2024-3094) was found because SSH logins on a test system were using a lot of CPU and producing valgrind errors. Part of the backdoor existed only in the release tarballs for 5.6.0 and 5.6.1, not in the git repository ([oss-security report](https://www.openwall.com/lists/oss-security/2024/03/29/4)). Building from tarballs that differ from the reviewed source is a supply-chain gap reproducible builds and provenance are meant to close. And noticing a performance regression nobody could explain is what caught it.

### CVE response as an operational process

- A critical CVE is an incident with a known cause and unknown exposure. The work is: find where you're affected, decide urgency, mitigate, patch, and verify.
- **Exposure** comes from inventory: SBOMs joined to running workloads, node image and kernel versions per node, managed-service versions. Without inventory, the first day is spent finding out.
- **Urgency** is more than the CVSS score: is it being exploited (CISA's [Known Exploited Vulnerabilities catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)), how likely is exploitation (FIRST's [EPSS](https://www.first.org/epss/) estimates the probability of exploitation in the next 30 days), and is the vulnerable path reachable in your systems (internet-facing, takes attacker-controlled input)?
- **Mitigate before patching** where you can: a WAF rule, a config flag that disables the vulnerable feature, a network policy. Then patch through the normal pipeline at an accelerated pace, not around it.
- Log4Shell is the reference case. CVE-2021-44228 let attacker-controlled log messages trigger a JNDI lookup that loaded code from an LDAP server: CVSS 10.0, affecting `log4j-core` from 2.0-beta9 up to 2.15.0, fixed in 2.15.0 for Java 8. The 2.15.0 fix turned out to be incomplete in some non-default configurations (CVE-2021-45046, fixed in 2.16.0), and more fixes followed ([Log4j security page](https://logging.apache.org/log4j/2.x/security.html)). Lessons that generalise: the library was deep in transitive dependencies and vendor products, so inventory was the bottleneck; the first fix wasn't the last, so plan for several rounds; and mitigation (flags, WAF rules) bought time while patches rolled out.

## Debug commands and what to look for

```bash
# Kubernetes RBAC: what can this service account actually do?
kubectl auth can-i --list --as=system:serviceaccount:payments:api -n payments
kubectl auth can-i create pods --as=system:serviceaccount:ci:deployer -n prod   # "yes" means it can read secrets too
# who can read secrets in a namespace (needs the rbac-tool or kubectl-who-can plugin)
kubectl who-can get secrets -n payments
# certificates: expiry and chain
openssl s_client -connect api.internal:443 -servername api.internal </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -enddate
istioctl proxy-config secret deploy/api -n payments        # workload cert, its expiry and the root in use
# images: signature, provenance and SBOM
cosign verify --certificate-identity-regexp '^https://github.com/acme/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com registry.acme.com/api@sha256:<digest>
cosign verify-attestation --type slsaprovenance ... registry.acme.com/api@sha256:<digest>
syft registry.acme.com/api@sha256:<digest> -o spdx-json > sbom.json
grype sbom:sbom.json --only-fixed                            # known CVEs with a fix available
# which running images contain a package (with SBOMs stored per digest)
kubectl get pods -A -o jsonpath='{range .items[*]}{.status.containerStatuses[*].imageID}{"\n"}{end}' | sort -u
```

What's bad: a service account that can `create pods` or `get secrets` cluster-wide; certificates with less than a week left and no automated renewal; images running by tag with no digest, signature or SBOM; CI jobs from forks with access to deploy credentials; secrets older than the rotation policy.

## Failure scenarios

1. **The mesh CA expired.** The intermediate certificate for the service mesh was issued for a year by hand. On the anniversary, workload certificates stopped renewing and services failed mTLS one by one as their short-lived certs expired. Fix: CA certificates in the same automated renewal and monitoring as everything else, an alert at 30 days, and a rehearsed root rotation.
2. **Rotation caused the outage.** A database password was rotated and the old one revoked immediately; three services read the secret at startup only and kept the old one until they crashed an hour later. Fix: overlapping credentials, consumers that reload secrets, and revocation only after auth logs show no use of the old credential.
3. **A CI secret leaked through a third-party action.** A workflow used a popular action by tag; the tag was moved to a malicious commit that dumped secrets to the log. Fix: pin by SHA, least-privilege tokens per job, OIDC instead of stored cloud keys, and secret scanning on logs.
4. **Admission policy blocked the hotfix.** Signature verification was enforced, and the signing service was down during an incident. The fix image couldn't be deployed. Fix: a documented break-glass path that allows a specific digest with an alert and an audit record, tested in game days.
5. **Nobody knew where the vulnerable library was.** A critical CVE was announced; it took four days to find every service using the library because dependencies were only known per repository, not per running image. Fix: SBOMs generated at build, stored by digest, and joined to the deploy inventory.
6. **Least privilege removed a rare permission.** A cleanup based on 30 days of access logs removed a permission used only by the quarterly key-rotation job. The next rotation failed in production. Fix: longer observation windows for rare jobs, and a dry run of scheduled jobs after permission changes.

## Interview questions

1. How should secrets get from a secrets manager into a running pod? `hard`

   <details>
   <summary>Answer</summary>

   Preferably not as a static copy at all: workload identity (the pod's service account federated to a cloud IAM role or a Vault role) gives the app short-lived credentials it fetches itself. Where a secret value is needed, a CSI secrets-store driver or a sidecar mounts it as a file and refreshes it, so rotation doesn't need a redeploy. Environment variables are the weakest option: they show up in crash dumps, `/proc/<pid>/environ` and debug output, and don't update. If the secret ends up as a Kubernetes Secret, etcd must be encrypted with a KMS key, and RBAC must treat pod creation in that namespace as secret access. The app should reload on change, and rotation should overlap old and new.

   </details>

2. Your service mesh's root certificate expires in 60 days. Plan the rotation. `hard`

   <details>
   <summary>Answer</summary>

   The constraint is that every workload must trust the new root before any workload presents a certificate chained to it. Step 1: generate the new root (and intermediate), and distribute a trust bundle containing both old and new roots to every workload, including gateways and anything outside the mesh that verifies mesh certs. Verify from the proxies' config, not the control plane's view. Step 2: switch issuance to the new intermediate; workloads pick up new certs as they rotate (hours for short-lived certs). Step 3: once every workload's cert chains to the new root and dashboards show no handshakes using the old one, remove the old root from the bundle. Do it in a staging mesh first, then cluster by cluster, with a rollback at each step. And add the new root's expiry to monitoring today, with automation so this isn't a manual project in 10 years.

   </details>

3. A critical CVE in a widely used library is announced. You're the incident commander for the response. Walk me through the first 24 hours. `hard`

   <details>
   <summary>Answer</summary>

   Declare it as an incident with roles: an IC, someone on comms, a lead for inventory and one for mitigation. Hour 1: read the advisory carefully (affected versions, preconditions, whether it's exploited in the wild, whether mitigations exist), and query the inventory, meaning SBOMs joined to running images, plus vendor products. Hours 2-6: rank exposure (internet-facing and taking attacker input first), apply mitigations that don't need a deploy (WAF rules, config flags, network blocks), and check logs for exploitation attempts. Hours 6-24: patch through the normal pipeline with an accelerated, but still staged, rollout, starting with the most exposed services; track "affected and unpatched" as a number on a dashboard, updated hourly. Communicate on a schedule to leadership and, if needed, customers. Expect a second advisory (Log4Shell had several), so keep the incident open until the dust settles, then run a postmortem on how long inventory took.

   </details>

4. What does SLSA Build L3 give you that L1 doesn't? `hard`

   <details>
   <summary>Answer</summary>

   L1 only says provenance exists: a record of how the artifact was built, which helps with mistakes and documentation but can be forged. L2 requires that the provenance is generated and signed by a hosted build platform, which protects against tampering after the build. L3 requires a hardened build platform, protecting against tampering during the build: builds are isolated from each other, and the signing material that produces provenance isn't reachable from the user-defined build steps, so a malicious build step can't forge provenance for something else. Practically, L3 means using a build platform that meets it (and checking its claims), and verifying the provenance at deploy time, because provenance nobody checks protects nothing.

   </details>

5. How would you roll out "only signed images may run in production" across 40 clusters? `hard`

   <details>
   <summary>Answer</summary>

   First make signing universal: every build pipeline signs by digest with keyless signing tied to the CI identity, and records provenance. Measure coverage: the percentage of running images that would pass verification. Deploy the admission policy (Kyverno, Gatekeeper, Sigstore policy-controller) in audit mode everywhere and fix the violations, which are usually third-party images (mirror and sign them, or allowlist by digest with an owner) and images deployed by tag. Then enforce namespace by namespace, starting with new and low-risk ones, then cluster by cluster. Define the break-glass path before enforcement: how to run an unsigned digest in an emergency, with an alert and an audit record. Make sure the policy engine's own failure mode is clear: fail closed for production, with the webhook highly available and excluded from its own policy.

   </details>

6. A team stores long-lived AWS keys in CI secrets. What do you replace them with and how? `hard`

   <details>
   <summary>Answer</summary>

   OIDC federation: the CI system issues a signed token per job, and the cloud trusts it to assume a role. The trust policy should be scoped to the repository and, for deploy roles, the protected branch or environment, so a fork or feature branch can't assume the production role. Split roles: read-only for plans and tests on PRs, write only from main after approval. Migrate pipeline by pipeline, keeping the old key until the new path has run successfully, then delete the key (don't just disable it) and check CloudTrail for any remaining use of it. Add a guardrail: an alert or org policy on IAM user access keys created for CI.

   </details>

7. How do you make least privilege real without causing outages? `hard`

   <details>
   <summary>Answer</summary>

   Use data and stages. Start from observed usage: cloud access analysers or audit logs over a window long enough to include rare jobs (90 days or more, plus a list of quarterly and annual jobs), and Kubernetes audit logs for service accounts. Propose reduced policies, apply them in a non-production environment with real jobs, then in production behind monitoring for access-denied errors with an owner on call to restore quickly. Separate human access (read by default, time-boxed elevation with approval and audit) from workload access (per workload, minimal). Keep a tested break-glass path. And make the safe path the easy one: templates and modules that produce least-privilege roles by default, so new services start narrow rather than being cleaned up later.

   </details>

8. What's the reliability risk of short certificate lifetimes, and how do you manage it? `hard`

   <details>
   <summary>Answer</summary>

   Short lifetimes reduce the value of a stolen key but turn the issuing system into a hard dependency: if the CA or the agent that renews certs is down for longer than the remaining lifetime, workloads start failing handshakes. Manage it by renewing well before expiry (at half or two-thirds of the lifetime), so a CA outage has a buffer; running the CA highly available; alerting on certificate age across the fleet (the oldest cert, and anything past its renewal point); and monitoring clock skew, because short lifetimes make skew failures more likely. Then test it: stop the CA in a game day and measure how long until the first failure.

   </details>

9. Your SBOMs say 300 images contain a vulnerable library, but most teams say they aren't affected. How do you prioritise? `hard`

   <details>
   <summary>Answer</summary>

   Separate presence from exposure. Rank by: is it exploited in the wild (KEV) and how likely (EPSS); is the vulnerable function reachable (some scanners do reachability analysis; otherwise the advisory's preconditions, like "only if feature X is enabled"); is the service internet-facing or does it handle attacker-controlled input; and what's the blast radius if compromised (credentials it holds, data it can reach). That gives a short list to patch now and a longer list to patch in the normal cycle. Teams that claim "not affected" record why (a VEX statement, or a short written note), so the claim is reviewable and the next scan doesn't re-open the same debate. Track it as burn-down with dates, not as a static report.

   </details>

10. A developer's laptop was compromised and their SSO session stolen. What do you do as the on-call SRE? `hard`

    <details>
    <summary>Answer</summary>

    Treat it as a security incident and involve the security team immediately. Contain: revoke the user's sessions and tokens in the identity provider, disable the account temporarily, revoke their personal access tokens and SSH keys, and invalidate cloud sessions. Assess: from audit logs (identity provider, cloud, Kubernetes, CI, source control), find what the stolen session accessed or changed since the compromise time, and look for persistence (new keys, new users, modified pipelines or webhooks). Rotate every secret that session could reach, not only those it visibly read, which is the lesson from CircleCI's 2023 incident, where data encrypted at rest was decrypted with keys taken from a running process. Then the follow-ups: shorter session lifetimes for production access, device posture checks, and production access via time-boxed elevation rather than standing permissions.

    </details>

11. Why is "can create pods in a namespace" equivalent to "can read secrets in that namespace", and what do you do about it? `hard`

    <details>
    <summary>Answer</summary>

    A pod can mount any Secret in its namespace as a volume or env var, so anyone who can create a pod (directly or through a Deployment, Job or CronJob) can create one that prints the secret. The Kubernetes docs call this out explicitly. So RBAC reviews treat workload-creation permissions as secret access, CI deployers get access only to their own namespaces, and sensitive secrets live in namespaces with very few writers. Better still, keep high-value secrets out of Kubernetes Secrets entirely: workload identity and a secrets manager with per-service policies mean a pod in the namespace still can't read another service's credentials.

    </details>

12. How do you stop a compromised third-party GitHub Action from stealing your secrets? `hard`

    <details>
    <summary>Answer</summary>

    Reduce what's there to steal and limit what runs. Pin actions to full commit SHAs, because tags can be moved, as in the `tj-actions/changed-files` compromise; use a tool to keep the pins updated with review. Give each workflow a `GITHUB_TOKEN` with minimal permissions (read-only by default), and use OIDC for cloud access instead of stored keys, with trust scoped to repository, branch and environment. Keep deploy credentials in protected environments that require approval, so a PR workflow never sees them. Prefer a small allowlist of actions, mirrored internally for critical ones. And monitor: secret scanning on logs, and audit of which workflows used which credentials, so a compromise is detected in hours, not weeks.

    </details>

13. Security wants default-deny network policies in every production namespace this quarter. How do you do it without an outage? `hard`

    <details>
    <summary>Answer</summary>

    Build the dependency map first: CNI flow logs (Cilium Hubble, Calico flow logs, or VPC flow logs) over a few weeks, including rare jobs like monthly reports and backups. Generate allow policies per namespace from observed flows, review them with each owning team, and always include the boring dependencies: DNS to the cluster resolver, metrics scraping, the mesh control plane, health checks from the load balancer. Apply in a log-only or audit mode if the CNI supports it and watch for would-be drops. Then enforce one namespace at a time, starting with low-risk ones, with the owning team aware and a one-command rollback (delete the deny policy). Track coverage as a number. Afterwards, new namespaces get default-deny from a template so the work doesn't need repeating.

    </details>

## Links

- Kubernetes: [Secrets](https://kubernetes.io/docs/concepts/configuration/secret/), [encrypting data at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)
- Identity: [SPIFFE concepts](https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/), [Istio security](https://istio.io/latest/docs/concepts/security/)
- Supply chain: [SLSA build track](https://slsa.dev/spec/v1.2/build-track-basics), [Sigstore overview](https://docs.sigstore.dev/about/overview/), [Fulcio](https://docs.sigstore.dev/certificate_authority/overview/), [SPDX](https://spdx.dev/about/overview/), [CycloneDX](https://cyclonedx.org/specification/overview/), [GitHub Actions hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
- Vulnerability response: [CISA KEV catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog), [FIRST EPSS](https://www.first.org/epss/), [Log4j security](https://logging.apache.org/log4j/2.x/security.html)
- Incidents: [CircleCI, January 2023](https://circleci.com/blog/jan-4-2023-incident-report/), [Codecov, April 2021](https://about.codecov.io/security-update/), [tj-actions/changed-files, March 2025](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3), [xz backdoor, March 2024](https://www.openwall.com/lists/oss-security/2024/03/29/4)
