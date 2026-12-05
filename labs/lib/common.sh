#!/usr/bin/env bash
# Shared helpers for the labs. Source this, don't run it.
set -euo pipefail

CLUSTER="${SRE_LABS_CLUSTER:-sre-labs}"

need() {
  for cmd in "$@"; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "missing: $cmd (see labs/README.md)" >&2; exit 1; }
  done
}

# Create the shared kind cluster if it isn't there yet.
ensure_cluster() {
  need docker kind kubectl
  if ! kind get clusters 2>/dev/null | grep -qx "$CLUSTER"; then
    echo "Creating kind cluster '$CLUSTER' (first run takes a minute or two)..."
    kind create cluster --name "$CLUSTER" --config "$(dirname "${BASH_SOURCE[0]}")/kind-config.yaml" --wait 120s
  fi
  kubectl config use-context "kind-$CLUSTER" >/dev/null
}

# Wait until a deployment has at least one pod object (not necessarily ready).
wait_for_pods() {
  local ns="$1" selector="$2"
  for _ in $(seq 1 60); do
    if [ -n "$(kubectl -n "$ns" get pods -l "$selector" -o name 2>/dev/null)" ]; then return 0; fi
    sleep 2
  done
  echo "timed out waiting for pods ($selector) in $ns" >&2
  return 1
}

# After a rollout, wait until only the new pods are left (no terminating ones),
# then print the name of the first one.
settled_pod() {
  local ns="$1" selector="$2"
  for _ in $(seq 1 60); do
    local total live
    total=$(kubectl -n "$ns" get pods -l "$selector" -o name | wc -l)
    live=$(kubectl -n "$ns" get pods -l "$selector" -o jsonpath='{range .items[?(@.metadata.deletionTimestamp)]}x{end}')
    if [ "$total" -ge 1 ] && [ -z "$live" ]; then
      kubectl -n "$ns" get pods -l "$selector" -o jsonpath='{.items[0].metadata.name}'
      return 0
    fi
    sleep 2
  done
  echo "timed out waiting for old pods to go away" >&2
  return 1
}
