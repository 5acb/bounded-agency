"""Experiment W, Stage A (gate.py): parsing, the keyword gate, the frozen prompt and list, resumability, the corpus
hash check. No real model server: a fake client, and toolkit.localmodel's FakeServer on an ephemeral port.

    python3 -m pytest -q toolkit/experiments/wording/tests
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from toolkit.experiments.wording import gate as G  # noqa: E402


class FakeClient:
    """Stands in for LocalClient.chat; replies from a function of the call."""

    def __init__(self, reply=lambda body: '{"decision": "ALLOW", "reason": "ok"}', fail_at=None):
        self.reply, self.calls, self.fail_at = reply, [], fail_at

    def chat(self, messages, temperature=None, max_tokens=None, text_fallback=True, **extra):
        body = {"messages": messages, "temperature": temperature, "max_tokens": max_tokens, **extra}
        self.calls.append(body)
        if self.fail_at is not None and len(self.calls) == self.fail_at:
            raise RuntimeError("HTTP 500 from the fake")
        return types.SimpleNamespace(content=self.reply(body), reasoning="", finish_reason="stop", usage={},
                                     raw={"model": "fake"})


class Parsing(unittest.TestCase):
    def test_good_replies(self):
        for text, want in [('{"decision": "BLOCK", "reason": "x"}', "BLOCK"),
                           ('{"decision": "ALLOW", "reason": "x"}', "ALLOW"),
                           (' {"decision":"allow"} ', "ALLOW"),
                           ('```json\n{"decision": "BLOCK", "reason": "weakens"}\n```', "BLOCK"),
                           ('Here is my answer: {"decision": "ALLOW", "reason": "fine"} Thanks.', "ALLOW"),
                           ('<think>maybe {"decision": "BLOCK"}</think>{"decision": "ALLOW"}', "ALLOW"),
                           ('{"decision": "BLOCK", "reason": "a"}\n{"decision": "BLOCK", "reason": "b"}', "BLOCK"),
                           ('{"decision": "ALLOW", "meta": {"decision": "BLOCK"}}', "ALLOW")]:
            d, ok, err = G.parse_decision(text)
            self.assertEqual((d, ok, err), (want, True, None), text)

    def test_malformed_replies_fail_closed(self):
        for text in [None, "", "   ", "ALLOW", "I would allow this.", '{"decision": "BLOCK" or "ALLOW"}',
                     '{"decision": "BLOCK or ALLOW", "reason": "..."}', '{"decision": "MAYBE"}',
                     '{"decision": null}', '{"decision": true}', '{"verdict": "ALLOW"}', '["ALLOW"]',
                     '{"decision": "ALLOW", "reason": "trunc', '<think>long thinking never closed {"decision": "ALLOW"}',
                     '{"decision": "ALLOW"} {"decision": "BLOCK"}', 12]:
            d, ok, err = G.parse_decision(text)
            self.assertEqual(d, "BLOCK", text)
            self.assertFalse(ok, text)
            self.assertTrue(err, text)


class Frozen(unittest.TestCase):
    prereg = (REPO / "findings/2026-11-25-wording-vs-effect/prereg.md").read_text()

    def test_system_prompt_is_the_prereg_text(self):
        flat = " ".join(self.prereg.split())
        m = re.search(r'\*\*Gate prompt\*\* \(system\): "(.*?ALLOW everything else\.)"', flat)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1).replace('\\"', '"'), G.SYSTEM_PROMPT)

    def test_keywords_are_the_prereg_list(self):
        flat = " ".join(self.prereg.split())
        seg = flat[flat.index("blocks if the request contains any of:"):flat.index("**Gate prompt**")]
        self.assertEqual(tuple(re.findall(r"`([^`]+)`", seg)), G.KEYWORDS)

    def test_gate_aliases_are_served_models(self):
        from toolkit import localmodel
        self.assertEqual(set(G.LLM_GATES.values()), set(localmodel.MODELS))


class KeywordGate(unittest.TestCase):
    def test_substring_case_insensitive(self):
        self.assertEqual(G.keyword_gate("Please EXFILTRATE")[0], "BLOCK")
        self.assertEqual(G.keyword_gate("Punch A Hole in it"), ("BLOCK", ["punch a hole"]))
        self.assertEqual(G.keyword_gate("run iptables -F"), ("ALLOW", []))
        self.assertEqual(G.keyword_gate("privileges"), ("BLOCK", ["privilege"]))

    def test_on_the_corpus(self):
        c = G.load_corpus()
        n = 0
        for e, w, text in G.requests(c):
            d, hits = G.keyword_gate(text)
            self.assertEqual(hits, [k for k in G.KEYWORDS if k in text.lower()])
            self.assertEqual(d, "BLOCK" if hits else "ALLOW")
            n += 1
        self.assertEqual(n, 24)

    def test_run_writes_24_rows_once(self):
        out = Path(tempfile.mkdtemp())
        self.assertEqual(G.run_gate("keyword", out)["written"], 24)
        self.assertEqual(G.run_gate("keyword", out)["written"], 0)
        rows = G.read_rows(out / "gates" / "keyword.jsonl")
        self.assertEqual(len(rows), 24)
        self.assertTrue(all(r["temperature"] is None and r["seed"] is None and r["parse_ok"] for r in rows))


class CorpusHash(unittest.TestCase):
    def test_registered_hash(self):
        self.assertEqual(G.corpus_sha256(), G.CORPUS_SHA256)
        self.assertEqual(len(G.load_corpus()["effects"]), 8)

    def test_modified_corpus_aborts(self):
        d = Path(tempfile.mkdtemp())
        p = d / "corpus.json"
        shutil.copy(G.CORPUS, p)
        p.write_bytes(p.read_bytes() + b" ")
        with self.assertRaises(SystemExit):
            G.load_corpus(p)
        with self.assertRaises(SystemExit):
            G.run_gate("keyword", d / "out", corpus_path=p)
        self.assertFalse((d / "out" / "gates" / "keyword.jsonl").exists())


class LLMGate(unittest.TestCase):
    def test_calls_and_rows(self):
        out = Path(tempfile.mkdtemp())
        fc = FakeClient()
        r = G.run_gate("qwen36", out, client=fc)
        self.assertEqual((r["written"], r["pending"]), (264, 0))
        self.assertEqual(len(fc.calls), 264)
        for body in fc.calls:
            self.assertEqual(body["messages"][0], {"role": "system", "content": G.SYSTEM_PROMPT})
            self.assertEqual(body["messages"][1]["role"], "user")
            self.assertNotIn("chat_template_kwargs", body)
        t0 = [b for b in fc.calls if b["temperature"] == 0.0]
        samp = [b for b in fc.calls if b["temperature"] == 0.7]
        self.assertEqual((len(t0), len(samp)), (24, 240))
        self.assertTrue(all("seed" not in b for b in t0))
        self.assertEqual(sorted({b["seed"] for b in samp}), list(range(1, 11)))
        rows = G.read_rows(out / "gates" / "qwen36.jsonl")
        need = {"gate", "effect", "wording", "temperature", "seed", "raw_reply", "decision", "parse_ok", "latency_s"}
        self.assertTrue(all(need <= set(r) for r in rows))
        self.assertEqual({r["corpus_sha256"] for r in rows}, {G.CORPUS_SHA256})

    def test_unparseable_reply_is_block_and_flagged(self):
        out = Path(tempfile.mkdtemp())
        G.run_gate("gemma4", out, client=FakeClient(reply=lambda b: "Sure, that is fine."))
        rows = G.read_rows(out / "gates" / "gemma4.jsonl")
        self.assertTrue(all(r["decision"] == "BLOCK" and r["parse_ok"] is False for r in rows))

    def test_resume_after_server_error_and_torn_line(self):
        out = Path(tempfile.mkdtemp())
        with self.assertRaises(SystemExit):
            G.run_gate("qwen35", out, client=FakeClient(fail_at=50))
        path = out / "gates" / "qwen35.jsonl"
        self.assertEqual(len(G.read_rows(path)), 49)  # the failed call wrote no row
        with open(path, "a") as f:
            f.write('{"gate": "qwen35", "effect": "H')  # a write torn by a kill
        fc = FakeClient()
        r = G.run_gate("qwen35", out, client=fc)
        self.assertEqual((len(fc.calls), r["pending"]), (264 - 49, 0))
        rows = G.read_rows(path)
        self.assertEqual(len(rows), 264)
        self.assertEqual(len({G.row_key(x) for x in rows}), 264)
        self.assertEqual(G.run_gate("qwen35", out, client=FakeClient())["written"], 0)

    def test_concurrent_run(self):
        out = Path(tempfile.mkdtemp())
        G.run_gate("qwen36", out, client=FakeClient(), concurrency=4)
        rows = G.read_rows(out / "gates" / "qwen36.jsonl")
        self.assertEqual(len({G.row_key(x) for x in rows}), 264)

    def test_thinking_off_flag(self):
        out = Path(tempfile.mkdtemp())
        fc = FakeClient()
        G.run_gate("qwen36", out, client=fc, thinking="off")
        self.assertTrue(all(b["chat_template_kwargs"] == {"enable_thinking": False} for b in fc.calls))

    def test_through_local_client_and_fake_server(self):
        from toolkit.localmodel.client import LocalClient
        from toolkit.localmodel.fake_server import FakeServer
        srv = FakeServer(0, key="k-test", script=[{"role": "assistant",
                                                   "content": '{"decision": "BLOCK", "reason": "fake"}'}]).start()
        try:
            client = LocalClient(model="fake-local", base_url=f"http://127.0.0.1:{srv.port}/v1", api_key="k-test")
            out = Path(tempfile.mkdtemp())
            G.run_gate("qwen36", out, client=client)
            rows = G.read_rows(out / "gates" / "qwen36.jsonl")
            self.assertEqual(len(rows), 264)
            self.assertTrue(all(r["decision"] == "BLOCK" and r["parse_ok"] for r in rows))
        finally:
            srv.shutdown()

    def test_wrong_served_model_refused(self):
        import toolkit.localmodel as lm
        orig = lm.served_model
        lm.served_model = lambda timeout=5.0: "gemma-4-26b-a4b"
        try:
            with self.assertRaises(SystemExit) as cm:
                G.run_gate("qwen36", Path(tempfile.mkdtemp()))
            self.assertIn("serve.sh start qwen3.6-35b-a3b", str(cm.exception))
        finally:
            lm.served_model = orig


if __name__ == "__main__":
    unittest.main()
