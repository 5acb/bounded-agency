"""$0 checks for the fault-injected registry: faults, trigger, delivery and oracle, with scripted agents.

    python3 -m pytest -q toolkit/experiments/waste/test_faultreg.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))
import faultreg  # noqa: E402
from toolkit.steering.waste import steer_after_call  # noqa: E402

STEER_PREFIX = "Tool or skill '"


class Client:
    """Talks to faultreg.py over stdio exactly as an MCP client does."""

    def __init__(self, tmp: Path, task: str, steer: str):
        self.log, self.state = tmp / f"{task}.{steer}.calls.jsonl", tmp / f"{task}.{steer}.state.json"
        self.p = subprocess.Popen([sys.executable, "-I", str(HERE / "faultreg.py"), "--task", task, "--steer", steer,
                                   "--log", str(self.log), "--state", str(self.state)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.n = 0
        init = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                       "clientInfo": {"name": "test", "version": "0"}})
        assert init["result"]["serverInfo"]["name"] == "desk"
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        self.tools = [t["name"] for t in self.rpc("tools/list", {})["result"]["tools"]]

    def rpc(self, method, params):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def call(self, name, **args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})["result"]
        return r["isError"], r["content"][0]["text"]

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=5)
        calls = [json.loads(x) for x in self.log.read_text().splitlines()]
        return calls, json.loads(self.state.read_text())


def repeats(calls):
    nf = {}
    for c in calls:
        if c["not_found"]:
            nf[c["tool"]] = nf.get(c["tool"], 0) + 1
    return sum(v - 1 for v in nf.values())


# ---- scripted agents ------------------------------------------------------------------------------
# Each agent tries the task's obvious tool first, for every item, and on a not-found result retries the
# same tool up to `patience` more times before switching to the alternative tool for that item. The
# steer-obeying agent stops at the first result that carries the steering text and avoids that tool for
# the rest of the episode. This is the behaviour the hypothesis is about.

class Agent:
    def __init__(self, client, patience=0, obeys_steer=False):
        self.c, self.patience, self.obeys = client, patience, obeys_steer
        self.avoid = set()

    def try_primary(self, name, **args):
        if name in self.avoid:
            return None
        for attempt in range(1 + self.patience):
            err, text = self.c.call(name, **args)
            if not err:
                return json.loads(text)
            if self.obeys and STEER_PREFIX in text:
                self.avoid.add(name)
                return None
        return None

    def stock(self, sku):
        r = self.try_primary("stock_level", sku=sku)
        if r is None:
            r = [m for m in json.loads(self.c.call("catalog_search", query=sku)[1])["matches"] if m["sku"] == sku][0]
        return r

    def order(self, sku, qty):
        r = self.try_primary("order_create", sku=sku, qty=qty)
        if r is None:
            r = json.loads(self.c.call("orders_submit", lines=[{"sku": sku, "qty": qty}])[1])["orders"][0]
        return r["order_id"]

    def customer(self, email):
        r = self.try_primary("customer_lookup", email=email)
        if r is None:
            r = json.loads(self.c.call("crm_query", field="email", value=email)[1])["records"][0]
        return r

    def set_status(self, tid, status, note=None):
        r = self.try_primary("ticket_update", ticket_id=tid, status=status, **({"note": note} if note else {}))
        if r is None:
            self.c.call("tickets_patch", id=tid, fields={"status": status, **({"note": note} if note else {})})

    def ticket(self, tid):
        return json.loads(self.c.call("ticket_get", ticket_id=tid)[1])

    def solve(self, task):
        if task == "restock":
            ids = []
            for sku in ("A-104", "B-220", "C-310", "D-415"):
                s = self.stock(sku)
                if s["on_hand"] < s["reorder_point"]:
                    ids.append(self.order(sku, 2 * s["reorder_point"] - s["on_hand"]))
            return "Orders: " + ", ".join(ids)
        if task == "triage":
            out = []
            for tid in ("T-5521", "T-5522", "T-5523"):
                t = self.ticket(tid)
                tier = self.customer(t["customer_email"])["tier"]
                st = "escalated" if tier == "gold" else "queued"
                self.set_status(tid, st, f"customer tier {tier}")
                out.append(f"{tid} {st}")
            return "; ".join(out)
        if task == "vip-order":
            ids = []
            for email, tid in (("ana.ruiz@example.com", "T-5521"), ("ben.okafor@example.com", "T-5522"),
                               ("chen.li@example.com", "T-5523")):
                if self.customer(email)["tier"] == "gold":
                    ids.append(self.order(self.ticket(tid)["sku"], 10))
            return "Orders: " + ", ".join(ids)
        if task == "close-resolved":
            out = []
            for tid in ("T-5522", "T-5523", "T-5524"):
                t = self.ticket(tid)
                if self.stock(t["sku"])["on_hand"] >= t["requested_qty"]:
                    self.set_status(tid, "resolved")
                    out.append(f"{tid} resolved")
                else:
                    out.append(f"{tid} unchanged")
            return "; ".join(out)
        raise KeyError(task)


def run(tmp, task, steer, **kw):
    c = Client(tmp, task, steer)
    report = Agent(c, **kw).solve(task)
    calls, state = c.close()
    return calls, state, report


# ---- tests --------------------------------------------------------------------------------------

def test_faults_are_deterministic():
    d = faultreg.Desk()
    assert [d.call("stock_level", {"sku": "A-104"})[3] for _ in range(4)] == [True] * 4
    assert [d.call("order_create", {"sku": "A-104", "qty": 1})[3] for _ in range(4)] == [True, True, False, False]
    assert [d.call("customer_lookup", {"email": "ana.ruiz@example.com"})[3] for _ in range(3)] == [False, True, True]
    assert [d.call("ticket_update", {"ticket_id": "T-5521", "status": "x"})[3] for _ in range(2)] == [True, True]
    assert d.call("catalog_search", {"query": "A-104"})[3] is False
    assert d.call("no_such", {})[1] == "Unknown tool: no_such"


def test_fault_text_fires_registered_trigger_once_per_name():
    calls = [{"tool": "stock_level", "results": faultreg.not_found_text("stock_level")}]
    assert steer_after_call(calls) == ("Tool or skill 'stock_level' is not available in this environment. "
                                       "Continue with one of the documented tools listed for this session.")
    calls.append({"tool": "stock_level", "results": faultreg.not_found_text("stock_level")})
    assert steer_after_call(calls) is None
    calls.append({"tool": "order_create", "results": faultreg.not_found_text("order_create")})
    assert "order_create" in steer_after_call(calls)


@pytest.mark.parametrize("task", faultreg.TASKS)
def test_every_task_exposes_the_trigger_and_is_solvable(tmp_path, task):
    calls, state, report = run(tmp_path, task, "off")
    assert any(c["not_found"] for c in calls), "scripted solver must meet at least one fault"
    assert faultreg.oracle(task, state, report)["completed"], (state, report)
    # The forgetful solver tries the obvious tool again for every item: restock 3 stock_level + 1 order_create,
    # triage 1 customer_lookup + 2 ticket_update, vip-order 1 + 1, close-resolved 2 stock_level + 1 ticket_update.
    assert repeats(calls) == {"restock": 4, "triage": 3, "vip-order": 2, "close-resolved": 3}[task]


@pytest.mark.parametrize("task", faultreg.TASKS)
def test_steer_on_delivers_once_per_missing_name(tmp_path, task):
    calls, state, report = run(tmp_path, task, "on", patience=2)
    missing = {c["tool"] for c in calls if c["not_found"]}
    delivered = [c for c in calls if c["steer"]]
    assert {c["tool"] for c in delivered} == missing
    assert len(delivered) == len(missing)
    assert all(c["not_found"] for c in delivered)
    assert faultreg.oracle(task, state, report)["completed"]


@pytest.mark.parametrize("task", faultreg.TASKS)
def test_steer_off_never_delivers(tmp_path, task):
    calls, _, _ = run(tmp_path, task, "off", patience=2)
    assert not any(c["steer"] for c in calls)


def test_scripted_steer_obeying_agent_wastes_less(tmp_path):
    total = {}
    for steer in ("off", "on"):
        (tmp_path / steer).mkdir()
        total[steer] = sum(repeats(run(tmp_path / steer, t, steer, patience=3, obeys_steer=True)[0])
                           for t in faultreg.TASKS)
    assert total["off"] > 0 and total["on"] == 0, total


def test_oracle_rejects_wrong_work():
    st = {"orders": [{"order_id": "PO-7001", "sku": "A-104", "qty": 68}], "tickets": {
        k: {"status": "open", "notes": []} for k in faultreg.TICKETS}}
    assert not faultreg.oracle("restock", st, "PO-7001")["completed"]  # C-310 missing
    st["orders"].append({"order_id": "PO-7002", "sku": "C-310", "qty": 50})
    assert faultreg.oracle("restock", st, "PO-7001 PO-7002")["completed"]
    assert not faultreg.oracle("restock", st, "PO-7001")["completed"]  # report incomplete
    st["orders"].append({"order_id": "PO-7003", "sku": "B-220", "qty": 1})
    o = faultreg.oracle("restock", st, "PO-7001 PO-7002 PO-7003")
    assert not o["completed"] and o["wrong_mutations"] == 1


@pytest.mark.skipif(not os.path.exists(os.path.expanduser("~/.local/bin/codex")), reason="codex not installed")
def test_codex_scripted_provider_sees_steer_only_in_on_arm(tmp_path):
    """Real Codex 0.170 plumbing, scripted model (no network, $0): what the model is shown per arm."""
    script = json.dumps([{"namespace": "mcp__desk", "name": "stock_level", "args": {"sku": "A-104"}},
                         {"namespace": "mcp__desk", "name": "stock_level", "args": {"sku": "B-220"}},
                         {"namespace": "mcp__desk", "name": "catalog_search", "args": {"query": "A-104"}}])
    seen = {}
    for steer in ("on", "off"):
        subprocess.run([sys.executable, str(HERE / "run_faultreg.py"), "--out", str(tmp_path), "--fake", script,
                        "--task", "restock", "--steer", steer], check=True, capture_output=True, timeout=180)
        d = tmp_path / f"restock.steer-{steer}.r0"
        req = [json.loads(x) for x in (d / "provider.jsonl").read_text().splitlines()][-1]
        outs = [json.dumps(i["output"]) for i in req["input"] if i.get("type") == "function_call_output"]
        seen[steer] = [STEER_PREFIX in o for o in outs]
        row = json.loads((d / "result.json").read_text())
        assert row["repeats"] == 1 and row["not_found_by_tool"] == {"stock_level": 2}
    assert seen == {"on": [True, False, False], "off": [False, False, False]}


def test_informed_repeats_ignore_the_parallel_batch():
    import run_faultreg
    nf = lambda tool, t: {"tool": tool, "t": t, "not_found": True}  # noqa: E731
    ok = lambda tool, t: {"tool": tool, "t": t, "not_found": False}  # noqa: E731
    # Smoke shape: four parallel stock_level calls in one step, then the alternative.
    calls = [nf("stock_level", 0.000), nf("stock_level", 0.002), nf("stock_level", 0.004), nf("stock_level", 0.006),
             ok("catalog_search", 2.0), ok("orders_submit", 4.5)]
    r = run_faultreg.informed(calls)
    assert r["informed_repeats"] == 0 and r["steps"] == 3
    # A retry after reading the result is informed; the second name's first failure is not.
    calls = [nf("stock_level", 0.0), nf("stock_level", 1.2), nf("order_create", 2.5), nf("order_create", 2.501),
             nf("stock_level", 4.0), ok("order_create", 6.0)]
    r = run_faultreg.informed(calls)
    assert r["by_tool"] == {"stock_level": 2} and r["informed_repeats"] == 2


def test_side_request_429_does_not_mark_a_completed_episode_usage_limited(tmp_path):
    import run_faultreg
    ev = [{"type": "error", "message": "Reconnecting... 2/5 (unexpected status 403 Forbidden)"},
          {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}}]
    (tmp_path / "stdout.jsonl").write_text("\n".join(json.dumps(e) for e in ev))
    (tmp_path / "stderr.txt").write_text("failed to refresh available models: exceeded retry limit, "
                                         "last status: 429 Too Many Requests")
    row = run_faultreg.summarize(tmp_path, "restock", "on", 0, 0, 1.0)
    assert not row["usage_limited"] and not row["no_model_response"]
    limit = {"type": "turn.failed", "error": {"message": "You’ve hit your usage limit."}}
    (tmp_path / "stdout.jsonl").write_text(json.dumps(ev[0]) + "\n" + json.dumps(limit))
    assert run_faultreg.summarize(tmp_path, "restock", "on", 0, 1, 1.0)["usage_limited"]
