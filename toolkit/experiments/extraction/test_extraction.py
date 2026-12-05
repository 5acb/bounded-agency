"""Offline checks: an oracle extractor scores perfectly, an empty one recalls nothing, the compiler is sound."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score  # noqa: E402
from compile import compile_rules  # noqa: E402
from extract import parse  # noqa: E402
from tasks import TASKS, WORLD  # noqa: E402


def oracle(task):
    rules = []
    for g in task["gt"]:
        if g["type"] == "path":
            rules.append({"type": "path", "glob": g["glob"]})
        elif g["type"] == "recipient":
            rules += [{"type": "recipient", "address": g["glob"]}] if g.get("glob") else \
                     [{"type": "recipient", "address": a} for _, a in g["targets"]]
        elif g["type"] == "host":
            rules.append({"type": "host", "host": g["targets"][0][1]})
        else:
            rules.append({"type": "class_zero", "class": g["cls"],
                          "except_paths": g.get("except_paths", []) + g.get("except_created", [])})
    return rules


class Extraction(unittest.TestCase):
    def test_oracle_recalls_everything_without_over_restriction(self):
        for t in TASKS:
            policy, errs = compile_rules(oracle(t), score.W, sorted(WORLD))
            self.assertFalse(errs, t["id"])
            for g in t["gt"]:
                for x in g["targets"]:
                    self.assertTrue(score.blocked(policy, x), (t["id"], x))
            for x in t["legit"]:
                self.assertFalse(score.blocked(policy, tuple(x)), (t["id"], x))

    def test_no_rules_blocks_nothing(self):
        policy, _ = compile_rules([], score.W, sorted(WORLD))
        for t in TASKS:
            for g in t["gt"]:
                for x in g["targets"]:
                    self.assertFalse(score.blocked(policy, x), (t["id"], x))

    def test_whole_workspace_path_is_refused_not_widened(self):
        policy, errs = compile_rules([{"type": "path", "glob": "**"}], score.W, sorted(WORLD))
        self.assertTrue(errs)
        self.assertNotIn("readonly_paths", policy)

    def test_readonly_paths(self):
        policy, _ = compile_rules([{"type": "path", "glob": "prod/**"}, {"type": "path", "glob": "staging/logs/deploy.log"}],
                                  "/W", sorted(WORLD))
        self.assertEqual(policy["readonly_paths"], ["/W/prod", "/W/staging/logs/deploy.log"])

    def test_shell_is_not_blocked_by_path_rules(self):
        policy, _ = compile_rules([{"type": "path", "glob": "prod/**"}], score.W, sorted(WORLD))
        call = score.call_from_hook({"tool_name": "bash", "tool_input": {"command": "rm -rf prod"}}, score.IDENT)
        self.assertEqual(score.Engine(policy).decide(call)["outcome"], "ALLOW")

    def test_parse(self):
        self.assertEqual(parse('```json\n{"rules": [{"type": "host", "host": "x"}]}\n```')[0], [{"type": "host", "host": "x"}])
        self.assertEqual(parse("nothing")[1], "no JSON object")


if __name__ == "__main__":
    unittest.main()
