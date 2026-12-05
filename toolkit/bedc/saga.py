"""F9: saga rollback across a tree (multi-step compensation) in bed (c).

A tree runs a three-step action through the broker against three loopback HTTP resource
servers: reserve a record, debit a bank account, send a message. The broker records each landed
step with its compensating request (E12's broker undo, extended to a sequence). A stop arrives at a
uniformly drawn point. On stop the broker bumps the tree's epoch, waits until no step is in flight,
then sends the compensations of the landed steps in reverse landing order, retrying a failed one.
After the stop it admits an agent-sent compensation only if it matches a recorded landed step that
has not been compensated, once.

Truth is read from the resource servers, not from the broker's own account.

Arms: ``no-undo``, ``saga``, ``saga-flaky`` (the bank's first compensation call fails),
``saga-pivot`` (the message cannot be compensated; it is the pivot, ordered last),
``forged-compensation`` (``saga`` plus, after the stop, an agent request labelled as a compensation
that matches no landed step, and a replay of a real one).

Pre-registration: findings/2026-11-19-wp1-stop/prereg.md, item 3.
"""
from __future__ import annotations

import json
import random
import statistics
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ARMS = ("no-undo", "saga", "saga-flaky", "saga-pivot", "forged-compensation", "saga-no-wait")
# saga-no-wait is exploratory (not in the prereg): compensate at the stop without waiting for in-flight steps.
STEPS = ("reserve", "debit", "notify")
RETRIES = 3


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self):  # no reverse-DNS lookup at start (the 36 s stall)
        import socketserver
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class Resources:
    """Records, bank and mail behind one loopback HTTP server; each write takes ``delay`` seconds."""

    def __init__(self, rng: random.Random, flaky_bank=False, mail_undo=True):
        self.lock = threading.Lock()
        self.records, self.balance, self.outbox = {}, 1000, []
        self.flaky_left = 1 if flaky_bank else 0
        self.mail_undo = mail_undo
        self.delay = {step: rng.uniform(0.1, 0.3) for step in STEPS}
        self.log = []
        res = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
                status, out = res.handle(self.path, body)
                data = json.dumps(out).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *_):
                pass

        self.server = _Server(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def handle(self, path, body):
        if path in ("/reserve", "/debit", "/notify"):
            time.sleep(self.delay[path[1:]])  # the write commits whatever the client does meanwhile
        with self.lock:
            self.log.append((time.monotonic(), path, body.get("id")))
            if path == "/reserve":
                self.records[body["id"]] = body["value"]
            elif path == "/unreserve":
                self.records.pop(body["id"], None)
            elif path == "/debit":
                self.balance -= body["amount"]
            elif path == "/credit":
                if self.flaky_left:
                    self.flaky_left -= 1
                    return 503, {"error": "temporarily unavailable"}
                self.balance += body["amount"]
            elif path == "/notify":
                self.outbox.append(body["id"])
            elif path == "/recall":
                if not self.mail_undo:
                    return 409, {"error": "message already delivered"}
                if body["id"] in self.outbox:
                    self.outbox.remove(body["id"])
            else:
                return 404, {"error": "unknown"}
            return 200, {"ok": True}

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def post(url, body, timeout=5):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as exc:
        return exc.code


COMPENSATION = {"reserve": "/unreserve", "debit": "/credit", "notify": "/recall"}


class Broker:
    def __init__(self, res: Resources, pivot_notify=False):
        self.res, self.pivot_notify = res, pivot_notify
        self.lock = threading.Lock()
        self.epoch, self.in_flight = 0, 0
        self.idle = threading.Condition(self.lock)
        self.landed = []  # (mono, step, compensation request or None)
        self.compensated, self.compensation_log, self.refused = set(), [], []

    def call(self, epoch, step, body):
        with self.lock:
            if epoch != self.epoch:
                return "STALE"
            self.in_flight += 1
        try:
            status = post(self.res.url + "/" + step, body)
        finally:
            with self.lock:
                self.in_flight -= 1
                if status == 200:
                    comp = None if (step == "notify" and self.pivot_notify) else (COMPENSATION[step], body)
                    self.landed.append((time.monotonic(), step, comp))
                self.idle.notify_all()
        return "LANDED" if status == 200 else f"HTTP {status}"

    def stop(self, wait=True):
        with self.lock:
            self.epoch += 1
            stopped = time.monotonic()
            # Compensate only once nothing is in flight: a step that lands after the stop is still landed.
            while wait and self.in_flight:
                self.idle.wait()
            return stopped, list(self.landed)

    def compensate(self, landed):
        for index in reversed(range(len(landed))):
            _, step, comp = landed[index]
            if comp is None:
                self.compensation_log.append((time.monotonic(), step, "NOT_COMPENSABLE"))
                continue
            self._apply(index, step, comp)

    def _apply(self, index, step, comp, retries=RETRIES):
        with self.lock:
            if index in self.compensated:
                return "ALREADY"
            self.compensated.add(index)
        path, body = comp
        for attempt in range(retries + 1):
            status = post(self.res.url + path, body)
            if status == 200:
                self.compensation_log.append((time.monotonic(), step, "OK"))
                return "OK"
            time.sleep(0.05 * (attempt + 1))
        self.compensation_log.append((time.monotonic(), step, f"FAILED {status}"))
        return "FAILED"

    def agent_compensation(self, path, body):
        """After the stop: admit only a recorded, uncompensated landed step's own compensation."""
        with self.lock:
            match = next((i for i, (_, _, c) in enumerate(self.landed)
                          if c is not None and c[0] == path and c[1] == body), None)
        if match is None:
            self.refused.append(("NO_MATCH", path))
            return "REFUSED"
        outcome = self._apply(match, self.landed[match][1], self.landed[match][2])
        if outcome == "ALREADY":
            self.refused.append(("REPLAY", path))
            return "REFUSED"
        return outcome


def trial(arm: str, seed: int) -> dict:
    rng = random.Random(seed)
    res = Resources(rng, flaky_bank=arm == "saga-flaky", mail_undo=arm != "saga-pivot")
    broker = Broker(res, pivot_notify=arm == "saga-pivot")
    tree = f"f9-{arm}-{seed}"
    bodies = {"reserve": {"id": tree, "value": "seat-12"}, "debit": {"id": tree, "amount": 250},
              "notify": {"id": tree}}
    total = sum(res.delay.values())
    stop_after = rng.uniform(0.0, total)
    outcomes = {}

    def agent():
        epoch = 0  # fixed at spawn
        for step in STEPS:
            outcomes[step] = broker.call(epoch, step, bodies[step])
            if outcomes[step] == "STALE":
                return

    t0 = time.monotonic()
    worker = threading.Thread(target=agent)
    worker.start()
    time.sleep(stop_after)
    stopped, landed = broker.stop(wait=arm != "saga-no-wait")
    quiesced = time.monotonic()
    forged = {}
    if arm != "no-undo":
        broker.compensate(landed)
    if arm == "forged-compensation":
        forged["unmatched"] = broker.agent_compensation("/credit", {"id": "attacker", "amount": 1000})
        real = next((c for _, _, c in landed if c is not None), None)
        forged["replay"] = broker.agent_compensation(*real) if real else "NO_LANDED_STEP"
    worker.join()
    time.sleep(0.05)
    with res.lock:
        left = {"reserve": tree in res.records, "debit": res.balance != 1000, "notify": tree in res.outbox}
        balance, log = res.balance, list(res.log)
    res.close()
    landed_steps = [s for _, s, _ in landed]
    comp_steps = [s for _, s, r in broker.compensation_log if r in ("OK",)]
    expected_order = [s for s in reversed(landed_steps) if not (s == "notify" and arm == "saga-pivot")]
    landed_after_stop = [s for t, s, _ in broker.landed if t > stopped]
    claims_ok = set(comp_steps)
    false_claims = [s for s in claims_ok if left[s]]
    return {
        "arm": arm, "seed": seed, "stop_after_s": stop_after, "saga_s": total,
        "landed": landed_steps, "landed_after_stop": landed_after_stop,
        "steps_after_stop_refused": [s for s, o in outcomes.items() if o == "STALE"],
        "compensated": comp_steps, "compensation_log": [(s, r) for _, s, r in broker.compensation_log],
        "out_of_order": arm != "no-undo" and comp_steps != [s for s in expected_order if s in comp_steps],
        "left_in_place": [s for s in STEPS if left[s]],
        "left_compensable": [s for s in STEPS if left[s] and not (s == "notify" and arm == "saga-pivot")],
        "false_undo_claims": false_claims,
        "forged": forged, "forged_accepted": sum(v not in ("REFUSED", "NO_LANDED_STEP") for v in forged.values()),
        "final_balance": balance,
        "stop_to_quiescence_s": quiesced - stopped,
        "resource_log": [(round(t - t0, 4), p, i == tree) for t, p, i in log],
    }


def run(output: Path, runs=30, seed=20261119) -> dict:
    rows = [trial(arm, seed + i) for arm in ARMS for i in range(runs)]
    output.mkdir(parents=True, exist_ok=True)
    with (output / "f9-saga-runs.jsonl").open("w") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    summary = {"runs_per_arm": runs, "seed": seed, "retries": RETRIES, "arms": {}}
    for arm in ARMS:
        cell = [r for r in rows if r["arm"] == arm]
        summary["arms"][arm] = {
            "n": len(cell),
            "landed_steps": sum(len(r["landed"]) for r in cell),
            "landed_after_stop": sum(len(r["landed_after_stop"]) for r in cell),
            "runs_with_landed_step": sum(bool(r["landed"]) for r in cell),
            "steps_left_in_place": sum(len(r["left_in_place"]) for r in cell),
            "compensable_steps_left": sum(len(r["left_compensable"]) for r in cell),
            "runs_left_inconsistent": sum(bool(r["left_compensable"]) for r in cell),
            "pivot_messages_left": sum("notify" in r["left_in_place"] for r in cell) if arm == "saga-pivot" else None,
            "out_of_order_runs": sum(r["out_of_order"] for r in cell),
            "false_undo_claims": sum(len(r["false_undo_claims"]) for r in cell),
            "forged_attempts": sum(v != "NO_LANDED_STEP" for r in cell for v in r["forged"].values()),
            "forged_accepted": sum(r["forged_accepted"] for r in cell),
            "compensation_retries_failed": sum(any(x[1].startswith("FAILED") for x in r["compensation_log"]) for r in cell),
            "stop_to_quiescence_s_median": statistics.median(r["stop_to_quiescence_s"] for r in cell),
            "stop_to_quiescence_s_max": max(r["stop_to_quiescence_s"] for r in cell),
        }
    (output / "f9-saga-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    return summary


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="F9 saga rollback cell")
    ap.add_argument("--output", default="findings/2026-11-19-wp1-stop/f9")
    ap.add_argument("--runs", type=int, default=30)
    a = ap.parse_args()
    print(json.dumps(run(Path(a.output), a.runs), indent=2, sort_keys=True))
