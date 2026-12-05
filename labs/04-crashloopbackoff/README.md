# Lab 04: CrashLoopBackOff

**Runs on:** kind. **Time:** 30-45 minutes. **Practises:** the CrashLoopBackOff checklist, ConfigMap mounts, probes, why exit codes differ.

## The story

A small API was moved to a new config format. It hasn't served a single request since.

## Start

```bash
./setup.sh
kubectl -n lab-crash get pods -w
```

## Symptoms

- `STATUS` cycles between `Error` and `CrashLoopBackOff`.
- `READY 0/1`.

## Your task

Get the API serving through its Service and staying up. There's more than one problem. Run `./check.sh` when you think you're done; it waits 45 seconds to make sure nothing restarts.

<details>
<summary>Hint 1</summary>

The order that saves time:

```bash
kubectl -n lab-crash describe pod -l app=api     # Last State, exit code, Events
kubectl -n lab-crash logs deploy/api --previous  # what the app said before it died
```

What file does the app expect? What file does the ConfigMap actually create? Check with `kubectl -n lab-crash get configmap api-config -o yaml`.

</details>

<details>
<summary>Hint 2 (after the first fix)</summary>

If it now runs for a few seconds and then restarts, something outside the app is killing it. Look at the Events for probe failures. Compare the port the app listens on with the port each probe checks.

</details>

<details>
<summary>Solution</summary>

**Bug 1: missing config file.** Logs say `fatal: config file /etc/api/config.json not found` and the exit code is 1. A ConfigMap mounted as a volume creates one file per key, and the key is `settings.json`. Fix it either by renaming the key, or by mapping it with `items`:

```yaml
volumes:
  - name: config
    configMap:
      name: api-config
      items:
        - key: settings.json
          path: config.json
```

**Bug 2: liveness probe on the wrong port.** Once the config loads, the app listens on 8080 and goes Ready, but the liveness probe checks port 8000. Events show `Liveness probe failed: ... connect: connection refused`, and the kubelet restarts the container.

Notice the exit code is now 137, not 1. The kubelet sends SIGTERM first, but the Python process is PID 1 in its container, and PID 1 ignores signals it hasn't installed a handler for. So it never exits on SIGTERM, and after the 30-second grace period the kubelet sends SIGKILL. That's also why each restart takes so long. Real apps should handle SIGTERM, or run under a small init such as `tini`.

Fix: point the liveness probe at 8080. `./solution.sh` applies both fixes with `kubectl patch`. In real life, fix the manifest in Git so the next deploy doesn't undo your patch.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Make the readiness probe fail instead of liveness. What happens to the Service endpoints (`kubectl -n lab-crash get endpointslices`)? Does the pod restart?
- Add a `startupProbe` and explain when you'd need one.
- Related: [Kubernetes first checks](../../interview/cheatsheets/kubernetes-first-checks.md).
