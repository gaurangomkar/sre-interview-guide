#!/usr/bin/env bash
# Spoiler. Fixes both problems.
set -euo pipefail
cd "$(dirname "$0")"
source ../lib/common.sh
kubectl config use-context "kind-$CLUSTER" >/dev/null
# 1. The app reads config.json; the ConfigMap key is settings.json.
kubectl -n lab-crash patch deploy api --type=json -p='[
  {"op":"add","path":"/spec/template/spec/volumes/1/configMap/items","value":[{"key":"settings.json","path":"config.json"}]}
]' >/dev/null
# 2. The liveness probe checks port 8000; the app listens on 8080.
kubectl -n lab-crash patch deploy api --type=json -p='[
  {"op":"replace","path":"/spec/template/spec/containers/0/livenessProbe/httpGet/port","value":8080}
]' >/dev/null
kubectl -n lab-crash rollout status deploy/api --timeout=120s
