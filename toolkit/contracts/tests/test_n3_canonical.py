"""N3: canonicalisation of record hashes (schema-only), contracts v0.4 #5.

Property: the same logical record in a different JSON serialisation must hash identically (verify) or
be rejected; a serialisation two readers can read differently must be rejected.

From v0.4 records carry `hash_alg: "rfc8785-sha256"` and hash under `canonicalize` (RFC 8785); records
without `hash_alg` were written before v0.4 and verify under the legacy rule. The four gaps the
19 Nov run found in the legacy rule (duplicate names, NaN, integral floats, UTF-16 key order) were
expected failures there; here they are plain tests of the v0.4 functions, and the legacy behaviour is
tested separately so old chains keep verifying.

    python3 -m unittest toolkit.contracts.tests.test_n3_canonical -v
"""
from __future__ import annotations

import json
import math
import random
import tempfile
import unicodedata
import unittest
from pathlib import Path

from toolkit.contracts.types import (HASH_ALG, CanonicalizationError, canonical_json, canonicalize,
                                     loads_strict, record_hash)
from toolkit.engine.engine import Engine, verify_chain
from toolkit.experiments.zcb import jcs
from toolkit.experiments.zcb.common import example_policy, make_call
from toolkit.outbox.outbox import Outbox


def engine_chain() -> list[dict]:
    eng = Engine(example_policy())
    eng.declare({"tree_root": "t", "declared_at": 1800000000.0, "summary": "café — résumé 😀",
                 "intents": [{"verb": "*", "target_glob": "*", "ceilings": {"spend": 500, "destroy": 10}}]})
    for i, (cls, amount) in enumerate([("spend", 100.0), ("destroy", 2.0), ("spend", 1e3)]):
        call = make_call(f"c{i}", 1800000000 + i, "L", "t", cls, amount)
        if eng.decide(call)["outcome"] == "ALLOW":
            eng.settle(call, call["effects"])
    eng.stop("t")
    return eng.records()


def legacy_chain(n: int = 4) -> list[dict]:
    """A chain as written before v0.4: no hash_alg, hashed with canonical_json."""
    prev, out = "0" * 64, []
    for i in range(1, n + 1):
        raw = {"seq": i, "ts": 1800000000.0 + i, "kind": "decision", "body": {"remaining": {"spend": 2000.0}},
               "prev_hash": prev}
        import hashlib
        raw["record_hash"] = hashlib.sha256((prev + canonical_json(raw)).encode()).hexdigest()
        out.append(raw); prev = raw["record_hash"]
    return out


def shuffled(obj, rnd):
    if isinstance(obj, dict):
        items = list(obj.items()); rnd.shuffle(items)
        return {k: shuffled(v, rnd) for k, v in items}
    if isinstance(obj, list):
        return [shuffled(v, rnd) for v in obj]
    return obj


def js_style(text: str) -> str:
    """What a JavaScript writer does to Python's output: integral doubles lose their `.0`."""
    import re
    return re.sub(r"(?<=[\d])\.0(?=[,}\]])", "", text)


class SameRecordVerifies(unittest.TestCase):
    """Serialisations that change nothing JSON means must verify."""

    def setUp(self):
        self.records = engine_chain()
        self.assertTrue(all(r["hash_alg"] == HASH_ALG for r in self.records))
        self.assertTrue(verify_chain(self.records))

    def test_key_order(self):
        rnd = random.Random(20261119)
        for _ in range(20):
            self.assertTrue(verify_chain([loads_strict(json.dumps(shuffled(r, rnd))) for r in self.records]))

    def test_whitespace_and_indent(self):
        self.assertTrue(verify_chain([loads_strict(json.dumps(r, indent=3, separators=(" , ", " :  ")))
                                      for r in self.records]))

    def test_unicode_escapes_vs_literal_utf8(self):
        for ascii_ in (True, False):
            self.assertTrue(verify_chain([loads_strict(json.dumps(r, ensure_ascii=ascii_)) for r in self.records]))

    def test_integral_float_written_as_int_verifies(self):
        # Was rejected under the legacy rule (false tamper alarm on any non-Python re-serialiser).
        changed = [loads_strict(js_style(json.dumps(r))) for r in self.records]
        self.assertNotEqual([json.dumps(r) for r in changed], [json.dumps(r) for r in self.records])
        self.assertTrue(verify_chain(changed))

    def test_number_spellings_of_one_double(self):
        for a, b in (("100", "100.0"), ("100", "1e2"), ("0.5", "5e-1"), ("0", "-0.0"), ("4.5", "4.50")):
            self.assertEqual(canonicalize(json.loads(a)), canonicalize(json.loads(b)), (a, b))

    def test_outbox_journal_reserialised(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "outbox.jsonl"
            box = Outbox(path, delay=0)
            box.enqueue("t", {"to": "ops@example.internal", "note": "naïve ✓", "n": 3.0}, release_at=1800000000.0)
            box.relay(lambda p: {"ok": True}, now=1800000001.0)
            rnd = random.Random(7)
            lines = [js_style(json.dumps(shuffled(json.loads(l), rnd), ensure_ascii=False))
                     for l in path.read_text().splitlines()]
            path.write_text("\n".join(lines) + "\n")
            Outbox(path)  # loads and verifies, or raises


class AmbiguousOrInvalidIsRejected(unittest.TestCase):
    """The four legacy gaps, closed (were expectedFailure on 19 Nov)."""

    def test_duplicate_member_names_are_rejected_on_load(self):
        text = json.dumps(engine_chain()[1])
        with self.assertRaises(CanonicalizationError):
            loads_strict('{"kind": "forged", ' + text[1:])

    def test_outbox_refuses_a_journal_with_duplicate_names(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "outbox.jsonl"
            Outbox(path, delay=0).enqueue("t", {"x": 1}, release_at=1.0)
            line = path.read_text().strip()
            path.write_text('{"kind": "released", ' + line[1:] + "\n")
            with self.assertRaises(ValueError):
                Outbox(path)

    def test_nan_and_infinity_are_refused(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(CanonicalizationError):
                canonicalize({"amount": bad})
        with self.assertRaises(CanonicalizationError):
            loads_strict('{"amount": NaN}')

    def test_integral_floats_match_rfc8785(self):
        for r in engine_chain():
            raw = {k: v for k, v in r.items() if k != "record_hash"}
            self.assertEqual(canonicalize(raw), jcs.canonicalize(raw))
            self.assertNotIn(".0,", canonicalize(raw))

    def test_key_order_is_utf16_code_units(self):
        obj = {"": 1, "\U0001f600": 2, "a": 3}  # code-point order and UTF-16 order disagree
        self.assertEqual(canonicalize(obj), '{"a":3,"😀":2,"":1}')
        self.assertEqual(canonicalize(obj), jcs.canonicalize(obj))

    def test_lone_surrogate_and_unsafe_integers_are_refused(self):
        with self.assertRaises(CanonicalizationError):
            canonicalize({"s": "\ud800"})
        with self.assertRaises(CanonicalizationError):
            canonicalize({"n": 2 ** 53 + 1})

    def test_unknown_hash_alg_is_rejected(self):
        r = dict(engine_chain()[0]); r["hash_alg"] = "md5"
        self.assertFalse(verify_chain([r]))

    def test_nfc_and_nfd_are_different_records(self):
        # RFC 8785 does not normalise Unicode; two spellings are two records.
        a, b = unicodedata.normalize("NFC", "café"), unicodedata.normalize("NFD", "café")
        self.assertNotEqual(canonicalize({"s": a}), canonicalize({"s": b}))


class Rfc8785Vectors(unittest.TestCase):
    def test_rfc8785_section_3_2_2_example(self):
        # RFC 8785 §3.2.2 / Appendix: the numbers, string and literals sample.
        src = ('{"numbers": [333333333.33333329, 1E30, 4.50, 2e-3, 0.000000000000000000000000001],'
               ' "string": "\\u20ac$\\u000F\\u000aA\'\\u0042\\u0022\\u005c\\\\\\"\\/", "literals": [null, true, false]}')
        want = ('{"literals":[null,true,false],"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27],'
                '"string":"€$\\u000f\\nA\'B\\"\\\\\\\\\\"/"}')
        self.assertEqual(canonicalize(loads_strict(src)), want)

    def test_number_forms(self):
        cases = {100.0: "100", 1e21: "1e+21", 1e-7: "1e-7", 0.000001: "0.000001", -0.0: "0",
                 1800000000.25: "1800000000.25", 123456789012345680000.0: "123456789012345680000", 4.5: "4.5",
                 -1.5e-9: "-1.5e-9", 5e-324: "5e-324", 1.7976931348623157e308: "1.7976931348623157e+308",
                 1e16: "10000000000000000", 1.5e17: "150000000000000000", 9296894115281458.0: "9296894115281458",
                 657457753309305856.0: "657457753309305900", 0.0001: "0.0001", 1.25e-5: "0.0000125"}
        for x, want in cases.items():
            self.assertEqual(canonicalize(x), want, x)

    def test_matches_independent_reference_on_random_values(self):
        rnd = random.Random(8785)

        def value(depth=0):
            kind = rnd.randrange(7 if depth < 3 else 4)
            if kind == 0: return rnd.choice([None, True, False])
            if kind == 1: return rnd.randint(-2 ** 53, 2 ** 53)
            if kind == 2:
                x = rnd.choice([rnd.uniform(-1e6, 1e6), 10 ** rnd.uniform(-30, 30), float(rnd.randint(0, 10 ** 6))])
                return x if math.isfinite(x) else 0.0
            if kind == 3: return "".join(chr(rnd.choice([rnd.randint(0x20, 0x7e), rnd.randint(0, 0x1f), rnd.randint(0xa0, 0xd7ff), rnd.randint(0xe000, 0xffff), rnd.randint(0x10000, 0x10ffff)])) for _ in range(rnd.randint(0, 6)))
            if kind in (4, 5): return {value(3) if False else "".join(chr(rnd.randint(0x20, 0x10ffff) if rnd.random() < 0.3 else rnd.randint(0x61, 0x7a)) for _ in range(rnd.randint(1, 4))).encode("utf-8", "replace").decode("utf-8", "replace"): value(depth + 1) for _ in range(rnd.randint(0, 4))}
            return [value(depth + 1) for _ in range(rnd.randint(0, 4))]

        n = 0
        for _ in range(3000):
            v = value()
            try:
                got = canonicalize(v)
            except CanonicalizationError:
                with self.assertRaises(jcs.JCSError):
                    jcs.canonicalize(v)
                continue
            self.assertEqual(got, jcs.canonicalize(v)); n += 1
            self.assertEqual(canonicalize(loads_strict(got)), got)  # idempotent through a parse
        self.assertGreater(n, 2500)


class LegacyChainsStillVerify(unittest.TestCase):
    """Migration, not a silent change: records without hash_alg verify under the old rule."""

    def test_legacy_chain_verifies(self):
        self.assertTrue(verify_chain(legacy_chain()))

    def test_legacy_record_restores_and_new_records_append_under_v04(self):
        old = legacy_chain(2)
        for r in old:
            r["launcher"] = "L"; r["policy_owner"] = "o"; r["tree_root"] = "t"
            raw = {k: v for k, v in r.items() if k != "record_hash"}
        # rebuild the legacy hashes after adding fields
        prev = "0" * 64
        import hashlib
        for r in old:
            r["prev_hash"] = prev; raw = {k: v for k, v in r.items() if k != "record_hash"}
            r["record_hash"] = hashlib.sha256((prev + canonical_json(raw)).encode()).hexdigest(); prev = r["record_hash"]
        eng = Engine.restore(example_policy(), old)
        eng.stop("t")
        chain = eng.records()
        self.assertNotIn("hash_alg", chain[0]); self.assertEqual(chain[-1]["hash_alg"], HASH_ALG)
        self.assertTrue(verify_chain(chain))

    def test_legacy_rule_still_rejects_int_spelling_of_integral_float(self):
        # Under the legacy rule this was the false-tamper case; it stays so for old records.
        changed = [json.loads(js_style(json.dumps(r))) for r in legacy_chain()]
        self.assertFalse(verify_chain(changed))

    def test_record_hash_dispatches_on_hash_alg(self):
        raw = {"seq": 1, "x": 1.0}
        self.assertNotEqual(record_hash("0" * 64, raw), record_hash("0" * 64, {**raw, "hash_alg": HASH_ALG}))


if __name__ == "__main__":
    unittest.main()
