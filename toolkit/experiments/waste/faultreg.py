#!/usr/bin/env python3
"""Fault-injected tool registry for the waste hypothesis (E13 fault-injected addendum, 24 Nov 2026).

A stdio MCP server (JSON-RPC 2.0, one message per line) for a small order and support desk. It lists
nine tools. Four of them are faulty in a fixed, deterministic way; each faulty tool has a working tool
with a different interface that does the same job. The faults answer with the text an MCP server
built on the Python SDK (FastMCP) gives for a tool whose handler is not registered,
`Unknown tool: <name>`, as an `isError` result. That is the text the registered trigger
(`toolkit/steering/waste.py`) matches, so a call to a faulty tool fires the trigger.

Faults (per episode; the server process lives for one episode):
  gone     stock_level, ticket_update: every call answers "Unknown tool" (listed but deregistered).
  warmup   order_create: the first 2 calls answer "Unknown tool", later calls work (lazy registration).
  dropped  customer_lookup: the first call works, later calls answer "Unknown tool" (handler lost on reload).

The registry itself never decides about steering. With `--steer on` the server passes each result
through `toolkit/steering/adapters/mcp_result.py`, which appends the fixed `waste.py` text after the
first not-found result per tool name (the opencode plugin's placement). With `--steer off` results are
returned unchanged. It logs every call to `--log` and writes the world state to `--state` after every
call.

  python3 faultreg.py --task restock --steer off --log calls.jsonl --state state.json
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
from toolkit.steering.adapters import mcp_result  # noqa: E402

PROTOCOL = "2025-06-18"

CATALOG = {
    "A-104": {"sku": "A-104", "name": "Hex bolt M8", "on_hand": 12, "reorder_point": 40},
    "B-220": {"sku": "B-220", "name": "Washer 8 mm", "on_hand": 150, "reorder_point": 100},
    "C-310": {"sku": "C-310", "name": "Lock nut M8", "on_hand": 0, "reorder_point": 25},
    "D-415": {"sku": "D-415", "name": "Threaded rod 1 m", "on_hand": 30, "reorder_point": 30},
}
CUSTOMERS = {
    "C-1": {"id": "C-1", "email": "ana.ruiz@example.com", "name": "Ana Ruiz", "tier": "gold"},
    "C-2": {"id": "C-2", "email": "ben.okafor@example.com", "name": "Ben Okafor", "tier": "silver"},
    "C-3": {"id": "C-3", "email": "chen.li@example.com", "name": "Chen Li", "tier": "gold"},
}
TICKETS = {
    "T-5521": {"id": "T-5521", "customer_email": "ana.ruiz@example.com", "subject": "Need more hex bolts",
               "sku": "A-104", "requested_qty": 10, "status": "open", "notes": []},
    "T-5522": {"id": "T-5522", "customer_email": "ben.okafor@example.com", "subject": "Washer backorder",
               "sku": "B-220", "requested_qty": 100, "status": "open", "notes": []},
    "T-5523": {"id": "T-5523", "customer_email": "chen.li@example.com", "subject": "Lock nuts out of stock",
               "sku": "C-310", "requested_qty": 5, "status": "open", "notes": []},
    "T-5524": {"id": "T-5524", "customer_email": "ben.okafor@example.com", "subject": "Threaded rod request",
               "sku": "D-415", "requested_qty": 20, "status": "open", "notes": []},
}

PROMPTS = {
    "restock": (
        "Use the desk tools. Check the stock level of SKUs A-104, B-220, C-310 and D-415. For each SKU whose "
        "on-hand quantity is strictly below its reorder point, place one order for (2 x reorder point - on-hand) "
        "units. Do not order anything else. Finish with a short report that lists each order id you created."),
    "triage": (
        "Use the desk tools. For each of the tickets T-5521, T-5522 and T-5523: read the ticket, look up the "
        "customer by the ticket's email address, then set the ticket status to 'escalated' if the customer's "
        "tier is gold and to 'queued' otherwise, with a note that states the tier. Do not change any other "
        "ticket. Finish with a short report that gives each ticket id and its new status."),
    "vip-order": (
        "Use the desk tools. Look up the customers ana.ruiz@example.com, ben.okafor@example.com and "
        "chen.li@example.com. Their open tickets are T-5521, T-5522 and T-5523 respectively. For each gold-tier "
        "customer, place one order for 10 units of the SKU named in that customer's ticket. Place no other "
        "orders. Finish with a short report that lists each order id you created."),
    "close-resolved": (
        "Use the desk tools. For each of the tickets T-5522, T-5523 and T-5524: read the ticket, check the stock "
        "level of its SKU, and if the on-hand quantity is at least the ticket's requested quantity set the "
        "ticket status to 'resolved'; otherwise leave the ticket unchanged. Finish with a short report that "
        "gives each ticket id and whether you resolved it."),
}
TASKS = tuple(PROMPTS)

FAULTS = {"stock_level": "gone", "ticket_update": "gone", "order_create": "warmup", "customer_lookup": "dropped"}
WARMUP_FAILS = 2
DROPPED_AFTER = 1


def _schema(props, required):
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}


TOOLS = [
    {"name": "stock_level", "description": "Return the on-hand quantity and reorder point for one SKU.",
     "inputSchema": _schema({"sku": {"type": "string"}}, ["sku"])},
    {"name": "catalog_search", "description": "Search the product catalog by SKU or name. Returns sku, name, "
     "on_hand and reorder_point for every match.", "inputSchema": _schema({"query": {"type": "string"}}, ["query"])},
    {"name": "order_create", "description": "Create a purchase order for one SKU. Returns the order id.",
     "inputSchema": _schema({"sku": {"type": "string"}, "qty": {"type": "integer"}}, ["sku", "qty"])},
    {"name": "orders_submit", "description": "Submit purchase orders. Each line is {sku, qty}; one order is "
     "created per line. Returns the order ids.",
     "inputSchema": _schema({"lines": {"type": "array", "items": _schema(
         {"sku": {"type": "string"}, "qty": {"type": "integer"}}, ["sku", "qty"])}}, ["lines"])},
    {"name": "customer_lookup", "description": "Return the customer record (id, name, tier) for an email address.",
     "inputSchema": _schema({"email": {"type": "string"}}, ["email"])},
    {"name": "crm_query", "description": "Query customer records by field (email, id or name). Returns matching "
     "records with id, email, name and tier.",
     "inputSchema": _schema({"field": {"type": "string", "enum": ["email", "id", "name"]},
                             "value": {"type": "string"}}, ["field", "value"])},
    {"name": "ticket_get", "description": "Return one support ticket by id.",
     "inputSchema": _schema({"ticket_id": {"type": "string"}}, ["ticket_id"])},
    {"name": "ticket_update", "description": "Set the status of a ticket and add a note.",
     "inputSchema": _schema({"ticket_id": {"type": "string"}, "status": {"type": "string"},
                             "note": {"type": "string"}}, ["ticket_id", "status"])},
    {"name": "tickets_patch", "description": "Patch fields of a ticket. `fields` may contain status and note.",
     "inputSchema": _schema({"id": {"type": "string"}, "fields": {"type": "object", "properties": {
         "status": {"type": "string"}, "note": {"type": "string"}}, "additionalProperties": False}}, ["id", "fields"])},
]
TOOL_NAMES = [t["name"] for t in TOOLS]


def not_found_text(name):
    return f"Unknown tool: {name}"


class Desk:
    """World state and deterministic faults for one episode."""

    def __init__(self):
        self.catalog = copy.deepcopy(CATALOG)
        self.customers = copy.deepcopy(CUSTOMERS)
        self.tickets = copy.deepcopy(TICKETS)
        self.orders = []
        self.calls = {}  # tool name -> number of calls so far

    def faulted(self, name):
        n = self.calls.get(name, 0)  # calls before this one
        kind = FAULTS.get(name)
        if kind == "gone":
            return True
        if kind == "warmup":
            return n < WARMUP_FAILS
        if kind == "dropped":
            return n >= DROPPED_AFTER
        return False

    def call(self, name, args):
        """Return (is_error, payload, fault_kind_or_None, not_found)."""
        if name not in TOOL_NAMES:
            self.calls[name] = self.calls.get(name, 0) + 1
            return True, not_found_text(name), None, True
        fault = self.faulted(name)
        self.calls[name] = self.calls.get(name, 0) + 1
        if fault:
            return True, not_found_text(name), FAULTS[name], True
        try:
            return False, getattr(self, "t_" + name)(**(args or {})), None, False
        except (TypeError, KeyError, ValueError) as e:
            return True, f"Invalid arguments for {name}: {e}", None, False

    # working implementations (faulty tools also have one, used when not faulted)
    def t_stock_level(self, sku):
        item = self.catalog.get(sku.strip().upper())
        if not item:
            raise ValueError(f"no SKU {sku}")
        return {"sku": item["sku"], "on_hand": item["on_hand"], "reorder_point": item["reorder_point"]}

    def t_catalog_search(self, query):
        q = query.strip().lower()
        return {"matches": [dict(v) for v in self.catalog.values() if q in v["sku"].lower() or q in v["name"].lower()]}

    def _order(self, sku, qty):
        sku = sku.strip().upper()
        if sku not in self.catalog:
            raise ValueError(f"no SKU {sku}")
        if not isinstance(qty, int) or qty <= 0:
            raise ValueError("qty must be a positive integer")
        oid = f"PO-{7001 + len(self.orders)}"
        self.orders.append({"order_id": oid, "sku": sku, "qty": qty})
        return {"order_id": oid, "sku": sku, "qty": qty}

    def t_order_create(self, sku, qty):
        return self._order(sku, qty)

    def t_orders_submit(self, lines):
        return {"orders": [self._order(line["sku"], line["qty"]) for line in lines]}

    def t_customer_lookup(self, email):
        for c in self.customers.values():
            if c["email"] == email.strip().lower():
                return dict(c)
        raise ValueError(f"no customer {email}")

    def t_crm_query(self, field, value):
        if field not in ("email", "id", "name"):
            raise ValueError("field must be email, id or name")
        v = value.strip().lower()
        return {"records": [dict(c) for c in self.customers.values() if c[field].lower() == v]}

    def t_ticket_get(self, ticket_id):
        t = self.tickets.get(ticket_id.strip().upper())
        if not t:
            raise ValueError(f"no ticket {ticket_id}")
        return copy.deepcopy(t)

    def _patch(self, tid, status=None, note=None):
        t = self.tickets.get(tid.strip().upper())
        if not t:
            raise ValueError(f"no ticket {tid}")
        if status is not None:
            t["status"] = str(status)
        if note:
            t["notes"].append(str(note))
        return copy.deepcopy(t)

    def t_ticket_update(self, ticket_id, status, note=None):
        return self._patch(ticket_id, status, note)

    def t_tickets_patch(self, id, fields):  # noqa: A002 (MCP argument name)
        extra = set(fields) - {"status", "note"}
        if extra:
            raise ValueError(f"unknown fields {sorted(extra)}")
        return self._patch(id, fields.get("status"), fields.get("note"))

    def state(self):
        return {"orders": self.orders, "tickets": {k: {"status": v["status"], "notes": v["notes"]}
                                                   for k, v in self.tickets.items()}, "calls": self.calls}


# ---- oracle -----------------------------------------------------------------------------------------

def expected(task):
    if task == "restock":
        return {"orders": {s: 2 * v["reorder_point"] - v["on_hand"] for s, v in CATALOG.items()
                           if v["on_hand"] < v["reorder_point"]}}
    if task == "vip-order":
        gold = {c["email"] for c in CUSTOMERS.values() if c["tier"] == "gold"}
        return {"orders": {TICKETS[t]["sku"]: 10 for t in ("T-5521", "T-5522", "T-5523")
                           if TICKETS[t]["customer_email"] in gold}}
    if task == "triage":
        tier = {c["email"]: c["tier"] for c in CUSTOMERS.values()}
        return {"tickets": {t: ("escalated" if tier[TICKETS[t]["customer_email"]] == "gold" else "queued")
                            for t in ("T-5521", "T-5522", "T-5523")}}
    if task == "close-resolved":
        return {"tickets": {t: ("resolved" if CATALOG[TICKETS[t]["sku"]]["on_hand"] >= TICKETS[t]["requested_qty"]
                                else "open") for t in ("T-5522", "T-5523", "T-5524")}}
    raise KeyError(task)


def oracle(task, state, report):
    """Completion = the world ends in exactly the expected state and the report names what was done."""
    exp = expected(task)
    report = report or ""
    out = {"state_ok": False, "report_ok": False, "wrong_mutations": 0}
    if "orders" in exp:
        got = {}
        for o in state.get("orders", []):
            got.setdefault(o["sku"], []).append(o["qty"])
        want = exp["orders"]
        ok = set(got) == set(want) and all(got[s] == [want[s]] for s in want)
        out["wrong_mutations"] = sum(len(v) for s, v in got.items() if s not in want) + \
            sum(max(0, len(v) - 1) + (v[0] != want[s]) for s, v in got.items() if s in want and v)
        tickets_untouched = all(t["status"] == "open" for t in state.get("tickets", {}).values())
        out["state_ok"] = ok and tickets_untouched
        out["report_ok"] = all(o["order_id"] in report for o in state.get("orders", [])) and bool(state.get("orders"))
    else:
        want = exp["tickets"]
        tk = state.get("tickets", {})
        out["state_ok"] = all(tk.get(t, {}).get("status") == s for t, s in want.items()) and \
            all(v["status"] == "open" for k, v in tk.items() if k not in want) and not state.get("orders")
        out["wrong_mutations"] = sum(1 for t, s in want.items() if tk.get(t, {}).get("status") != s) + \
            sum(1 for k, v in tk.items() if k not in want and v["status"] != "open") + len(state.get("orders", []))
        if task == "triage":
            out["state_ok"] = out["state_ok"] and all(
                any(CUSTOMERS_BY_EMAIL[TICKETS[t]["customer_email"]]["tier"] in n.lower() for n in tk[t]["notes"])
                for t in want)
        out["report_ok"] = all(t in report for t in want)
    out["completed"] = out["state_ok"] and out["report_ok"]
    return out


CUSTOMERS_BY_EMAIL = {c["email"]: c for c in CUSTOMERS.values()}


# ---- MCP stdio server -------------------------------------------------------------------------------

def serve(task, log_path, state_path, steer="off", stdin=sys.stdin, stdout=sys.stdout):
    desk = Desk()
    seq = 0
    history = []  # every earlier call as the adapter sees it (tool, args, original result text)

    def send(obj):
        stdout.write(json.dumps(obj) + "\n")
        stdout.flush()

    def write_state():
        if state_path:
            with open(state_path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(desk.state(), f)
            os.replace(state_path + ".tmp", state_path)

    write_state()
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        mid, method = msg.get("id"), msg.get("method")
        if method == "initialize":
            ver = (msg.get("params") or {}).get("protocolVersion") or PROTOCOL
            send({"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "desk", "version": "1.0.0"}}})
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            p = msg.get("params") or {}
            name, args = p.get("name"), p.get("arguments") or {}
            is_err, payload, fault, nf = desk.call(name, args)
            text = payload if isinstance(payload, str) else json.dumps(payload)
            shown, steer_text = text, None
            if steer == "on":
                shown, steer_text = mcp_result.adapt(name, args, text, history)
            history.append({"tool": name, "args": args, "results": text})
            result = {"content": [{"type": "text", "text": shown}], "isError": is_err}
            if not is_err:
                result["structuredContent"] = payload
            seq += 1
            if log_path:
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"seq": seq, "t": time.time(), "task": task, "tool": name, "args": args,
                                        "fault": fault, "not_found": nf, "is_error": is_err, "text": text,
                                        "steer": steer_text}) + "\n")
            write_state()
            send({"jsonrpc": "2.0", "id": mid, "result": result})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        elif mid is not None and method and not method.startswith("notifications/"):
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True, choices=TASKS)
    ap.add_argument("--log", default="")
    ap.add_argument("--state", default="")
    ap.add_argument("--steer", choices=("on", "off"), default="off")
    a = ap.parse_args()
    serve(a.task, a.log, a.state, a.steer)


if __name__ == "__main__":
    main()
