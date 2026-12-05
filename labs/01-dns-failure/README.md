# Lab 01: DNS failure

**Runs on:** kind. **Time:** 30-45 minutes. **Practises:** reading resolver errors, CoreDNS, internal vs external resolution.

## The story

The platform team "moved cluster DNS to the new upstream resolvers" this morning. Since then a service that calls a partner API keeps failing. Internal calls look fine. The app team says "the partner is down". The partner says they're fine.

## Start

```bash
./setup.sh
kubectl -n lab-dns logs deploy/client -f
```

## Symptoms

- `internal backend: OK` on every line.
- `resolve example.com: FAIL` on every line.
- Nothing has crashed and every pod is Running.

## Your task

1. Prove whether this is DNS, the network, or the partner. Do it from inside the cluster.
2. Find what changed and put it back.
3. Run `./check.sh`.

<details>
<summary>Hint 1</summary>

Run a throwaway pod and test name resolution and connectivity separately:

```bash
kubectl -n lab-dns run debug --rm -it --image=busybox:1.36 -- sh
cat /etc/resolv.conf
nslookup backend
nslookup example.com
```

What does the pod use as its nameserver? Who answers for `cluster.local` names, and who answers for everything else?

</details>

<details>
<summary>Hint 2</summary>

Cluster names are answered by CoreDNS's `kubernetes` plugin. Anything else is sent upstream by the `forward` plugin. Look at its config:

```bash
kubectl -n kube-system get configmap coredns -o yaml
kubectl -n kube-system logs -l k8s-app=kube-dns --tail=20
```

</details>

<details>
<summary>Solution</summary>

The `forward` line in the CoreDNS Corefile points at `192.0.2.53`. That's in TEST-NET-1 (RFC 5737), so nothing answers. Internal names never leave CoreDNS, which is why they keep working.

Evidence chain:

1. Pod `/etc/resolv.conf` shows `nameserver 10.96.0.10`, the `kube-dns` Service.
2. `nslookup backend` works, `nslookup example.com` times out. So CoreDNS is up, but upstream resolution is broken.
3. The Corefile has `forward . 192.0.2.53`. CoreDNS logs (with the `errors` plugin on, as it is by default) show the upstream timeouts.

Fix: put `forward . /etc/resolv.conf` back (that makes CoreDNS use the node's resolvers), then restart CoreDNS so it picks up the change immediately:

```bash
kubectl -n kube-system edit configmap coredns     # fix the forward line
kubectl -n kube-system rollout restart deploy/coredns
./check.sh
```

`./solution.sh` does the same thing.

What would have caught it: a synthetic check that resolves an external name from inside the cluster, and a change process where DNS config changes get a second pair of eyes and a canary.

</details>

## Cleanup

```bash
./cleanup.sh
```

This restores the original CoreDNS config and deletes the `lab-dns` namespace.

## Take it further

- Scale CoreDNS to zero (`kubectl -n kube-system scale deploy coredns --replicas=0`). How do the symptoms differ? Scale it back to 2.
- Look up `ndots:5` in the pod's `resolv.conf`. How many queries does `nslookup example.com` actually send? See the [Kubernetes DNS docs](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/).
- Related scenario: [DNS works on the host but not for some clients](../../interview/troubleshooting-scenarios.md#9-dns-works-on-the-host-but-not-for-some-clients-or-the-reverse).
