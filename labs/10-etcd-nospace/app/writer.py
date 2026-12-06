"""A controller that rewrites one big status object on every reconcile loop.

It stands in for an operator that stores a large blob (think: a 300 KB
ConfigMap or CRD status) and updates it on every reconcile loop. Each update
is a new revision, and etcd keeps every revision until it's compacted.
"""
import base64
import json
import os
import time
import urllib.request

URL = "http://etcd:2379/v3/kv/put"
key = base64.b64encode(b"/registry/configmaps/default/feature-cache").decode()
MODE = "/control/mode"  # "every-loop" (the bug) or "on-change"
last_write = 0.0

while True:
    mode = open(MODE).read().strip() if os.path.exists(MODE) else "every-loop"
    if mode == "on-change" and time.time() - last_write < 30:
        # Fixed controller: the content only really changes about twice a minute.
        time.sleep(0.25)
        continue
    last_write = time.time()
    blob = base64.b64encode(os.urandom(300 * 1024)).decode()
    req = urllib.request.Request(URL, data=json.dumps({"key": key, "value": blob}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            body = r.read().decode()
        print("put ok" if "error" not in body else body[:200], flush=True)
    except Exception as e:  # noqa: BLE001
        msg = e.read().decode()[:200] if hasattr(e, "read") else str(e)
        print("put failed:", msg, flush=True)
    time.sleep(0.25)
