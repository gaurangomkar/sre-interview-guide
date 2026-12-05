# Lab 06: Bad deploy and rollback

**Runs on:** kind. **Time:** 30-45 minutes. **Practises:** correlating errors with a deploy, rolling back first, using probes that test the right thing.

## The story

Checkout v2 "with the new payment client" just finished rolling out. The rollout reported success. Within a minute every checkout request fails.

## Start

```bash
./setup.sh
kubectl -n lab-deploy logs deploy/loadgen -f
```

`setup.sh` deploys v1, sends traffic for 20 seconds, then deploys v2.

## Symptoms

- The load generator went from `ok=20 errors=0` to `ok=0 errors=20`.
- `kubectl -n lab-deploy get pods` shows every checkout pod `Running` and `1/1` Ready.

## Your task

1. Confirm the errors line up with the deploy.
2. Stop the bleeding.
3. Work out why Kubernetes let a broken version take all the traffic, and fix that too.
4. Run `./check.sh`, then `./check.sh --hardened`.

<details>
<summary>Hint 1</summary>

```bash
kubectl -n lab-deploy rollout history deploy/checkout
kubectl -n lab-deploy get rs -o wide          # which ReplicaSet is new, and when it was created
kubectl -n lab-deploy run t --rm -it --image=busybox:1.36 -- wget -S -O- http://checkout
```

Don't debug v2 while users are failing. What's the fastest way back to a known good state?

</details>

<details>
<summary>Hint 2</summary>

Look at the readiness probe in the deployment spec. What exactly does it test? Would a server that returns 500 to everything pass it?

</details>

<details>
<summary>Solution</summary>

**Correlate.** `rollout history` shows revision 2, "v2: new payment client". The new ReplicaSet was created right when errors began, and `wget -S` shows `HTTP/1.1 500 Internal Server Error` with body `checkout v2`.

**Mitigate first.** Roll back:

```bash
kubectl -n lab-deploy rollout undo deploy/checkout
kubectl -n lab-deploy rollout status deploy/checkout
```

The load generator goes back to `errors=0` within a few seconds. Note that `rollout history` now shows revisions 2 and 3: the undo re-created revision 1's template as revision 3.

**Why it got through.** The readiness probe is a `tcpSocket` check on port 8080. It only proves something is listening. v2 listens fine and returns 500 to every request, so all pods went Ready, `maxUnavailable: 0` happily replaced every v1 pod, and the rollout reported success.

**Harden.** Use an HTTP probe that exercises the app:

```yaml
readinessProbe:
  httpGet: {path: /, port: 8080}
  periodSeconds: 2
```

`./solution.sh` rolls back and applies this probe. Then try shipping v2 again (apply `checkout-v2.yaml`, or patch the args). The first v2 pod never goes Ready, the rollout stalls, and the three v1 pods keep serving. That's the point of `maxUnavailable: 0` plus a meaningful probe. Undo once you've seen it.

In real life also:

- Put the rollback in Git. `kubectl rollout undo` leaves the manifest in Git saying v2, and kubectl warns that the last-applied annotation is now stale. The next `kubectl apply` or GitOps sync would bring v2 straight back.
- Don't make readiness depend on downstream dependencies, or one slow database marks every pod unready at once. Check the app's own ability to serve.
- Use a canary with automated analysis (Argo Rollouts, Flagger) so a bad version only ever sees a small slice of traffic.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Set `progressDeadlineSeconds: 30` and watch the stalled v2 rollout get marked as failed (`kubectl -n lab-deploy describe deploy checkout`, condition `Progressing=False`).
- Related scenario: [checkout error rate jumped right after a deploy](../../interview/troubleshooting-scenarios.md#2-checkout-error-rate-jumped-right-after-a-deploy).
