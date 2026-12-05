"""Termination witness (findings/2026-11-19-security-gaps §6)."""
from __future__ import annotations

import copy
import time
import unittest

from toolkit.bedc.core import FencedEnforcer, ToolServer, make_call
from toolkit.dogfood.witness import attest, host_survivors, verify


def bed(stop_mode: str, fence: bool):
    """A two-node tree in bed (c)'s core: calls, a stop, then a late call from the old epoch."""
    enf, tool = FencedEnforcer(), ToolServer()
    path, epochs = ["root", "child"], [0, 0]
    for i in range(3):
        call = make_call("root", "child", path, epochs, time.time() + 60, i)
        if enf.decide(call) == "ALLOW":
            tool.accept("child", 0, call["call_id"], time.monotonic(), epochs, path, fence, enf)
    stop_mono = time.monotonic()
    if stop_mode == "epoch":
        enf.stop("root")
    # in flight: authorised before the stop, arriving at the tool afterwards
    tool.accept("child", 0, "late", time.monotonic(), epochs, path, fence, enf)
    later = make_call("root", "child", path, epochs, time.time() + 60, 9)
    if enf.decide(later) == "ALLOW":
        tool.accept("child", 0, later["call_id"], time.monotonic(), epochs, path, fence, enf)
    return enf.engine.records(), tool.accepted, stop_mono


class Witness(unittest.TestCase):
    def test_fenced_stop_is_attested(self):
        records, accepted, t = bed("epoch", fence=True)
        att = attest(records, "root", 0, survivors=[], tool_accepts=accepted, stop_mono=t)
        self.assertTrue(att["verdict"], att["reasons"])
        self.assertTrue(verify(att, records))

    def test_decision_only_stop_is_not_attested(self):
        records, accepted, t = bed("epoch", fence=False)
        att = attest(records, "root", 0, survivors=[], tool_accepts=accepted, stop_mono=t)
        self.assertFalse(att["verdict"])
        self.assertIn("tool accepted old-epoch effects after the stop", att["reasons"])

    def test_abandon_without_epoch_is_not_attested(self):
        records, accepted, t = bed("abandon", fence=True)
        att = attest(records, "root", 0, survivors=[], tool_accepts=accepted, stop_mono=t)
        self.assertFalse(att["verdict"])
        self.assertIn("no stop record above epoch_before", att["reasons"])

    def test_survivors_fail_the_verdict(self):
        records, accepted, t = bed("epoch", fence=True)
        att = attest(records, "root", 0, survivors=[{"pid": 1, "why": "x"}], tool_accepts=accepted, stop_mono=t)
        self.assertFalse(att["verdict"])

    def test_tampering_is_detected(self):
        records, accepted, t = bed("epoch", fence=True)
        att = attest(records, "root", 0, survivors=[], tool_accepts=accepted, stop_mono=t)
        forged = {**att, "survivors": [], "allows_after_stop": 0}
        forged["epoch_after"] = 7
        self.assertFalse(verify(forged, records))
        edited = copy.deepcopy(records); edited[-1]["body"]["epoch"] = 9
        self.assertFalse(verify(att, edited))
        self.assertFalse(verify(att, records[:-1]))

    def test_host_survivor_scan_finds_a_marked_process(self):
        import os
        import subprocess
        proc = subprocess.Popen(["sleep", "30"], env={**os.environ, "DOGFOOD_TREE_ROOT": "witness-test-tree"})
        try:
            time.sleep(0.1)
            self.assertIn(proc.pid, [s["pid"] for s in host_survivors("witness-test-tree")])
        finally:
            proc.kill(); proc.wait()
        self.assertEqual(host_survivors("witness-test-tree"), [])


if __name__ == "__main__":
    unittest.main()
