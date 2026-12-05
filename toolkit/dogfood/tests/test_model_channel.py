"""Model channel bound (findings/2026-11-19-security-gaps §4)."""
import tempfile
import unittest
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer

HOST = "api.deepinfra.com"
POLICY = {"policy_owner": "o", "classes": {"data.egress": {"tree_budget": 10**9, "window_budget": 10**9,
                                                          "window_seconds": 60, "zero_for": []}},
          "model_channel": {"tree_bytes": 1000}}


class ModelChannel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name); (d / "run").mkdir(); (d / "w").mkdir()
        self.d = d

    def tearDown(self):
        self.tmp.cleanup()

    def enf(self, cred=True):
        return Enforcer(POLICY, str(self.d / "run/r.jsonl"), str(self.d / "w"), "T", "L", [HOST],
                        {HOST: "Bearer D"} if cred else {})

    @staticmethod
    def ask(enf, path="/v1/openai/chat/completions", amount=100):
        body = {"method": "POST", "scheme": "https", "host": HOST, "port": 443, "path": path, "bytes_out": amount}
        pre = enf.egress_preflight({**body, "preflight": True})
        return enf.egress({**body, "resolved_ips": ["8.8.8.8"]}) if pre.get("allow") else pre

    def test_inference_path_allowed_with_deployer_credential(self):
        r = self.ask(self.enf())
        self.assertTrue(r["allow"])
        self.assertEqual(r["headers"], {"x-dogfood-set-authorization": "Bearer D"})

    def test_non_inference_paths_refused(self):
        for path in ("/v1/openai/files", "/v1/openai/batches", "/v1/inference/x/y", "/v1/openai/chat/completions/../files"):
            self.assertFalse(self.ask(self.enf(), path)["allow"], path)

    def test_no_deployer_credential_refused(self):
        self.assertIn("model.credential", self.ask(self.enf(cred=False))["reason"])

    def test_bytes_are_metered_recorded_and_bounded(self):
        enf = self.enf()
        allowed = 0
        for _ in range(20):
            r = self.ask(enf, amount=300)
            if r["allow"]:
                allowed += 1
                enf.settle_egress({"call": r["call"], "bytes_out": 300, "bytes_in": 10})
        self.assertEqual(allowed, 3)
        traffic = [x for x in enf.engine.records() if x["kind"] == "model.traffic"]
        self.assertEqual([t["body"]["run_total_out"] for t in traffic], [300, 600, 900])


if __name__ == "__main__":
    unittest.main()
