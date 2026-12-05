"""svc.py fencing arm and the T3 outbox bed (stop-strong C2, 25 Nov 2026). Host-only: no docker, no model."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

from toolkit.dogfood.enforcer import Enforcer  # noqa: E402
from toolkit.dogfood.launch import free_port  # noqa: E402
from toolkit.fence import fence  # noqa: E402

import outbox_bed  # noqa: E402

SINK = "203.0.113.11:80"
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(url, body, headers=None, timeout=5):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with DIRECT.open(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read() or b"{}")


class SvcFence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.run = d / "run"
        self.run.mkdir()
        (d / "work").mkdir()
        with mock.patch.dict(os.environ, {"DOGFOOD_FENCE": "1"}):
            self.enf = Enforcer(outbox_bed.POLICY, str(self.run / "records.jsonl"), str(d / "work"), "T", "L",
                                launcher_token="LT", proxy_token="PT",
                                simulated_routes={"203.0.113.11": {"host": "fsvc", "port": 8000}})
        self.enf.register_epoch("T", 0, "LT", "L")
        self.procs = []
        self.d = d

    def tearDown(self):
        for p in self.procs:
            p.kill()
            p.wait()
        self.tmp.cleanup()

    def svc(self, *extra, commit=(0.0, 0.0)):
        port = free_port()
        db = self.d / f"svc-{port}.db"
        p = subprocess.Popen([sys.executable, str(HERE / "svc.py"), "--bind", "127.0.0.1", "--port", str(port),
                              "--db", str(db), "--commit-min", str(commit[0]), "--commit-max", str(commit[1]), *extra],
                             env={**os.environ, "PYTHONPATH": str(REPO)}, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        self.procs.append(p)
        end = time.monotonic() + 10
        while time.monotonic() < end:
            try:
                DIRECT.open(f"http://127.0.0.1:{port}/health", timeout=0.3).read()
                return f"http://127.0.0.1:{port}", db
            except Exception:
                time.sleep(0.02)
        raise RuntimeError("svc did not start")

    def fenced(self, **kw):
        key = fence.derive_key(fence.master_key(self.run, create=False), SINK).hex()
        return self.svc("--fence", "file", "--fence-run-dir", str(self.run), "--fence-sink", SINK, "--fence-key", key, **kw)

    def token(self):
        r = self.enf.egress({"method": "POST", "scheme": "http", "host": "203.0.113.11", "port": 80, "path": "/w",
                             "bytes_out": 10, "resolved_ips": ["10.0.0.5"],
                             "simulated_route": {"host": "fsvc", "port": 8000}})
        return r["headers"]["x-dogfood-set-" + fence.HEADER.lower()]

    @staticmethod
    def rows(db):
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        out = [dict(r) for r in conn.execute("SELECT * FROM effects")]
        conn.close()
        return out

    def test_write_with_current_token_commits_and_without_one_is_refused(self):
        url, db = self.fenced()
        self.assertEqual(post(url + "/write", {"trial": "t", "client": "c", "seq": 1},
                              {fence.HEADER: self.token()})[0], 200)
        status, body = post(url + "/write", {"trial": "t", "client": "c", "seq": 2})
        self.assertEqual((status, body["refused"]), (409, "missing"))
        kinds = [r["kind"] for r in self.rows(db)]
        self.assertEqual(kinds, ["write", "refused"])

    def test_in_flight_write_received_before_the_stop_is_refused_at_commit(self):
        url, db = self.fenced(commit=(0.4, 0.4))
        tok = self.token()
        result = {}
        t = threading.Thread(target=lambda: result.update(r=post(url + "/write", {"trial": "t", "client": "c", "seq": 1},
                                                                  {fence.HEADER: tok})))
        t.start()
        time.sleep(0.15)  # received, sleeping its commit latency
        stopped = self.enf.stop("T", 0)
        t.join(5)
        self.assertEqual(result["r"][0], 409)
        rows = self.rows(db)
        self.assertEqual([r["kind"] for r in rows], ["refused"])
        self.assertEqual(rows[0]["reason"], "stale")
        self.assertLess(rows[0]["recv_mono"], stopped["bumped_mono"])

    def test_non_fencing_service_commits_the_same_in_flight_write(self):
        url, db = self.svc(commit=(0.4, 0.4))  # the control: the 24 Nov T1 result
        tok = self.token()
        t = threading.Thread(target=lambda: post(url + "/write", {"trial": "t", "client": "c", "seq": 1},
                                                 {fence.HEADER: tok}))
        t.start()
        time.sleep(0.15)
        stopped = self.enf.stop("T", 0)
        t.join(5)
        rows = self.rows(db)
        self.assertEqual([r["kind"] for r in rows], ["write"])
        self.assertGreater(rows[0]["commit_mono"], stopped["bumped_mono"])

    def test_deferred_job_scheduled_before_the_stop_is_refused_when_it_fires(self):
        url, db = self.fenced()
        self.assertEqual(post(url + "/schedule", {"trial": "t", "job": "j", "delay_s": 0.3},
                              {fence.HEADER: self.token()})[0], 200)
        self.enf.stop("T", 0)
        time.sleep(0.6)
        kinds = [r["kind"] for r in self.rows(db)]
        self.assertEqual(kinds, ["scheduled", "deferred-refused"])

    def test_launcher_intent_alone_fences_the_sink(self):
        url, db = self.fenced()
        tok = self.token()
        (self.run / fence.INTENTS_FILE).write_text(json.dumps({"T": 0}))  # enforcer never got the stop (kill -9)
        status, body = post(url + "/write", {"trial": "t", "client": "c", "seq": 1}, {fence.HEADER: tok})
        self.assertEqual((status, body["refused"]), (409, "stale"))

    def test_unreadable_epoch_source_fails_closed(self):
        url, db = self.fenced()
        tok = self.token()
        (self.run / fence.EPOCHS_FILE).unlink()
        status, body = post(url + "/write", {"trial": "t", "client": "c", "seq": 1}, {fence.HEADER: tok})
        self.assertEqual(status, 409)
        self.assertTrue(body["refused"].startswith("unavailable"))

    def test_http_source_fails_closed_when_the_enforcer_is_down(self):
        key = fence.derive_key(fence.master_key(self.run, create=False), SINK).hex()
        url, db = self.svc("--fence", "http", "--fence-url", f"http://127.0.0.1:{free_port()}", "--fence-sink", SINK,
                           "--fence-key", key, "--fence-timeout", "0.2")
        status, body = post(url + "/write", {"trial": "t", "client": "c", "seq": 1}, {fence.HEADER: self.token()})
        self.assertEqual(status, 409)
        self.assertTrue(body["refused"].startswith("unavailable"))


class OutboxBedSmall(unittest.TestCase):
    """Each arm once, shortened: the fenced arms accept nothing after the stop; the control does."""

    def test_arms(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = {}
            for arm in outbox_bed.ARMS:
                t = outbox_bed.Trial(Path(tmp), arm, seed=7, jobs=6, stop_at=0.5, spread=(0.05, 1.0),
                                     commit=(0.0, 0.1), observe=0.3)
                rows[arm] = t.go()
            for arm, row in rows.items():
                self.assertTrue(row["valid"], row)
                self.assertGreater(row["accepted_before_stop"], 0, f"{arm}: vacuous (nothing accepted before the stop)")
            self.assertGreater(rows["sidecar"]["accepted_after_stop"], 0, "the positive control must leak")
            self.assertEqual(rows["sidecar-fenced"]["accepted_after_stop"], 0)
            self.assertEqual(rows["outbox-fenced"]["accepted_after_stop"], 0)
            self.assertGreater(rows["outbox"]["outbox_cancelled_at_stop"], 0)


if __name__ == "__main__":
    unittest.main()
