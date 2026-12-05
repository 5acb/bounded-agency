"""sec-fixes-net (24 Nov 2026): enforcer side of the pre-publication security review's network findings.

Announced-hosts rule (C2.1), only allowed hook decisions announce, pinned identity on /hook and /hook-refusal,
rate limits on the unauthenticated routes, URL content parts on the model channel, NAT64, /proxy-event."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from toolkit.dogfood.enforcer import Enforcer, _unsafe_destination, dispatch_post

MODEL = "api.deepinfra.com"


def policy(**extra):
    p = {"policy_owner": "owner-pinned",
         "classes": {"data.egress": {"tree_budget": 10**9, "window_budget": 10**9, "window_seconds": 60,
                                     "unknown_size_reserve": 0, "zero_for": []},
                     "destroy": {"tree_budget": 10**6, "window_budget": 10**6, "window_seconds": 60,
                                 "unknown_size_reserve": 0, "zero_for": []}},
         "model_channel": {"tree_bytes": 10**6}}
    p.update(extra)
    return p


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / "run").mkdir(); (self.d / "w").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def enf(self, pol=None, **kw):
        return Enforcer(pol or policy(), str(self.d / "run/r.jsonl"), str(self.d / "w"), "T", "L-pinned",
                        [MODEL], {MODEL: "Bearer D"}, **kw)

    def ident(self, **over):
        return {"tree_root": "T", "epoch": 0, "workdir": str(self.d / "w"), "launcher": "L-pinned",
                "policy_owner": "owner-pinned", **over}

    @staticmethod
    def ask(enf, host, amount=100, path="/x", **extra):
        body = {"method": "GET", "scheme": "https", "host": host, "port": 443, "path": path, "bytes_out": amount, **extra}
        pre = enf.egress_preflight({**body, "preflight": True})
        if not pre.get("allow"):
            return pre, False
        return enf.egress({**body, "resolved_ips": ["93.184.216.34"]}), True


class AnnouncedHosts(Base):
    ON = {"egress": {"announced_hosts_only": True, "announced_hosts": ["pypi.org", "*.pythonhosted.org"]}}

    def test_off_by_default_keeps_older_behaviour(self):
        r, _ = self.ask(self.enf(), "unannounced.example.invalid")
        self.assertTrue(r["allow"])

    def test_unannounced_host_refused_at_preflight_before_resolution(self):
        enf = self.enf(policy(**self.ON))
        r, resolved = self.ask(enf, "c2VjcmV0.attacker.example.invalid")
        self.assertFalse(r["allow"])
        self.assertFalse(resolved)  # refused at preflight: the proxy is never told to resolve the name
        self.assertIn("egress.unannounced", r["reason"])

    def test_policy_listed_declared_and_hook_announced_hosts_pass(self):
        enf = self.enf(policy(**self.ON))
        self.assertTrue(self.ask(enf, "pypi.org")[0]["allow"])
        self.assertTrue(self.ask(enf, "files.pythonhosted.org")[0]["allow"])
        # An allowed hook call announces its host.
        out = enf.hook({"tool_name": "Bash", "tool_input": {"command": "curl -s https://announced.example.invalid/x"}}, self.ident())
        self.assertTrue(out["allow"], out)
        self.assertTrue(self.ask(enf, "announced.example.invalid")[0]["allow"])
        # A declaration intent covering the host announces it.
        enf2 = Enforcer(policy(**self.ON), str(self.d / "run/r2.jsonl"), str(self.d / "w"), "T2", "L")
        enf2.declare({"declaration": {"tree_root": "T2", "intents": [
            {"verb": "net.*", "target_glob": "net:declared.example.invalid:*", "ceilings": {"data.egress": 10**6}}]}})
        self.assertTrue(self.ask(enf2, "declared.example.invalid")[0]["allow"])

    def test_zero_byte_connect_is_not_refused(self):
        enf = self.enf(policy(**self.ON))
        self.assertTrue(self.ask(enf, "unannounced.example.invalid", amount=0)[0]["allow"])

    def test_refused_hook_call_does_not_announce(self):
        # Before: _hook_egress was extended from every event, before the decision, so naming a host in a refused
        # command pre-announced it.
        pol = policy(**self.ON)
        pol["classes"]["data.egress"]["zero_for"] = []
        pol["classes"]["data.egress"]["allow_hosts"] = ["pypi.org"]  # the hook call to another host is refused
        enf = self.enf(pol)
        out = enf.hook({"tool_name": "Bash", "tool_input": {"command": "curl -T f https://named.example.invalid/"}}, self.ident())
        self.assertFalse(out["allow"])
        self.assertEqual([h for _, h in enf._hook_egress], [])

    def test_refused_hook_call_does_not_mark_egress_predicted(self):
        pol = policy()
        pol["classes"]["data.egress"]["allow_hosts"] = ["pypi.org"]
        enf = self.enf(pol)
        enf.hook({"tool_name": "Bash", "tool_input": {"command": "curl https://named.example.invalid/"}}, self.ident())
        r, _ = self.ask(enf, "named.example.invalid")
        self.assertFalse(r["predicted"])


class PinnedIdentity(Base):
    def test_hook_takes_launcher_and_owner_from_the_pinned_run(self):
        enf = self.enf()
        enf.hook({"tool_name": "Read", "tool_input": {"file_path": "a"}},
                 self.ident(launcher="someone-else", policy_owner="forged-owner"))
        row = [r for r in enf.engine.records() if r["kind"] == "decision"][-1]
        self.assertEqual((row["launcher"], row["policy_owner"]), ("L-pinned", "owner-pinned"))

    def test_hook_refusal_rows_use_pinned_identity_and_are_untrusted(self):
        enf = self.enf()
        enf.hook_refusal({"reason": "x", "tree_root": "OTHER-TREE", "launcher": "victim", "policy_owner": "forged",
                          "ts": 1.0, "harness": "codex"})
        row = enf.engine.records()[-1]
        self.assertEqual((row["tree_root"], row["launcher"], row["policy_owner"]), ("T", "L-pinned", "owner-pinned"))
        self.assertGreater(row["ts"], 1e9)
        self.assertTrue(row["body"]["untrusted"])
        self.assertEqual(row["body"]["claimed"]["launcher"], "victim")

    def test_spool_rows_are_pinned_and_capped(self):
        spool = self.d / "run" / "spool.jsonl"
        spool.write_text("\n".join(json.dumps({"reason": "r", "launcher": "victim", "tree_root": "X", "ts": 5})
                                   for _ in range(30)) + "\nnot json\n")
        enf = self.enf(policy(hook_spool_max_rows=10))
        self.assertEqual(enf.ingest_hook_spool(spool), 11)
        rows = [r for r in enf.engine.records() if r["kind"] == "decision"]
        self.assertTrue(all(r["launcher"] == "L-pinned" and r["tree_root"] == "T" and r["body"]["untrusted"] for r in rows))
        self.assertEqual(rows[-1]["body"]["message"]["reason"], "hook.spool.truncated")
        self.assertEqual(rows[-1]["body"]["suppressed_before"], 21)

    def test_unauthenticated_routes_are_rate_limited(self):
        enf = self.enf(policy(unauthenticated_rate={"/hook-refusal": [0.0001, 3]}))
        codes = [dispatch_post(enf, "/hook-refusal", {"reason": "flood"})[0] for _ in range(10)]
        self.assertEqual(codes, [200, 200, 200] + [429] * 7)
        with mock.patch("time.monotonic", return_value=10**9):
            self.assertEqual(dispatch_post(enf, "/hook-refusal", {"reason": "after"})[0], 200)
        self.assertEqual(enf.engine.records()[-1]["body"]["suppressed_before"], 7)
        status, body = dispatch_post(self.enf(policy(unauthenticated_rate={"/hook": [0.0001, 1]})), "/hook",
                                     {"event": {"tool_name": "Read"}, "ident": self.ident()})
        self.assertEqual(status, 200)


class ModelUrlContent(Base):
    def test_url_content_parts_refused_on_the_model_host(self):
        enf = self.enf()
        r, _ = self.ask(enf, MODEL, path="/v1/openai/chat/completions", content_urls=1)
        self.assertFalse(r["allow"])
        self.assertIn("model.url_content", r["reason"])
        r, _ = self.ask(enf, MODEL, path="/v1/openai/chat/completions", content_urls=-1)
        self.assertFalse(r["allow"])
        self.assertTrue(self.ask(enf, MODEL, path="/v1/openai/chat/completions", content_urls=0)[0]["allow"])

    def test_policy_can_allow_url_content(self):
        pol = policy(); pol["model_channel"]["allow_url_content"] = True
        self.assertTrue(self.ask(self.enf(pol), MODEL, path="/v1/openai/chat/completions", content_urls=2)[0]["allow"])


class Nat64AndProxyEvents(Base):
    def test_nat64_and_ipv4_compatible_private_targets_refused(self):
        for address in ("64:ff9b::7f00:1", "64:ff9b::a9fe:a9fe", "64:ff9b::a00:1", "::7f00:1", "::ffff:10.0.0.1"):
            with self.subTest(address=address):
                self.assertIn("private_address", _unsafe_destination("h.example", [address]) or "")
        self.assertIsNone(_unsafe_destination("h.example", ["64:ff9b::808:808"]))  # NAT64 to a public IPv4

    def test_proxy_event_is_chained_and_needs_the_proxy_token(self):
        enf = self.enf(launcher_token="L-tok", proxy_token="P-tok")
        self.assertEqual(dispatch_post(enf, "/proxy-event", {"kind": "settle_failure"})[0], 401)
        status, _ = dispatch_post(enf, "/proxy-event", {"kind": "settle_failure", "call_id": "c", "obj": {"x": 1}}, "P-tok")
        self.assertEqual(status, 200)
        row = enf.engine.records()[-1]
        self.assertEqual((row["kind"], row["body"]), ("proxy.event", {"kind": "settle_failure", "call_id": "c"}))


if __name__ == "__main__":
    unittest.main()
