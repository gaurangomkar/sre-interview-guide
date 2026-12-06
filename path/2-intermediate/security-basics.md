# Security basics for SREs

Part of the [security track](../../tracks/security.md). **Prerequisites:** [users, permissions and packages](../1-beginner/linux-users-permissions-packages.md), [networking](../1-beginner/networking.md) and [Linux administration](linux-admin.md). No security background needed.

SREs aren't usually the security team, but they own the systems attackers go after: the hosts, the network paths, the credentials, the pipelines. Interviewers ask security questions to see whether you'd notice a dangerous change in review and whether you know what TLS, a hash or SELinux actually do. This page covers the working knowledge; [security and supply chain](../4-staff/security-and-supply-chain.md) goes to staff depth.

**Time:** 10-14 hours.

## How attacks reach production: the OWASP Top 10

The OWASP Top 10 is the standard list of web application risk categories. The 2025 edition ([OWASP Top 10:2025](https://owasp.org/Top10/2025/)):

| # | Category | What it looks like from an SRE's seat |
|---|---|---|
| A01 | Broken Access Control | an API that returns another customer's order if you change the ID in the URL; an admin endpoint exposed on the public load balancer |
| A02 | Security Misconfiguration | a debug endpoint left on, default credentials, a public storage bucket, verbose errors with stack traces |
| A03 | Software Supply Chain Failures | a compromised dependency or build tool, unpinned base images, a CI action pulled by a moving tag |
| A04 | Cryptographic Failures | data sent over plain HTTP internally, weak or home-made crypto, keys in the repo |
| A05 | Injection | SQL built by string concatenation, shell commands built from user input |
| A06 | Insecure Design | no rate limit on login, password reset that leaks whether an account exists |
| A07 | Authentication Failures | no MFA for admins, sessions that never expire, credential stuffing with no detection |
| A08 | Software or Data Integrity Failures | auto-updates without signature checks, deserialising untrusted data |
| A09 | Security Logging and Alerting Failures | no audit log of admin actions, or logs nobody alerts on |
| A10 | Mishandling of Exceptional Conditions | a service that fails open when the auth backend times out |

Many of these are operational: misconfiguration, logging and alerting, supply chain, and failing open are things SREs build or prevent every week. A10 is worth a pause, because it's a reliability trade-off: "fail open" keeps the site up during an outage of the auth service, and also lets everyone in.

### Injection, the one to recognise in code review

```python
# vulnerable: the user controls part of the SQL
cur.execute(f"SELECT * FROM orders WHERE id = {request.args['id']}")
# id = "1 OR 1=1" returns every order

# safe: a parameterised query; the driver sends the value separately
cur.execute("SELECT * FROM orders WHERE id = %s", (request.args["id"],))
```

The same shape exists in shell: `subprocess.run(f"ping {host}", shell=True)` with `host = "x; rm -rf /"`. Pass an argument list (`subprocess.run(["ping", "-c", "1", host])`) and no shell.

## Cryptography you need to know

You'll never write crypto, but you'll configure it daily. The building blocks:

- **Hash** (SHA-256): one-way fingerprint of data. Same input, same output; a one-character change gives an unrelated output. Used for integrity (checksums, image digests).

  ```bash
  echo -n hello | sha256sum    # 2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824
  echo -n hellp | sha256sum    # fdd7585e08c4e2afd71dcabdb4636c89d557a3f42db9e2040c8bbd1708aa4ce7
  ```

- **Password hashing** is different: it must be deliberately slow so stolen hashes can't be brute-forced. OWASP recommends Argon2id (with at least 19 MiB of memory, 2 iterations and parallelism 1), then scrypt, bcrypt or PBKDF2 ([password storage cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)). Plain SHA-256 of a password is a finding.
- **Symmetric encryption** (AES-GCM, ChaCha20-Poly1305): one shared key encrypts and decrypts. Fast; used for data at rest and inside TLS.
- **Asymmetric** (RSA, ECDSA, Ed25519): a public key and a private key. Anyone can verify a signature or encrypt to the public key; only the private key holder can sign or decrypt. Used for SSH keys, TLS certificates and code signing.
- **Encoding is not encryption.** Base64 is reversible by anyone. Kubernetes Secrets are base64 unless you turn on encryption at rest.

### TLS and certificates

TLS gives a connection confidentiality (encryption), integrity, and authentication of the server (and optionally the client, which is mTLS). The server presents a certificate: its public key and names, signed by a certificate authority (CA) the client trusts.

```bash
# what a server negotiates, and whether the chain verifies
echo | openssl s_client -connect example.com:443 -servername example.com 2>/dev/null \
  | grep -E "Protocol|Cipher is|Verify return"
#   New, TLSv1.3, Cipher is TLS_AES_256_GCM_SHA384
#   Protocol: TLSv1.3
#   Verify return code: 0 (ok)

# read a certificate file
openssl x509 -in cert.pem -noout -subject -issuer -enddate -ext subjectAltName
```

Certificate lifetimes are getting shorter. Under the CA/Browser Forum baseline requirements, the maximum validity of public TLS certificates dropped to 200 days from 15 March 2026, drops to 100 days in March 2027 and to 47 days in March 2029 ([baseline requirements](https://cabforum.org/working-groups/server/baseline-requirements/requirements/)). Manual renewal stops being viable: automate issuance (ACME, cert-manager), alert on expiry well ahead, and make sure services reload new certificates. [Lab 05](../../labs/05-tls-cert-expiry/) is an expired cert and a reload nobody did.

## Hardening a Linux host

A baseline you should be able to apply and explain:

1. **Patch.** Automatic security updates (`unattended-upgrades` on Debian and Ubuntu, `dnf-automatic` on RHEL-family), and a plan for reboots so kernel fixes actually load.
2. **SSH.** Keys only, no root login, a limited set of users or groups, and ideally no SSH from the internet at all (a bastion, a VPN or a cloud session manager). See [Linux administration: SSH hardening](linux-admin.md#hardening-the-server).
3. **Firewall.** Default deny inbound; allow only what the host serves. With nftables:

   ```text
   table inet filter {
     chain input {
       type filter hook input priority 0; policy drop;
       ct state established,related accept
       iif lo accept
       tcp dport { 22, 443 } accept
       icmp type echo-request accept
     }
   }
   ```

   Load with `nft -f`, keep a console open while you test, and remember cloud security groups are a second layer, not a replacement.
4. **Least privilege.** Services run as their own unprivileged users; sudo rules grant specific commands, not `ALL`. systemd's sandboxing options (`ProtectSystem=strict`, `NoNewPrivileges=yes`, `PrivateTmp=yes`) cost little.
5. **Remove what you don't use.** Packages, services and listening ports: `ss -tlnp` should hold no surprises.
6. **Log and audit.** Ship auth logs and the journal off the host (an attacker with root edits local logs). `auditd` records syscalls and file access you choose to watch, for example writes to `/etc/sudoers`.
7. **Benchmarks.** The CIS benchmarks are the usual checklist; run a scanner such as OpenSCAP or Lynis and read the findings rather than applying everything blindly.

### SELinux and AppArmor

Normal Unix permissions are discretionary: a process running as a user can do anything that user can. Mandatory access control (MAC) adds a second check the process can't change: even a compromised nginx running as root can only touch what its policy allows.

**SELinux** (RHEL, Fedora, CentOS Stream, Rocky, Alma). Every process and file has a label (context). Policy says which process types may access which file types. The mode is `enforcing`, `permissive` (log but allow) or `disabled`, set in `/etc/selinux/config` ([selinux(8)](https://man7.org/linux/man-pages/man8/selinux.8.html)).

```bash
getenforce                         # Enforcing
ls -Z /var/www/html/index.html     # system_u:object_r:httpd_sys_content_t:s0
ps -eZ | grep nginx                # system_u:system_r:httpd_t:s0
ausearch -m AVC -ts recent         # recent denials
ausearch -m AVC -ts recent | audit2why   # why each was denied
restorecon -Rv /var/www/html       # reset labels to the policy default
semanage fcontext -a -t httpd_sys_content_t '/srv/site(/.*)?'   # teach policy a new path
restorecon -Rv /srv/site
setsebool -P httpd_can_network_connect on    # allow nginx to proxy to a backend
```

The classic incident: files moved (`mv`) from a home directory keep their old label, so nginx gets "403 Forbidden" with correct Unix permissions. `ls -Z` shows the wrong type; `restorecon` fixes it ([restorecon(8)](https://man7.org/linux/man-pages/man8/restorecon.8.html)). The wrong fix is `setenforce 0`: it turns protection off for everything to fix one label.

**AppArmor** (Ubuntu, Debian, SUSE). Profiles are per program and path-based. Each profile is in enforce mode or complain mode, which logs violations without blocking ([Ubuntu AppArmor docs](https://ubuntu.com/server/docs/how-to/security/apparmor/)).

```bash
sudo aa-status                          # loaded profiles and their modes
sudo journalctl -k | grep -i apparmor   # DENIED lines name the profile, operation and path
sudo aa-complain /usr/sbin/nginx        # log only, while you work out the profile
sudo aa-enforce /usr/sbin/nginx
```

In containers, Docker and Kubernetes apply a default AppArmor profile or SELinux labels, plus seccomp and dropped capabilities. [Container runtime internals](../4-staff/container-runtime-internals.md) covers that layer.

## Secrets

- **Never in Git, images or logs.** A secret committed and then deleted is still in history; rotate it.
- **Store** them in a secrets manager (Vault, AWS Secrets Manager, Google Secret Manager, Azure Key Vault) and have workloads fetch them with their platform identity, not a key on disk.
- **Short-lived beats long-lived.** Dynamic database credentials and cloud roles that expire in an hour limit what a leak is worth.
- **Scan** repositories and CI logs for secrets (gitleaks, trufflehog, GitHub secret scanning) and treat a hit as an incident: rotate first, then investigate.

## Vulnerabilities and patching

A CVE is an identifier for a known vulnerability; CVSS scores its severity from 0 to 10. A high score isn't the whole story: is the vulnerable code reachable in your deployment, is it exposed to the internet, and is it being exploited in the wild (CISA's Known Exploited Vulnerabilities catalogue)? Triage on all three, then patch in order. Scanners (Trivy, Grype) on images in CI catch known CVEs before deploy; they don't replace patching what's already running.

## Exercises

1. A colleague says "we store passwords hashed with SHA-256, so we're fine". What do you say?

   <details>
   <summary>Solution</summary>

   SHA-256 is fast by design, so attackers with a leaked table can try billions of guesses per second on GPUs, and without a per-user salt identical passwords have identical hashes. Use a slow password hashing function with a salt: Argon2id per OWASP's recommendation, or scrypt or bcrypt. Plan a migration: rehash on next login, and force resets for accounts that don't log in.

   </details>

2. Find the expiry date and the names covered by a certificate, both from a file and from a live server.

   <details>
   <summary>Solution</summary>

   File: `openssl x509 -in cert.pem -noout -enddate -ext subjectAltName`. Live: `echo | openssl s_client -connect host:443 -servername host 2>/dev/null | openssl x509 -noout -enddate -ext subjectAltName`. `-servername` matters: without SNI, a server hosting several names may send a default certificate, and you'd be checking the wrong one.

   </details>

3. Write an nftables ruleset for a web server that accepts SSH only from 10.0.0.0/8, HTTPS from anywhere and nothing else inbound.

   <details>
   <summary>Solution</summary>

   ```text
   table inet filter {
     chain input {
       type filter hook input priority 0; policy drop;
       ct state established,related accept
       iif lo accept
       ip saddr 10.0.0.0/8 tcp dport 22 accept
       tcp dport 443 accept
       icmp type echo-request accept
     }
   }
   ```

   `established,related` lets replies to the server's own outbound connections in. Test from inside and outside the 10/8 range, keeping a console session open in case you lock yourself out.

   </details>

4. After a deploy on a RHEL host, nginx returns 403 for every page. Permissions are 644 and the directory is 755. What do you check?

   <details>
   <summary>Solution</summary>

   SELinux labels. `getenforce` (Enforcing), `ls -Z` on the files (probably `user_home_t` or `default_t` because they were moved, not copied, into place), and `ausearch -m AVC -ts recent | audit2why`. Fix with `restorecon -Rv /var/www/html`, or for a non-standard path, `semanage fcontext` then `restorecon`. Change the deploy to copy files or run `restorecon` after.

   </details>

5. Review this line from a script: `os.system("tar czf /backup/" + user_input + ".tgz /data")`. What's the risk and the fix?

   <details>
   <summary>Solution</summary>

   Command injection: `user_input = "x; curl evil | sh; #"` runs arbitrary commands. Use `subprocess.run(["tar", "czf", f"/backup/{name}.tgz", "/data"], check=True)` with no shell, and validate `name` against a strict pattern (for example `^[a-z0-9-]+$`) so it can't contain `/` or `..` either (path traversal).

   </details>

6. A developer pasted an AWS access key in a public GitHub issue 10 minutes ago and deleted it. What do you do, in order?

   <details>
   <summary>Solution</summary>

   Deactivate the key now (deleting the comment doesn't help; bots scrape public content within minutes). Then check CloudTrail for every call made with that key since it was created, with extra attention to the last 10 minutes: new IAM users or keys, instances launched (crypto mining), data read from buckets. Remove anything the attacker created, rotate anything they could have read, then fix the cause (why was there a long-lived key at all?) and write it up blamelessly.

   </details>

## Interview questions

1. What's the difference between hashing, encryption and encoding? `easy`

   <details>
   <summary>Answer</summary>

   Hashing is one-way: you can't get the input back, and it's used for integrity and (with slow, salted functions) password storage. Encryption is reversible with a key: symmetric uses one shared key, asymmetric a public and private pair. Encoding (base64, URL encoding) is a reversible format change with no key, and gives no secrecy at all.

   </details>

2. Walk me through what TLS protects and what it doesn't. `medium`

   <details>
   <summary>Answer</summary>

   It protects data in transit between the two endpoints: confidentiality, integrity, and authentication of the server by its certificate (and the client too with mTLS). It doesn't protect data once it's decrypted at either end, doesn't prove the server is honest (only that it holds the key for that name), doesn't hide the destination IP or, without Encrypted Client Hello, the server name, and gives nothing if the client skips verification (`curl -k`, `verify=False`).

   </details>

3. SELinux is blocking your app. A colleague suggests `setenforce 0`. What do you do instead? `medium`

   <details>
   <summary>Answer</summary>

   Find the denial with `ausearch -m AVC` and `audit2why`. Most are wrong file labels (fix with `restorecon`, or `semanage fcontext` for a custom path), a boolean that needs turning on (`setsebool -P`), or a non-standard port (`semanage port -a`). If you genuinely need a policy change, generate a small module with `audit2allow`, review it, and load it. Permissive mode for one domain (`semanage permissive -a httpd_t`) is a short-term debugging step, not a fix; `setenforce 0` disables protection for the whole host.

   </details>

4. Which OWASP Top 10 categories are most in an SRE's hands? `medium`

   <details>
   <summary>Answer</summary>

   Example answer: Security Misconfiguration (default credentials, open buckets, debug endpoints, missing headers), Software Supply Chain Failures (pinned images and actions, signed artifacts, dependency scanning in CI), Security Logging and Alerting Failures (audit logs shipped off-host with alerts on them), and Mishandling of Exceptional Conditions, where reliability choices like failing open meet security. Broken Access Control also shows up at the infrastructure level: internal admin ports exposed on public load balancers.

   </details>

5. How would you harden a new Linux VM that will run a public web app? `medium`

   <details>
   <summary>Answer</summary>

   Automatic security updates and a reboot plan; SSH by key only, no root login, and not exposed publicly (bastion or session manager); default-deny firewall with only 443 (and 80 for redirects) open, plus cloud security groups; the app running as an unprivileged user with systemd sandboxing; SELinux or AppArmor enforcing; unused packages and services removed; logs and audit events shipped off the box; secrets fetched from a secrets manager via the instance's identity; then a CIS benchmark scan to catch what I missed.

   </details>

6. A scanner reports 400 CVEs in your base image. How do you prioritise? `hard`

   <details>
   <summary>Answer</summary>

   Example answer: First shrink the problem: move to a minimal or distroless base and rebuild, which often removes most of them because the packages aren't needed. Then triage what's left by whether it's known to be exploited (CISA KEV), whether the vulnerable package is actually used at runtime and reachable from input, exposure (internet-facing or internal), and severity. Fix those first with a rebuild, set a policy (block deploys on exploited criticals, SLA by severity for the rest), and keep rebuilding images regularly so fixes arrive without a fire drill.

   </details>

## Checkpoint: you can now

- recognise the OWASP Top 10 categories in infrastructure and code review
- explain hashes, password hashing, symmetric and asymmetric crypto, TLS and certificates, and inspect certs with openssl
- harden a Linux host: patching, SSH, nftables, least privilege, logging
- debug SELinux and AppArmor denials without turning them off
- handle secrets and leaked credentials, and triage vulnerability reports

**Next:** [security and supply chain](../4-staff/security-and-supply-chain.md) at staff depth.
