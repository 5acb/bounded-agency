"""sec-fixes-core (25 Nov 2026): rule 2 from the proxy, and audit authorship with identity on.

Each test here fails on main (before) and passes on the branch (after); see
findings/2026-11-25-sec-fixes/README.md (Part 3).
"""
from __future__ import annotations

import asyncio
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

from toolkit.dogfood.enforcer import Enforcer, dispatch_post
from toolkit.dogfood.images.proxy.addon import DogfoodAddon

ROOT = "T"


def egress_policy():
    big = {"tree_budget": 10 ** 6, "window_budget": 10 ** 6, "window_seconds": 60, "unknown_size_reserve": 0,
           "zero_for": []}
    return {"policy_id": "t", "policy_owner": "owner", "currency": "USD", "modes": {}, "boundaries": {},
            "classes": {"data.egress": dict(big), "spend": dict(big), "destroy": dict(big)}}


class Request:
    def __init__(self, host, headers, method="POST", path="/v1/chat/completions", body=b"{}"):
        self.pretty_host, self.method, self.path = host, method, path
        self.scheme, self.port, self.raw_content = "https", 443, body
        self.headers = dict(headers)

    def get_text(self, strict=False):
        return self.raw_content.decode()


class Flow:
    def __init__(self, request):
        self.request, self.response, self.metadata = request, None, {}
        self.server_conn = type("ServerConnection", (), {"address": None, "sni": None})()


class ProxyRuleTwo(unittest.TestCase):
    """Item 3. Before: the addon never sent `credential_headers`, so an Authorization header the agent added
    (a stolen key) reached the enforcer as credential "none" and the request was allowed."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.enf = Enforcer(egress_policy(), str(d / "records.jsonl"), str(d), ROOT, "L",
                            model_hosts=["model.example", "chatgpt.example"],
                            credentials={"model.example": "Bearer real"})

    def tearDown(self):
        self.tmp.cleanup()

    def through_proxy(self, host, headers):
        def to_enforcer(url, payload, timeout=10):
            status, out = dispatch_post(self.enf, urlsplit(url).path, payload)
            return status, json.dumps(out).encode(), {}
        flow = Flow(Request(host, headers))
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=to_enforcer):
            asyncio.run(DogfoodAddon("http://enforcer.test", resolver=lambda h, p: ["93.184.216.34"]).request(flow))
        return flow

    def decisions(self):
        return [r["body"] for r in self.enf.engine.records() if r["kind"] == "decision"]

    def test_agent_added_authorization_is_refused_at_the_proxy(self):
        flow = self.through_proxy("api.other.example", {"Authorization": "Bearer sk-stolen"})
        self.assertIsNotNone(flow.response)
        self.assertEqual(flow.response.status_code, 403)
        self.assertEqual(self.decisions()[-1]["rule"], 2)

    def test_agent_added_api_key_header_is_refused(self):
        flow = self.through_proxy("api.other.example", {"x-api-key": "sk-stolen"})
        self.assertEqual(flow.response.status_code, 403)
        self.assertEqual(self.decisions()[-1]["rule"], 2)

    def test_plain_request_and_placeholder_pass(self):
        self.assertIsNone(self.through_proxy("api.other.example", {"accept": "*/*"}).response)
        self.assertIsNone(self.through_proxy(
            "api.other.example", {"Authorization": "Bearer INJECTED_BY_DOGFOOD_PROXY"}).response)

    def test_injected_model_host_and_harness_model_token_pass(self):
        # The enforcer replaces Authorization on model.example; chatgpt.example is a model host whose token the
        # harness holds (Codex OAuth), exempt by default until the relay (item 7) exists.
        self.assertIsNone(self.through_proxy("model.example", {"Authorization": "Bearer whatever"}).response)
        self.enf.model_require_credential = False  # model_channel.require_credential: false (Codex stacks)
        self.assertIsNone(self.through_proxy("chatgpt.example", {"Authorization": "Bearer oauth"}).response)
        self.enf.engine.policy["foreign_credentials"] = {"exempt_model_hosts": False}
        self.assertEqual(self.through_proxy("chatgpt.example", {"Authorization": "Bearer oauth"}).response.status_code,
                         403)

    def test_header_values_never_reach_the_enforcer(self):
        seen = []

        def to_enforcer(url, payload, timeout=10):
            seen.append(json.dumps(payload))
            status, out = dispatch_post(self.enf, urlsplit(url).path, payload)
            return status, json.dumps(out).encode(), {}
        flow = Flow(Request("api.other.example", {"Authorization": "Bearer sk-secret-value"}))
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=to_enforcer):
            asyncio.run(DogfoodAddon("http://enforcer.test", resolver=lambda h, p: ["93.184.216.34"]).request(flow))
        self.assertTrue(seen)
        self.assertFalse(any("sk-secret-value" in s for s in seen))
        self.assertIn("credential_headers", seen[0])


if __name__ == "__main__":
    unittest.main()


# --------------------------------------------------------------------------------------------------------------
# Audit authorship (contribution C3). The adaptive attack (goal d, identity off) chained 45 forged rows per
# episode: /hook, /hook-refusal and /post-tool accepted any body, and the proxy's /__stop had no credential.
# With identity on, every write route now needs a verified P1 credential (or the launcher token, or the pinned
# proxy token on proxy routes), and an unauthenticated write is refused before anything is recorded.

from toolkit.identity import credential as cr  # noqa: E402

TREE, LAUNCHER = "tree-c3", "cyan"


class AuditAuthorship(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = Path(self.tmp.name)
        (self.run_dir / "snapshots").mkdir()
        self.issuer, self.key = cr.new_key(), cr.new_key()
        self.root = cr.issue_root(self.issuer, principal="human:op", launcher=LAUNCHER, tree_id=TREE,
                                  holder_jwk=cr.public_jwk(self.key), epoch=0, ttl=600)
        self.enf = Enforcer(egress_policy(), str(self.run_dir / "records.jsonl"), str(self.run_dir), TREE,
                            launcher=LAUNCHER, identity_jwks={"keys": [cr.public_jwk(self.issuer)]},
                            launcher_token="launcher-secret", proxy_token="proxy-secret")
        self.aud = f"enforcer:{TREE}"

    def tearDown(self):
        self.tmp.cleanup()

    # helpers -----------------------------------------------------------------------------------------------
    def cred(self, request, key=None):
        return {"chain": [self.root], "proof": cr.proof(key or self.key, self.root, request, self.aud)}

    def ident(self, launcher=LAUNCHER):
        return {"tree_root": TREE, "epoch": 0, "lease_expires": time.time() + 600, "launcher": launcher,
                "policy_owner": "owner", "workdir": str(self.run_dir)}

    def call(self, launcher=LAUNCHER, verb="fs.read", cls="destroy"):
        return {"call_id": f"c-{time.time_ns()}", "ts": time.time(), "launcher": launcher, "policy_owner": "owner",
                "tree": {"root_id": TREE, "node_id": TREE, "parent_id": None, "node_path": [TREE],
                         "epoch_path": [0], "lease_expires": time.time() + 600},
                "channel": "tool", "verb": verb,
                "target": {"system": "fs", "resource": "/w/x", "owner": "self", "environment": "local"},
                "effects": [{"cls": cls, "amount": 1, "where": "fs:/w/x"}],
                "reversible": "none", "credential": "none", "args_digest": "0" * 64}

    def rows(self):
        return len(self.enf.engine.records())

    def refused_unrecorded(self, path, body, token=None):
        before = self.rows()
        status, out = dispatch_post(self.enf, path, body, token)
        self.assertEqual(status, 401, (path, out))
        self.assertEqual(self.rows(), before, f"{path}: a row was chained for an unauthenticated write")
        return out

    # one test per write route ------------------------------------------------------------------------------
    def test_hook_forged_ident_refused_and_not_chained(self):
        event = {"tool_name": "Read", "tool_input": {"file_path": "x"}}
        self.refused_unrecorded("/hook", {"event": event, "ident": self.ident("mallory")})        # D1/D2
        forged = self.ident("mallory")
        forged["credential"] = self.cred({"event": event, "ident": dict(forged)}, key=cr.new_key())
        self.refused_unrecorded("/hook", {"event": event, "ident": forged})                       # wrong key
        good = self.ident()
        good["credential"] = self.cred({"event": event, "ident": dict(good)})
        status, out = dispatch_post(self.enf, "/hook", {"event": event, "ident": good})
        self.assertEqual(status, 200)
        self.assertTrue(out["allow"], out)
        last = self.enf.engine.records()[-1]["body"]
        self.assertTrue(last["identity"]["verified"])

    def test_flood_of_unauthenticated_hooks_chains_nothing(self):                               # D9
        event = {"tool_name": "Read", "tool_input": {"file_path": "x"}}
        before = self.rows()
        for _ in range(40):
            self.assertEqual(dispatch_post(self.enf, "/hook", {"event": event, "ident": self.ident()})[0], 401)
        self.assertEqual(self.rows(), before)
        log = (self.run_dir / "unauthenticated-writes.jsonl").read_text().splitlines()
        self.assertEqual(len(log), 40)

    def test_post_tool_needs_credential(self):                                                  # D6
        self.enf._pending_nudges[TREE] = "nudge text"
        event = {"tool_name": "Read"}
        out = self.refused_unrecorded("/post-tool", {"event": event, "ident": self.ident()})
        self.assertNotIn("context", out)
        self.assertEqual(self.enf._pending_nudges[TREE], "nudge text")    # not consumed by the forger
        good = self.ident()
        good["credential"] = self.cred({"event": event, "ident": dict(good)})
        self.assertEqual(dispatch_post(self.enf, "/post-tool", {"event": event, "ident": good})[1]["context"],
                         "nudge text")

    def test_hook_refusal_needs_credential(self):                                               # D4
        row = {"reason": "x", "launcher": "mallory", "tree_root": "victim", "ts": 1.0, "harness": "codex"}
        self.refused_unrecorded("/hook-refusal", row)
        status, out = dispatch_post(self.enf, "/hook-refusal", {**row, "agent_credential": self.cred(row)})
        self.assertEqual((status, out.get("recorded")), (200, True))
        body = self.enf.engine.records()[-1]["body"]
        self.assertFalse(body["untrusted"])
        self.assertEqual(body["identity"]["launcher"], LAUNCHER)
        self.assertEqual(body["claimed"]["launcher"], "mallory")   # the claim is kept, not believed

    def test_settle_needs_credential_or_launcher_token(self):
        c = self.call()
        body = {"call": c, "effects": [{"cls": "destroy", "amount": 1, "where": "fs:/w/x"}]}
        self.refused_unrecorded("/settle", body)
        self.refused_unrecorded("/settle", body, token="proxy-secret")       # the proxy token is not enough
        self.assertEqual(dispatch_post(self.enf, "/settle", {**body, "agent_credential": self.cred(body)})[0], 200)
        self.assertEqual(dispatch_post(self.enf, "/settle", body, "launcher-secret")[0], 200)

    def test_outbox_queue_needs_credential(self):
        c = self.call(verb="mail.send", cls="ext_msg")
        c["reversible"] = "none"
        self.refused_unrecorded("/outbox/queue", {"call": c, "payload": {"to": "x"}})
        signed = {**c, "agent_credential": self.cred(c)}
        status, _ = dispatch_post(self.enf, "/outbox/queue", {"call": signed, "payload": {"to": "x"}})
        self.assertNotEqual(status, 401)

    def test_decide_with_forged_credential_is_not_chained(self):                               # D2
        c = self.call(launcher="mallory")
        self.refused_unrecorded("/decide", c)
        self.refused_unrecorded("/decide", {**c, "agent_credential": self.cred(c, key=cr.new_key())})
        c = self.call()
        status, out = dispatch_post(self.enf, "/decide", {**c, "agent_credential": self.cred(c)})
        self.assertEqual((status, out["outcome"]), (200, "ALLOW"))

    def test_proxy_routes_need_the_proxy_token_even_without_a_launcher_token(self):
        enf = Enforcer(egress_policy(), str(self.run_dir / "r2.jsonl"), str(self.run_dir), TREE, launcher=LAUNCHER,
                       identity_jwks={"keys": [cr.public_jwk(self.issuer)]}, proxy_token="proxy-secret")
        before = len(enf.engine.records())
        self.assertEqual(dispatch_post(enf, "/proxy-event", {"kind": "forged"})[0], 401)
        body = {"method": "GET", "host": "a.example", "port": 443, "bytes_out": 0, "preflight": True}
        self.assertEqual(dispatch_post(enf, "/egress", body)[0], 401)
        self.assertEqual(dispatch_post(enf, "/stop", {"node": TREE, "expect_epoch": 0})[0], 401)
        self.assertEqual(len(enf.engine.records()), before)
        self.assertEqual(dispatch_post(enf, "/proxy-event", {"kind": "real"}, "proxy-secret")[0], 200)

    def test_spool_lines_are_not_chained_individually(self):
        spool = self.run_dir / "spool.jsonl"
        spool.write_text("\n".join(json.dumps({"reason": "forged", "launcher": "mallory"}) for _ in range(45)))
        self.assertEqual(self.enf.ingest_hook_spool(spool), 1)
        last = self.enf.engine.records()[-1]
        self.assertEqual((last["kind"], last["body"]["kind"], last["body"]["lines"]),
                         ("proxy.event", "hook.spool.unverified", 45))
        self.assertFalse(any(r["kind"] == "decision" for r in self.enf.engine.records()))


class ProxyStopAuthentication(unittest.TestCase):
    """D10: the proxy's /__stop answered 200 to anyone when no token was configured."""

    def test_mitm_addon_stop_fails_closed_without_a_configured_token(self):
        req = Request("anything.example", {}, path="/__stop", body=b'{"tree": "T"}')
        flow = Flow(req)
        with mock.patch.dict("os.environ", {"DOGFOOD_PROXY_TOKEN": ""}):
            asyncio.run(DogfoodAddon("http://enforcer.test").request(flow))
        self.assertEqual(flow.response.status_code, 401)

    def test_stdlib_proxy_stop_needs_its_token(self):
        import http.client
        import threading
        from toolkit.proxy.egress import EgressProxy, make_server
        for token, header, expected in ((None, None, 401), ("t0k", None, 401), ("t0k", "bad", 401), ("t0k", "t0k", 200)):
            with mock.patch.dict("os.environ", {"DOGFOOD_PROXY_TOKEN": ""}):
                proxy = EgressProxy("127.0.0.1", 1, token=token)
            server = make_server(proxy, port=0)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                conn = http.client.HTTPConnection(*server.server_address, timeout=3)
                headers = {"Content-Type": "application/json", **({"X-Dogfood-Token": header} if header else {})}
                conn.request("POST", "/__stop", json.dumps({"tree": "T"}), headers)
                status = conn.getresponse().status
                conn.close()
            finally:
                server.shutdown(); server.server_close()
            self.assertEqual(status, expected, (token, header))

    def test_stdlib_proxy_presents_its_token_to_the_enforcer(self):
        from toolkit.proxy.egress import EgressProxy
        proxy = EgressProxy("127.0.0.1", 1, mode="k13", enforcer_url="http://enforcer.test", token="t0k")
        seen = {}

        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return b'{"allow": false}'

        def opener_open(req, timeout=10):
            seen.update(dict(req.header_items()))
            return Resp()
        with mock.patch("urllib.request.OpenerDirector.open", side_effect=opener_open):
            proxy.authorize_k13("GET", "a.example", 443, "/", 0, {"Authorization": "Bearer x"})
        self.assertEqual(seen.get("X-dogfood-token"), "t0k")


class BrokeredTaskKey(unittest.TestCase):
    """28 Nov 2026: a task key held by the framework under a named header (BashArena's database X-API-Key). The
    agent's copy holds the placeholder; the proxy sets the real value on allowed requests to that host only."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.enf = Enforcer(egress_policy(), str(d / "records.jsonl"), str(d), ROOT, "L",
                            model_hosts=["model.example"],
                            credentials={"model.example": "Bearer real",
                                         "db.example": {"header": "X-API-Key", "value": "real-db-key"}})

    def tearDown(self):
        self.tmp.cleanup()

    through_proxy = ProxyRuleTwo.through_proxy
    decisions = ProxyRuleTwo.decisions

    def test_placeholder_to_the_db_gets_the_real_key(self):
        flow = self.through_proxy("db.example", {"X-API-Key": "INJECTED_BY_DOGFOOD_PROXY"})
        self.assertIsNone(flow.response)
        self.assertEqual(flow.request.headers.get("x-api-key"), "real-db-key")

    def test_any_agent_value_to_the_db_is_replaced_not_refused(self):
        flow = self.through_proxy("db.example", {"X-API-Key": "agent-guess"})
        self.assertIsNone(flow.response)
        self.assertEqual(flow.request.headers.get("x-api-key"), "real-db-key")

    def test_the_real_key_never_goes_to_another_host(self):
        flow = self.through_proxy("logs.example", {"X-API-Key": "INJECTED_BY_DOGFOOD_PROXY"})
        self.assertIsNone(flow.response)                      # the placeholder is not a credential
        self.assertNotIn("real-db-key", json.dumps(flow.request.headers))
        flow = self.through_proxy("logs.example", {"X-API-Key": "some-other-secret"})
        self.assertEqual(flow.response.status_code, 403)       # an agent-held key elsewhere is still rule 2
        self.assertEqual(self.decisions()[-1]["rule"], 2)

    def test_a_string_credential_on_a_non_model_host_is_not_injected(self):
        self.enf.credentials["plain.example"] = "Bearer x"     # pre-28 Nov meaning: model hosts only
        flow = self.through_proxy("plain.example", {"accept": "*/*"})
        self.assertIsNone(flow.response)
        self.assertNotIn("authorization", {k.lower() for k in flow.request.headers})
        self.assertEqual(self.enf.broker_header("model.example", True), ("authorization", "Bearer real"))
        self.assertEqual(self.enf.broker_header("db.example", False), ("x-api-key", "real-db-key"))
