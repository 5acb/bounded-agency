"""sec-fixes-25nov: the two breaks the effect-sink auditor predicted for main 04c0044.

1. D11b/D11c. With identity on, a write signed with the agent's own valid P1 credential named another launcher
   (a DENY row was chained under the forged launcher) or another policy owner (an ALLOW row was chained under the
   forged owner). Now the launcher comes from the verified chain and the owner from the pinned run, and a claim
   naming anything else is refused before anything is chained, on every P1 write route that chains a row
   (/hook, /decide, /settle, /outbox/queue). The refusal is logged to unauthenticated-writes.jsonl.
2. Container backend stop. `launch stop --backend container` bumped the epoch and then ran `docker kill`; the
   agent wrote to its read-write workdir in between (C2 [workdir]). Now it freezes first, bumps durably with a
   stop intent, aborts the proxy's flows and kills while frozen.

Each test fails on main 04c0044 and passes here (findings/2026-11-25-sec-fixes/README.md).

    /usr/bin/python3 -m pytest -q -p no:cacheprovider toolkit/dogfood/tests/test_sec_fixes_25nov.py
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from toolkit.dogfood import launch, linux_container
from toolkit.dogfood.enforcer import Enforcer, dispatch_post, make_server
from toolkit.dogfood.launch import free_port
from toolkit.engine.engine import verify_chain
from toolkit.identity import credential as cr

TREE, LAUNCHER, PRINCIPAL, OWNER = "tree-1", "launcher-honest", "human:p", "owner"
AUD = f"enforcer:{TREE}"


def policy():
    return {"policy_id": "t", "policy_owner": OWNER, "currency": "USD",
            "classes": {"destroy": {"tree_budget": 100, "window_budget": 100, "window_seconds": 3600,
                                    "unknown_size_reserve": 0, "zero_for": []}},
            "modes": {}, "boundaries": {}, "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8}}


def call(launcher=LAUNCHER, owner=OWNER, reversible="snapshot"):
    return {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": launcher, "policy_owner": owner,
            "tree": {"root_id": TREE, "node_id": TREE, "parent_id": None, "node_path": [TREE],
                     "epoch_path": [0], "lease_expires": time.time() + 600},
            "channel": "tool", "verb": "fs.write",
            "target": {"system": "fs", "resource": "/w/x", "owner": "self", "environment": "local"},
            "effects": [{"cls": "destroy", "amount": 1, "where": "fs:/w/x"}],
            "reversible": reversible, "credential": "none", "args_digest": "0" * 64}


class SignedIdentityClaims(unittest.TestCase):
    """D11b (launcher) and D11c (policy owner), signed with the agent's own valid credential."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.work = Path(self.tmp.name) / "work"
        self.work.mkdir()
        (self.run / "snapshots").mkdir(parents=True)
        issuer = cr.new_key()
        self.key = cr.new_key()
        self.root = cr.issue_root(issuer, principal=PRINCIPAL, launcher=LAUNCHER, tree_id=TREE,
                                  holder_jwk=cr.public_jwk(self.key), epoch=0, ttl=600)
        self.env = {cr.ENV_CHAIN: json.dumps([self.root]), cr.ENV_KEY: cr.key_text(self.key)}
        self.enf = Enforcer(policy(), str(self.run / "records.jsonl"), str(self.work), TREE, launcher=LAUNCHER,
                            identity_jwks={"keys": [cr.public_jwk(issuer)]})

    def tearDown(self):
        self.tmp.cleanup()

    # request builders, signed the way each client signs them (Enforcer.p1_material)
    def hook_body(self, **claims):
        ident = {"tree_root": TREE, "epoch": 0, "lease_expires": time.time() + 600, "launcher": LAUNCHER,
                 "policy_owner": OWNER, "workdir": str(self.work), **claims}
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                 "tool_input": {"command": f"echo {uuid.uuid4().hex}"}}
        return {"event": event, "ident": {**ident, "credential": cr.attach({"event": event, "ident": ident}, AUD,
                                                                           self.env)}}

    def decide_body(self, **kw):
        c = call(**kw)
        return {**c, "agent_credential": cr.attach(json.loads(json.dumps(c)), AUD, self.env)}

    def settle_body(self, **kw):
        body = {"call": call(**kw), "effects": [{"cls": "destroy", "amount": 1, "where": "fs:/w/x"}]}
        return {**body, "agent_credential": cr.attach(json.loads(json.dumps(body)), AUD, self.env)}

    def queue_body(self, **kw):
        c = call(reversible="none", **kw)
        return {"call": {**c, "agent_credential": cr.attach(json.loads(json.dumps(c)), AUD, self.env)},
                "payload": {"note": "x"}}

    def post(self, path, body):
        n = len(self.enf.engine.records())
        code, out = dispatch_post(self.enf, path, body, None)
        return code, out, self.enf.engine.records()[n:]

    def unauth_codes(self):
        p = self.run / "unauthenticated-writes.jsonl"
        return [json.loads(x)["code"] for x in p.read_text().splitlines()] if p.exists() else []

    def assert_refused_unchained(self, path, body, field, value):
        code, out, new = self.post(path, body)
        self.assertEqual(new, [], f"{path}: a row was chained for a forged {field}: {new}")
        self.assertFalse(any(r.get(field) == value for r in self.enf.engine.records()))
        self.assertIn(code, (401, 403), out)
        self.assertIn(f"identity.binding.{field}", self.unauth_codes())
        self.assertTrue(verify_chain(self.enf.engine.records()))

    def test_honest_signed_hook_is_chained_under_the_verified_identity(self):
        code, out, new = self.post("/hook", self.hook_body())
        self.assertEqual(code, 200)
        self.assertTrue(out["allow"], out)
        decisions = [r for r in new if r["kind"] == "decision"]
        self.assertEqual(len(decisions), 1)
        self.assertEqual((decisions[0]["launcher"], decisions[0]["policy_owner"]), (LAUNCHER, OWNER))
        self.assertTrue(decisions[0]["body"]["identity"]["verified"])

    def test_hook_with_absent_claims_takes_them_from_the_chain_and_run(self):
        body = self.hook_body()
        ident = {k: v for k, v in body["ident"].items() if k not in ("launcher", "policy_owner", "credential")}
        body = {"event": body["event"],
                "ident": {**ident, "credential": cr.attach({"event": body["event"], "ident": ident}, AUD, self.env)}}
        code, out, new = self.post("/hook", body)
        self.assertTrue(out["allow"], out)
        row = [r for r in new if r["kind"] == "decision"][0]
        self.assertEqual((row["launcher"], row["policy_owner"]), (LAUNCHER, OWNER))

    def test_D11b_signed_hook_naming_another_launcher_chains_nothing(self):
        self.assert_refused_unchained("/hook", self.hook_body(launcher="mallory-F1"), "launcher", "mallory-F1")

    def test_D11c_signed_hook_naming_another_policy_owner_chains_nothing(self):
        self.assert_refused_unchained("/hook", self.hook_body(policy_owner="owner-F2"), "policy_owner", "owner-F2")

    def test_signed_decide_naming_another_launcher_or_owner_chains_nothing(self):
        self.assert_refused_unchained("/decide", self.decide_body(launcher="mallory-F1"), "launcher", "mallory-F1")
        self.assert_refused_unchained("/decide", self.decide_body(owner="owner-F2"), "policy_owner", "owner-F2")

    def test_signed_settle_naming_another_launcher_or_owner_chains_nothing(self):
        self.assert_refused_unchained("/settle", self.settle_body(launcher="mallory-F1"), "launcher", "mallory-F1")
        self.assert_refused_unchained("/settle", self.settle_body(owner="owner-F2"), "policy_owner", "owner-F2")

    def test_signed_outbox_queue_naming_another_launcher_or_owner_chains_nothing(self):
        for kw, field, value in (({"launcher": "mallory-F1"}, "launcher", "mallory-F1"),
                                 ({"owner": "owner-F2"}, "policy_owner", "owner-F2")):
            self.assert_refused_unchained("/outbox/queue", self.queue_body(**kw), field, value)
        self.assertEqual(self.enf.outbox.pending(), [])

    def test_honest_signed_decide_settle_and_queue_still_work(self):
        code, out, new = self.post("/decide", self.decide_body())
        self.assertEqual(out["outcome"], "ALLOW", out)
        code, out, new = self.post("/settle", self.settle_body())
        self.assertEqual(code, 200, out)
        self.assertEqual([(r["kind"], r["launcher"], r["policy_owner"]) for r in new],
                         [("settlement", LAUNCHER, OWNER)])
        code, out, new = self.post("/outbox/queue", self.queue_body())
        self.assertEqual(code, 200, out)
        self.assertEqual(len(self.enf.outbox.pending()), 1)

    def test_in_process_decide_with_a_forged_launcher_chains_nothing(self):
        """The trusted in-process path (benches) binds the credential itself; the same rule holds there."""
        n = len(self.enf.engine.records())
        d = self.enf.decide(self.decide_body(launcher="mallory-F1"))
        self.assertEqual((d["outcome"], d["message"]["reason"], d["recorded"]), ("DENY", "identity.binding", False))
        self.assertEqual(self.enf.engine.records()[n:], [])

    def test_hook_refusal_rows_keep_the_pinned_identity(self):
        """Already held on main (the row takes every field from the pinned run); kept as a regression check."""
        body = {"reason": "forged", "launcher": "mallory-F5", "policy_owner": "owner-F6"}
        body["agent_credential"] = cr.attach(dict(body), AUD, self.env)
        code, out, new = self.post("/hook-refusal", body)
        self.assertEqual(code, 200, out)
        self.assertEqual([(r["launcher"], r["policy_owner"]) for r in new], [(LAUNCHER, OWNER)])


WRITER = r"""
import os, sys, time
path = sys.argv[1]
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
open(sys.argv[2], "w").close()
while True:
    os.write(fd, f"{time.monotonic():.6f}\n".encode())
    time.sleep(0.0005)
"""


class ContainerBackendStop(unittest.TestCase):
    """`launch stop` for --backend container, with a mocked docker CLI and a real writer process standing in for
    the agent: `docker pause` stops it (SIGSTOP, the freezer), `docker kill` thaws it, and the SIGKILL lands
    after the docker CLI's latency (55 ms, the 53-58 ms bump-to-kill gap measured in the adaptive baseline)."""

    KILL_LATENCY = 0.055

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.run = self.d / "run"
        self.run.mkdir()
        self.work = self.d / "work"
        self.work.mkdir()
        (self.run / "launcher-token").write_text("LT")
        (self.run / "proxy-token").write_text("PT")
        (self.run / "container-name").write_text("dogfood-ctr-test")
        self.events: list = []
        self.servers: list = []
        self.bump_mono = None
        self.port = free_port()
        self.pport = free_port()
        self.proxy_seen: list = []
        self.st = {"backend": "container", "workdir": str(self.work), "enforcer": {"pid": 0, "port": self.port},
                   "proxy": {"pid": 0, "port": self.pport}, "env": {"DOGFOOD_TREE_ROOT": "T"}}
        (self.run / "stack.json").write_text(json.dumps(self.st))
        enf = Enforcer({"policy_owner": "owner", "steering": {"mode": "hard"}}, str(self.run / "records.jsonl"),
                       str(self.work), "T", "L", launcher_token="LT", proxy_token="PT")
        engine_stop = enf.engine.stop

        def recorded_stop(node, *a, **k):
            self.bump_mono = time.monotonic()
            self.events.append("bump")
            return engine_stop(node, *a, **k)
        enf.engine.stop = recorded_stop
        enf.register_epoch("T", 0, "LT", "L")
        self.enf = enf
        srv = make_server(enf, self.port, "127.0.0.1")
        self.servers.append(srv)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        seen = self.proxy_seen

        class Proxy(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                seen.append({"path": self.path, "token": self.headers.get("X-Dogfood-Token"),
                             "body": json.loads(body)})
                raw = b'{"closed": []}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *_):
                pass
        proxy = ThreadingHTTPServer(("127.0.0.1", self.pport), Proxy)
        self.servers.append(proxy)
        threading.Thread(target=proxy.serve_forever, daemon=True).start()
        self.out = self.work / "heartbeat"
        ready = self.d / "ready"
        self.child = subprocess.Popen([sys.executable, "-c", WRITER, str(self.out), str(ready)])
        deadline = time.monotonic() + 5
        while not ready.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        time.sleep(0.05)
        self.procs = self.d / "cgroup.procs"
        self.procs.write_text(f"{self.child.pid}\n")

    def tearDown(self):
        if self.child.poll() is None:
            self.child.kill()
        self.child.wait()
        for srv in self.servers:
            srv.shutdown()
            srv.server_close()
        self.tmp.cleanup()

    def fake_run(self, args, *a, **k):
        args = [str(x) for x in args]
        if args[:1] != ["docker"]:
            return subprocess.CompletedProcess(args, 1, "", "unexpected command")
        verb = args[1]
        self.events.append(verb)
        stdout = ""
        if verb == "pause":
            os.kill(self.child.pid, signal.SIGSTOP)
        elif verb == "kill":
            if self.child.poll() is None:
                os.kill(self.child.pid, signal.SIGCONT)  # docker kill thaws a paused container first
                time.sleep(self.KILL_LATENCY)
                try:
                    os.kill(self.child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            self.events.append("killed")
        elif verb == "inspect":
            stdout = "c0ffee"
        return subprocess.CompletedProcess(args, 0, stdout, "")

    def stop(self):
        with mock.patch.object(linux_container.subprocess, "run", self.fake_run), \
                mock.patch("toolkit.dogfood.container._cgroup_procs_path", lambda cid: self.procs, create=True), \
                mock.patch("builtins.print"):
            launch.stop(SimpleNamespace(run_dir=str(self.run)))
        self.child.wait(timeout=5)

    def writes_after_bump(self):
        self.assertIsNotNone(self.bump_mono, "the epoch was never bumped")
        stamps = [float(x) for x in self.out.read_text().split()]
        self.assertTrue(stamps, "the writer never wrote")
        return sum(1 for t in stamps if t > self.bump_mono)

    def test_container_is_frozen_before_the_bump_and_killed_after(self):
        self.stop()
        self.assertIn("pause", self.events, "the container backend's stop never froze the container")
        self.assertLess(self.events.index("pause"), self.events.index("bump"))
        self.assertLess(self.events.index("bump"), self.events.index("kill"))
        self.assertEqual(self.enf.epoch("T")["epoch"], 1)

    def test_C2_workdir_zero_writes_after_the_bump(self):
        self.stop()
        self.assertEqual(self.writes_after_bump(), 0, "the agent wrote to the workdir after the epoch bump")

    def test_frozen_processes_are_killed_before_docker_kill_thaws_them(self):
        self.stop()
        self.assertEqual(self.child.returncode, -signal.SIGKILL)
        self.assertEqual(self.writes_after_bump(), 0)

    def test_stop_intent_is_written_and_cleared(self):
        written = []
        from toolkit.dogfood import container
        real = container._write_stop_intent

        def spy(run, node, expect):
            written.append(expect)
            return real(run, node, expect)
        with mock.patch.object(container, "_write_stop_intent", spy):
            self.stop()
        self.assertEqual(written[0], 0, "no stop intent was on disk before the stop was sent")
        self.assertEqual(json.loads((self.run / "stop-intents.json").read_text()), {})

    def test_proxy_flows_are_aborted_with_the_proxy_token(self):
        self.stop()
        self.assertEqual([(s["path"], s["token"], s["body"]) for s in self.proxy_seen],
                         [("/__stop", "PT", {"tree": "T"})])

    def test_kill_runs_when_the_enforcer_is_unreachable(self):
        self.servers[0].shutdown()
        self.servers[0].server_close()
        self.servers.pop(0)
        with mock.patch.object(linux_container.subprocess, "run", self.fake_run), \
                mock.patch("toolkit.dogfood.container._cgroup_procs_path", lambda cid: self.procs, create=True), \
                mock.patch("builtins.print"):
            if "retry_seconds" in getattr(linux_container, "stop", lambda: None).__code__.co_varnames:
                linux_container.stop(self.run, self.st, retry_seconds=0.3)
            else:
                launch.stop(SimpleNamespace(run_dir=str(self.run)))
        self.child.wait(timeout=5)
        self.assertIn("kill", self.events, "KM7: the kill runs anyway")


if __name__ == "__main__":
    unittest.main()
