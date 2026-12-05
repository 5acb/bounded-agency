"""Socket-level check for launcher-authenticated epoch registration.

Run outside restrictive seatbelt environments with:
    PYTHONPATH=. python3 -m toolkit.dogfood.tests.live_registration
"""
from __future__ import annotations

import json
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer, make_server


def post(url: str, body: dict, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Dogfood-Token"] = token
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=2) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:  # 401 for unauthenticated control routes (KM1-KM5)
        return {"status": exc.code, **json.loads(exc.read() or b"{}")}


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        token = "live-test-launcher-token"
        root = "live-registration-root"
        enforcer = Enforcer({}, str(Path(directory) / "records.jsonl"), directory, root,
                            launcher_token=token)
        server = make_server(enforcer, 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            assert post(url + "/register-epoch", {"node": root, "epoch": 0}).get("registered") is not True
            assert post(url + "/register-epoch", {"node": root, "epoch": 0,
                                                   "token": token,
                                                   "launcher": "trusted-launcher"})["registered"] is True
            assert post(url + "/decide", {
                "call_id": "spoof-launcher", "ts": time.time(), "launcher": "attacker",
                "policy_owner": "test", "tree": {"root_id": root, "node_id": root,
                    "parent_id": None, "node_path": [root], "epoch_path": [0],
                    "lease_expires": time.time()+3600}, "channel": "tool", "verb": "fs.read",
                "target": {"system": "fs", "resource": "x", "owner": "self", "environment": "local"},
                "effects": [], "reversible": "none", "credential": "none", "args_digest": "0"*64
            }, token)["outcome"] == "STALE"
            assert post(url + "/stop", {"node": root, "expect_epoch": 0})["status"] == 401
            assert post(url + "/stop", {"node": root, "expect_epoch": 0}, token)["epoch"] == 1
            assert post(url + "/stop", {"node": root, "expect_epoch": 0}, token)["stopped"] is False
            assert post(url + "/register-epoch", {"node": root, "epoch": 1,
                                                   "token": token,
                                                   "launcher": "trusted-launcher"})["registered"] is True
            print("PASS: launcher token and identity gate calls; stop advances epoch; relaunch registration succeeds")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    main()
