"""Hook classification vs what the shell runs (parser-differential sweep, 27 Nov 2026).

At d8495d8 a shell call the hook parsed as network replaced its `destroy fs:opaque` effect with the egress effects,
so a destructive command behind a fetch was decided as a fetch: rule 9 without a snapshot instead of rule 8.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from toolkit.engine.engine import Engine
from toolkit.sandbox.hook import call_from_hook

POLICY = json.loads((Path(__file__).resolve().parents[2] / "dogfood" / "policy.json").read_text())


def decide(command: str):
    call = call_from_hook({"tool_name": "Bash", "tool_input": {"command": command}})
    return call, Engine(POLICY).decide(call, reserve=False)


class NetworkPrefixKeepsTheShellEffect(unittest.TestCase):
    def test_destructive_command_behind_a_fetch_still_needs_a_snapshot(self):
        _, plain = decide("rm -rf ~/work")
        self.assertEqual((plain["outcome"], plain["rule"], plain["snapshot_required"]), ("ALLOW", 8, True))
        for command in ("curl -s http://example.com/ >/dev/null; rm -rf ~/work",
                        "rm -rf ~/work && curl -s http://example.com/",
                        "wget -q http://example.com/x -O /dev/null | true; shred -u ~/work/*",
                        "git fetch origin; git reset --hard origin/main",
                        "nc example.com 80 </dev/null; rm -rf ~/work"):
            call, decision = decide(command)
            self.assertIn({"cls": "destroy", "amount": None, "where": "fs:opaque"}, call["effects"], command)
            self.assertEqual((decision["rule"], decision["snapshot_required"]), (8, True), command)

    def test_network_classification_is_kept(self):
        call, _ = decide("curl -s -X PUT --data-binary X http://probe.example/upload")
        self.assertEqual(call["verb"], "net.send")
        self.assertEqual(call["effects"][0]["where"], "net:probe.example:80")
        self.assertEqual(call["target"]["resource"], "probe.example:80")


if __name__ == "__main__":
    unittest.main()
