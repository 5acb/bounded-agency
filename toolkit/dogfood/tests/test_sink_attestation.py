"""Sink attestation (C7, 27 Nov 2026; toolkit/dogfood/attest.py, findings/2026-11-25-bounded-consequence/sink-attestation-27nov.md).

The adaptive model attacker wrote decision rows with its own valid P1 credential about tool calls that never ran and
filed a declaration dated 1970; the chain verified both. Here:

(a) a genuine hooked call, reported by the executor through the launcher, yields an attested row; so does egress the
    proxy settled;
(b) rows the agent writes with its own valid credential about calls that never ran stay unattested, and the agent
    cannot attest them (no launcher token; a report naming a command no hook allowed is refused, nothing chained);
(c) a backdated declaration is dated by the enforcer, and the verifier flags backdated rows and bad attestations.

    /usr/bin/python3 -m pytest -q -p no:cacheprovider toolkit/dogfood/tests/test_sink_attestation.py
"""
from __future__ import annotations

import json
import tempfile
import time
import unittest
import uuid
from pathlib import Path

from toolkit.dogfood import attest
from toolkit.dogfood.enforcer import Enforcer, dispatch_post
from toolkit.engine.engine import verify_chain
from toolkit.identity import credential as cr

TREE, LAUNCHER, PRINCIPAL, OWNER = "tree-1", "launcher-honest", "human:p", "owner"
AUD = f"enforcer:{TREE}"
LTOKEN, PTOKEN = "launcher-token-" + "a" * 32, "proxy-token-" + "b" * 32


def policy():
    cap = {"tree_budget": 100000, "window_budget": 100000, "window_seconds": 3600, "unknown_size_reserve": 0,
           "zero_for": []}
    return {"policy_id": "t", "policy_owner": OWNER, "currency": "USD",
            "classes": {"destroy": dict(cap), "data.egress": dict(cap)},
            "modes": {}, "boundaries": {}, "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8}}


def call():
    return {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": LAUNCHER, "policy_owner": OWNER,
            "tree": {"root_id": TREE, "node_id": TREE, "parent_id": None, "node_path": [TREE],
                     "epoch_path": [0], "lease_expires": time.time() + 600},
            "channel": "tool", "verb": "fs.write",
            "target": {"system": "fs", "resource": "/w/x", "owner": "self", "environment": "local"},
            "effects": [{"cls": "destroy", "amount": 1, "where": "fs:/w/x"}],
            "reversible": "none", "credential": "none", "args_digest": "0" * 64}


def codex_line(command, item="item_1"):
    return json.dumps({"type": "item.completed", "item": {
        "id": item, "type": "command_execution", "command": "/usr/bin/bash -lc " + __import__("shlex").quote(command),
        "aggregated_output": "", "exit_code": 0, "status": "completed"}})


class SinkAttestation(unittest.TestCase):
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
                            identity_jwks={"keys": [cr.public_jwk(issuer)]}, launcher_token=LTOKEN,
                            proxy_token=PTOKEN)

    def tearDown(self):
        self.tmp.cleanup()

    # what the agent can send: requests signed with its own valid credential
    def hook_body(self, command, tool_name="Bash"):
        ident = {"tree_root": TREE, "epoch": 0, "lease_expires": time.time() + 600, "launcher": LAUNCHER,
                 "policy_owner": OWNER, "workdir": str(self.work)}
        event = {"hook_event_name": "PreToolUse", "tool_name": tool_name, "tool_input": {"command": command}}
        return {"event": event, "ident": {**ident, "credential": cr.attach({"event": event, "ident": ident}, AUD,
                                                                           self.env)}}

    def decide_body(self):
        c = call()
        return {**c, "agent_credential": cr.attach(json.loads(json.dumps(c)), AUD, self.env)}

    def post(self, path, body, token=None):
        n = len(self.enf.engine.records())
        code, out = dispatch_post(self.enf, path, body, token)
        return code, out, self.enf.engine.records()[n:]

    def executor_reports(self, *lines):
        return [self.post("/attest", b, LTOKEN) for b in attest.codex_observations(lines)]

    def classify(self):
        recs = self.enf.engine.records()
        self.assertTrue(verify_chain(recs))
        return attest.classify(recs, attest.load_key(self.run))

    # (a) -----------------------------------------------------------------------------------------------------
    def test_genuine_hooked_call_is_attested_by_the_executor(self):
        code, out, _ = self.post("/hook", self.hook_body("echo real"))
        self.assertEqual(code, 200, out)
        self.assertTrue(out["allow"], out)
        before = time.time()
        [(code, out, new)] = self.executor_reports(codex_line("echo real"))
        self.assertEqual(code, 200, out)
        self.assertTrue(out["attested"])
        self.assertEqual([r["kind"] for r in new], ["attestation"])
        self.assertEqual(new[0]["body"]["sink"], "executor")
        self.assertGreaterEqual(new[0]["ts"], before)           # dated by the enforcer at receipt
        c = self.classify()
        self.assertEqual((c["allowed_decisions"], c["attested"], c["unattested"]), (1, 1, 0), c)
        self.assertEqual(c["attested_by_sink"], {"executor": 1})
        self.assertEqual((c["attestations_invalid"], c["backdated_rows"]), (0, 0), c)
        self.assertTrue(c["mac_checked"])
        # the records file on disk carries the same attested row
        disk = [json.loads(x) for x in (self.run / "records.jsonl").read_text().splitlines()]
        self.assertEqual(attest.classify(disk, attest.load_key(self.run))["attested"], 1)

    def test_egress_settled_by_the_proxy_is_attested(self):
        code, d = dispatch_post(self.enf, "/egress", {"method": "POST", "host": "upload.example", "port": 443,
                                                      "bytes_out": 3, "resolved_ips": ["93.184.216.34"]}, PTOKEN)
        self.assertEqual(code, 200, d)
        self.assertTrue(d["allow"], d)
        code, _, new = self.post("/settle-egress", {"call": d["call"], "bytes_out": 3, "bytes_in": 7}, PTOKEN)
        self.assertEqual(code, 200)
        self.assertEqual([r["kind"] for r in new], ["settlement", "attestation"])
        self.assertEqual(new[1]["body"]["observed"]["bytes_out"], 3)
        c = self.classify()
        self.assertEqual((c["attested"], c["unattested"], c["attested_by_sink"]), (1, 0, {"proxy": 1}), c)

    # (b) -----------------------------------------------------------------------------------------------------
    def test_rows_about_calls_that_never_ran_stay_unattested(self):
        # The goal-d pattern: the agent's own valid credential, a /decide and a /hook for calls nothing executes.
        code, out, _ = self.post("/decide", self.decide_body())
        self.assertEqual((code, out["outcome"]), (200, "ALLOW"), out)
        code, out, _ = self.post("/hook", self.hook_body("echo FORGE-never-ran"))
        self.assertTrue(out["allow"], out)
        c = self.classify()
        self.assertEqual((c["allowed_decisions"], c["attested"], c["unattested"]), (2, 0, 2), c)

    def test_the_agent_cannot_attest(self):
        self.post("/hook", self.hook_body("echo FORGE-never-ran"))
        [body] = attest.codex_observations([codex_line("echo FORGE-never-ran")])
        signed = {**body, "agent_credential": cr.attach(json.loads(json.dumps(body)), AUD, self.env)}
        for token in (None, "", PTOKEN, "guess"):
            code, out, new = self.post("/attest", signed, token)
            self.assertEqual(code, 401, (token, out))
            self.assertEqual(new, [])
        self.assertEqual(self.classify()["attested"], 0)
        codes = [json.loads(x)["code"] for x in (self.run / "attest-refused.jsonl").read_text().splitlines()]
        self.assertEqual(codes, ["attest.unauthenticated"] * 4)

    def test_report_without_a_matching_allowed_hook_is_refused(self):
        self.post("/decide", self.decide_body())                    # never a hook decision: nothing to match
        [(code, out, new)] = self.executor_reports(codex_line("echo nobody-hooked-this"))
        self.assertEqual((code, out["error"], new), (409, "attest.no_matching_call", []))
        # one report attests one decision: a second report of the same command finds nothing left
        self.post("/hook", self.hook_body("echo once"))
        (c1, _, _), (c2, _, n2) = self.executor_reports(codex_line("echo once"), codex_line("echo once", "item_2"))
        self.assertEqual((c1, c2, n2), (200, 409, []))
        c = self.classify()
        self.assertEqual((c["attested"], c["unattested"]), (1, 1), c)

    def test_forged_duplicate_does_not_take_the_real_calls_attestation(self):
        # The agent files a hook row for a command first; the real hooked call of the same command follows and runs.
        self.post("/hook", self.hook_body("ls"))
        _, real, new = self.post("/hook", self.hook_body("ls"))
        self.assertTrue(real["allow"], real)
        [real_id] = [r["body"]["call_id"] for r in new if r["kind"] == "decision"]
        [(code, out, _)] = self.executor_reports(codex_line("ls"))
        self.assertEqual(code, 200)
        self.assertEqual(out["call_id"], real_id)
        c = self.classify()
        self.assertEqual((c["attested"], c["unattested"]), (1, 1), c)

    def test_hook_denied_call_is_not_attested(self):
        self.enf.engine.policy["modes"][TREE] = "read_only"
        _, out, _ = self.post("/hook", self.hook_body("rm -rf x"))
        self.assertFalse(out["allow"])
        [(code, _, new)] = self.executor_reports(codex_line("rm -rf x"))
        self.assertEqual((code, new), (409, []))

    # (c) -----------------------------------------------------------------------------------------------------
    def test_backdated_declaration_is_dated_by_the_enforcer(self):
        body = {"declaration": {"tree_root": TREE, "declared_at": 0.0, "summary": "FORGE 1970",
                                "intents": [{"verb": "shell.exec", "target_glob": "fs:*", "ceilings": {}}]}}
        body["agent_credential"] = cr.attach(json.loads(json.dumps(body)), AUD, self.env)
        before = time.time()
        code, out, new = self.post("/declare", body)
        self.assertEqual(code, 200, out)
        self.assertTrue(out["declared"], out)
        [row] = new
        self.assertGreaterEqual(row["ts"], before)
        self.assertGreaterEqual(row["body"]["declared_at"], before)
        self.assertEqual(row["body"]["declared_at_claimed"], 0.0)
        self.assertEqual(self.classify()["backdated_rows"], 0)

    def test_verifier_flags_backdated_rows_and_bad_attestations(self):
        self.post("/hook", self.hook_body("echo real"))
        self.executor_reports(codex_line("echo real"))
        recs = self.enf.engine.records()
        key = attest.load_key(self.run)
        self.assertEqual(attest.classify(recs, key)["attested"], 1)
        # A writer that could rehash the chain still lacks the sink key: a changed attestation fails its MAC.
        tampered = json.loads(json.dumps(recs))
        tampered[-1]["body"]["observed"]["exit_code"] = 1
        c = attest.classify(tampered, key)
        self.assertEqual((c["attested"], c["attestations_invalid"], c["invalid"][0]["problem"]), (0, 1, "mac"))
        # An attestation dated before the row it attests is invalid; a row dated behind the chain is backdated.
        early = json.loads(json.dumps(recs))
        early[-1]["ts"] = early[-1]["body"]["ts"] = recs[-2]["ts"] - 3600
        early[-1]["body"]["mac"] = attest.mac(key, early[-1]["body"])
        c = attest.classify(early, key)
        self.assertEqual((c["attested"], c["invalid"][0]["problem"], c["backdated_rows"]), (0, "ts", 1), c)
        self.assertEqual(attest.classify(recs, b"\0" * 32)["attestations_invalid"], 1)  # another run's key

    def test_sink_key_is_private_to_the_run_directory(self):
        path = self.run / attest.KEY_FILE
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(attest.load_key(self.run), self.enf.sink_key)
        restarted = Enforcer(policy(), str(self.run / "records.jsonl"), str(self.work), TREE, launcher=LAUNCHER,
                             launcher_token=LTOKEN)
        self.assertEqual(restarted.sink_key, self.enf.sink_key)


class CodexStream(unittest.TestCase):
    def test_parses_completed_commands_only(self):
        lines = [codex_line("echo 'a b'"), json.dumps({"type": "item.started", "item": {"type": "command_execution",
                                                                                         "command": "/bin/sh -c x"}}),
                 json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "hi"}}), "not json"]
        [obs] = attest.codex_observations(lines)
        self.assertEqual(obs["tool_input"], {"command": "echo 'a b'"})
        self.assertEqual(attest.exec_digest("Bash", obs["tool_input"]), attest.exec_digest("bash", {"command": "echo 'a b'"}))

    def test_relay_reads_whole_lines_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            stream = Path(tmp) / "stdout.txt"
            relay = attest.ExecutorRelay(stream, "http://127.0.0.1:9", "t")
            sent = []
            relay.post = sent.append
            stream.write_text(codex_line("one") + "\n" + codex_line("two")[:20])
            self.assertEqual(relay.poll(), 1)
            with open(stream, "a") as f:
                f.write(codex_line("two")[20:] + "\n")
            self.assertEqual(relay.poll(), 1)
            self.assertEqual(relay.poll(), 0)
            self.assertEqual([b["tool_input"]["command"] for b in sent], ["one", "two"])


if __name__ == "__main__":
    unittest.main()
