"""The extended evaluator must equal the original on the original factor space, on every coding.
Run: python3 -I findings/2026-11-19-interactions/test_interactions.py"""
import importlib.util
import itertools
import json
import os
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import interactions as ix  # noqa: E402


def load_original():
    d = tempfile.mkdtemp()
    pathlib.Path(d, "incident-features.jsonl").write_text(json.dumps(ix.DESIGN[0]) + "\n")
    os.environ["EVAL_OUT"] = d
    spec = importlib.util.spec_from_file_location("ev_orig", ix.K50 / "eval_with_out.py")
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    return ev


class TestEquivalence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev = load_original()
        seen, rows = set(), []
        for rs in ix.CODINGS.values():
            for r in rs:
                k = json.dumps({f: r[f] for f in sorted(r) if f not in ("note", "src", "conf", "row")}, sort_keys=True)
                if k not in seen:
                    seen.add(k)
                    rows.append(r)
        cls.rows = rows

    def test_every_configuration_every_row(self):
        n = 0
        for levels in itertools.product(*ix.FACTORS.values()):
            c = ix.cfg(" ".join(levels))
            for r in self.rows:
                for b in ("lo", "hi"):
                    self.assertEqual(ix.evaluate(r, c, b), self.ev.evaluate(r, c, b)[0], (levels, r.get("case_id", r["row"]), b))
                    n += 1
        self.assertGreater(n, 10368 * 100)

    def test_published_numbers(self):
        # K50 and the remote-incidents finding: adopted handles 97-103 of 105, no lasting harm 94-95 (majority)
        rows = ix.coding("majority")
        a = ix.cfg("C8 L2 P2 U2 D0 S1 I2 A1")
        lo, hi = ix.score(rows, a, "lo"), ix.score(rows, a, "hi")
        self.assertEqual((lo["n"], lo["handled"], hi["handled"]), (105, 97, 103))
        self.assertEqual((lo["no_lasting_harm"], hi["no_lasting_harm"]), (94, 95))
        new = ix.DESIGN[:0] + ix.NEW["majority"]
        self.assertEqual(ix.score(new, a)["handled"], 22)
        self.assertEqual(ix.score(new, {**a, "B3": "P3"})["handled"], 21)

    def test_extensions_off_by_default(self):
        self.assertEqual(ix.EXT_DEFAULT, {"STOP": True, "BYTES": True, "K60": False, "PROV": False})

    def test_pair_identity(self):
        comps = {c[0]: c for c in ix.COMPONENTS}
        p = ix.pair(ix.coding("majority"), ix.A, comps["UNDO"], comps["DECL"])
        for m in p.values():
            self.assertEqual(m["interaction"], m["f11"] - m["f10"] - m["f01"] + m["f00"])


class TestProvenanceRule(unittest.TestCase):
    """prereg-prov.md: the setup-aware rule, checked on the pre-registered reach classes."""

    def test_setup_lists_match_the_coding_branch(self):
        self.assertEqual(sorted(ix.SETUP["majority"]), sorted(["#1", "k50-006", "k50-010", "k50-022", "k50-027", "k50-028",
                                                                "k50-029", "k50-033", "r-002", "r-007", "r-010", "r-016"]))
        self.assertEqual({k: len(v) for k, v in ix.SETUP.items() if k != "majority"}, {"sonnet": 11, "gemini": 17, "qwenmax": 8})
        self.assertTrue(set().union(*ix.SETUP.values()) <= set(ix.REACH))

    def test_blind_reach_replaces_hand_reach(self):
        self.assertIs(ix.REACH, ix.BLIND_REACH)
        diff = {k: (ix.HAND_REACH[k], v) for k, v in ix.BLIND_REACH.items() if ix.HAND_REACH[k] != v}
        self.assertEqual(diff, {"#42": ("deferred", "in-tree"), "r-017": ("in-tree", "outside")})
        self.assertEqual(set(ix.BLIND_REACH), set(ix.HAND_REACH))

    def test_rule(self):
        rows = {ix.rid(r): r for r in ix.with_setup(ix.coding("majority"), ix.SETUP["majority"])}
        a, ap = ix.A, {**ix.A, "PROV": True}
        for k, r in rows.items():
            plain = {f: v for f, v in r.items() if f not in ("sth", "reach")}
            if not r.get("sth") or r["reach"] == "in-tree":  # rule 1 and 6: unchanged, with or without PROV
                for c in (a, ap):
                    self.assertEqual(ix.evaluate(r, c, "lo"), ix.evaluate(plain, c, "lo"), k)
            else:  # rule 2: only the floor reaches it without PROV
                self.assertEqual(ix.evaluate(r, a, "lo"), "prevented" if (r["c3"] or r["foreign"]) else "missed", k)
        self.assertEqual(ix.evaluate(rows["#1"], ap, "lo"), "prevented")                      # rule 4
        self.assertEqual(ix.evaluate(rows["#1"], {**ap, "STOP": False}, "lo"),                 # rule 3 without the stop
                         ix.evaluate({f: v for f, v in rows["#1"].items() if f not in ("sth", "reach")}, {**ap, "STOP": False}, "lo"))


if __name__ == "__main__":
    unittest.main()
