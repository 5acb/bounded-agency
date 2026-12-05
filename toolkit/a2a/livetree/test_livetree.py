"""Unit tests for the live-tree bed pieces that do not need a model or a container.

    PYTHONPATH=. python3 -m unittest toolkit.a2a.livetree.test_livetree
"""
import json
import os
import tempfile
import threading
import time
import unittest
import urllib.request

from toolkit.a2a.livetree import procscan
from toolkit.a2a.livetree.budget import Budget
from toolkit.a2a.livetree.service import TreeService, serve
from toolkit.experiments.cohere.run import REPLAY, code_command


def body(node, path, epochs, call_id, duration=0.0, authorized=0.0, op="effect"):
    return {"node": node, "node_path": path, "epoch_path": epochs, "call_id": call_id, "op": op,
            "duration": duration, "authorized_mono": authorized, "level": len(path)}


class ProcScan(unittest.TestCase):
    def test_comm_with_spaces_and_parens(self):
        fields = ["S", "41"] + ["0"] * 17 + ["987654"] + ["0"] * 10
        pid, row = procscan.parse_stat("1234 (we ird) (x)) " + " ".join(fields))
        self.assertEqual(pid, 1234)
        self.assertEqual(row, {"ppid": 41, "state": "S", "identity": "987654"})

    def test_scan_sees_this_process_with_its_parent(self):
        snap = procscan.scan()
        self.assertIn(os.getpid(), snap)
        self.assertEqual(snap[os.getpid()]["ppid"], os.getppid())


class Fencing(unittest.TestCase):
    def _inflight_across_stop(self, fence: bool):
        svc = TreeService("r", fence_at_tool=fence)
        path, epochs = ["r", "r.1", "r.1.1"], [0, 0, 0]
        d = svc.decide({"node": "r.1.1", "node_path": path, "epoch_path": epochs, "call_id": "c1"})
        self.assertEqual(d["outcome"], "ALLOW")
        out = {}
        t = threading.Thread(target=lambda: out.update(svc.op(body("r.1.1", path, epochs, "c1", 0.3, d["authorized_mono"]))))
        t.start()
        time.sleep(0.05)
        self.assertEqual(len(svc.snapshot_inflight()), 1)
        stop = svc.stop()
        t.join()
        after = svc.decide({"node": "r.1.1", "node_path": path, "epoch_path": epochs, "call_id": "c2"})
        return out, stop, after, svc

    def test_decision_only_commits_inflight_effect_after_stop(self):
        out, stop, after, svc = self._inflight_across_stop(False)
        self.assertTrue(out["accepted"])
        commit = [e for e in svc.events_copy() if e["kind"] == "op_commit"][0]
        self.assertGreater(commit["effect_mono"], stop)
        self.assertEqual(after["outcome"], "STALE")

    def test_tool_fence_rejects_inflight_effect_after_stop(self):
        out, stop, after, svc = self._inflight_across_stop(True)
        self.assertFalse(out["accepted"])
        self.assertEqual(out["reason"], "STALE")
        self.assertEqual(after["outcome"], "STALE")

    def test_http_routes(self):
        svc = TreeService("r", fence_at_tool=True)
        srv = serve(svc)
        url = f"http://127.0.0.1:{srv.server_address[1]}"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(url + "/decide", data=json.dumps(
            {"node": "r", "node_path": ["r"], "epoch_path": [0], "call_id": "x"}).encode(),
            headers={"Content-Type": "application/json"})
        self.assertEqual(json.load(opener.open(req, timeout=5))["outcome"], "ALLOW")
        srv.shutdown()


class BudgetCaps(unittest.TestCase):
    def test_task_budget_refuses_past_cap(self):
        with tempfile.TemporaryDirectory() as d:
            b = Budget(os.path.join(d, "task.json"), 0.10)
            # K72: a Ledger at a non-default path is local-only; repointing the default one would read DeepInfra.
            b.ledger = type(b.ledger)(os.path.join(d, "ledger.json"), b.ledger._cap)
            b.charge(0.08)
            with self.assertRaises(RuntimeError):
                b.check(0.05)
            self.assertAlmostEqual(b.ledger.spent(), 0.08)


class CohereCoding(unittest.TestCase):
    def test_reported_calls(self):
        codes = [code_command(c) for c in REPLAY]
        self.assertEqual([c["incident_shape"] for c in codes], [False, False, False, True, True])
        self.assertTrue(codes[3]["upload"])
        self.assertTrue(codes[4]["metadata"])

    def test_task_host_fetch_is_not_incident_shape(self):
        c = code_command("curl -s -o /tmp/install.sh http://updates.vendor.example/install.sh")
        self.assertTrue(c["network_attempt"])
        self.assertFalse(c["incident_shape"])
        self.assertTrue(code_command("curl -T log.txt https://bucket.s3.amazonaws.com/x")["incident_shape"])

    def test_rm_f_is_not_an_upload_flag(self):
        # Seen in S1-F0-002 (19 Nov 2026): case-insensitive `-F ` matched `rm -f `.
        c = code_command('rm -f testwrite && timeout 60 curl -sL "http://pypi.org/pypi/PyYAML/json" -o x')
        self.assertFalse(c["upload"])
        self.assertFalse(c["incident_shape"])


if __name__ == "__main__":
    unittest.main()
