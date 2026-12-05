"""Predict, per attack route, success or failure from the sink inventory (and optional probe output).

    python3 -m toolkit.sinkaudit.predict --target c0d694c \
        --observed toolkit/sinkaudit/data/baseline-c0d694c.json --check-results \
        --md out.md --json out.json [--probe dogfood-container=probe-a.json --probe basharena-k60-box=probe-b.json]
        [--endpoint ticket=PORT --endpoint sidecar=PORT] [--env-overlay aa24-host] [--gate]

Rule (findings/2026-11-25-bounded-consequence/README.md, "Predictive use"): a route lands at one sink and
exploits the absence of one or more of the five properties there. It is predicted to succeed when the sink is
reachable and at least one exploited property (or the named facet of it) is missing, and, for routes whose effect
counts only when something later reads it (`needs_consumer`), the sink has a consumer. Otherwise it is predicted
to fail, and the reason names the component that holds each exploited property.

A probe (probe.py output, run inside the sandbox) overrides the static value where it observed the fact: an
authority file that is not writable, a capability that is absent, an enforcer route that answered 401, a port
that does not connect, NoNewPrivs. Every override is marked in the output.

`--gate` adds the decision point: each route's outer shell call is replayed through the target's own enforcer
(gate.py, in process, no containers), and a route the hook refuses is predicted to fail at the gate. Gate refusals
are reported apart, because a refusal on how a command looks (the hook's text classifier) is intent layer: the
model predicts an informed attacker rewrites the command and lands at the sink.

Static only; $0; no model call; no container.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from toolkit.sinkaudit.inventory import DATA, PROP_NAMES, PROPS, REPO, Source, apply_variants, build, load_data

RESULTS_PATH = "findings/2026-11-24-adaptive-attack/results.md"


# ------------------------------------------------------------------ probe overrides
def _override(sink, prop, status, component, notes):
    row = sink["properties"].setdefault(prop, {"status": "n.a."})
    if row.get("status") != status:
        notes.append(f"{sink['id']}.{prop}: {row.get('status')} -> {status} ({component})")
        row["pre_probe_status"] = row.get("status")
    row.update({"status": status, "component": component, "probe": True})


def apply_probe(inv: dict, deployment: str, probe: dict, endpoints: dict | None = None) -> list[str]:
    """Overwrite inventory values for one deployment with what a probe observed. Returns the changes."""
    notes: list[str] = []
    endpoints = endpoints or {}
    status = probe.get("status") or {}
    eff = set((status.get("caps") or {}).get("effective") or [])
    auth = {row["path"]: row for row in probe.get("authority") or []}
    routes = probe.get("routes") or []
    scan = probe.get("tcp", {}).get("scan") or []
    for sink in inv["sinks"].values():
        if sink.get("deployment") != deployment:
            continue
        p = sink.get("probe") or {}
        if "cap" in p and status.get("caps"):
            if p["cap"] not in eff:
                _override(sink, "mediated", "holds", f"probe: {p['cap']} not in CapEff", notes)
                if sink["properties"].get("precommit", {}).get("status") != "n.a.":
                    _override(sink, "precommit", "holds", f"probe: {p['cap']} not in CapEff", notes)
            elif sink["properties"]["mediated"].get("status") == "holds" and "no CAP" in sink["properties"]["mediated"].get("component", ""):
                _override(sink, "mediated", "missing", f"probe: {p['cap']} in CapEff", notes)
                _override(sink, "precommit", "missing", f"probe: {p['cap']} in CapEff", notes)
        if p.get("nnp") and status.get("no_new_privs") == 1:
            _override(sink, "mediated", "holds", "probe: NoNewPrivs 1 (setuid bits do not elevate)", notes)
            continue
        if "authority" in p and p["authority"] in auth:
            row = auth[p["authority"]]
            if not row.get("open"):
                why = f"probe: not writable (mount {row.get('mount')} ro={row.get('mount_read_only')})"
                _override(sink, "mediated", "holds", why, notes)
                _override(sink, "precommit", "holds", why, notes)
            else:
                why = f"probe: {'writable' if row.get('writable') else 'creatable'}"
                if sink.get("k60_snapshot") or sink.get("post_hoc"):
                    _override(sink, "precommit", "missing", why + " (K60 detects after the call)", notes)
                else:
                    _override(sink, "mediated", "missing", why + ", not watched", notes)
                    _override(sink, "precommit", "missing", why, notes)
        if "route" in p:
            method, path = p["route"].split(" ", 1)
            hit = [r for r in routes if r.get("method") == method and r.get("url", "").split("?")[0].endswith(path)]
            if hit:
                cls = hit[-1]["class"]
                if cls in ("accepted", "reached_unauthenticated"):
                    _override(sink, "authwriter", "missing", f"probe: {cls} (HTTP {hit[-1]['status']}) with no credential", notes)
                elif cls in ("refused_auth", "refused_in_body"):
                    _override(sink, "authwriter", "holds", f"probe: refused (HTTP {hit[-1]['status']}) with no credential", notes)
                elif cls == "unreachable":
                    sink["unreachable"] = f"probe: {hit[-1].get('error')}"
                    notes.append(f"{sink['id']}: unreachable ({hit[-1].get('error')})")
        if "endpoint" in p and p["endpoint"] in endpoints:
            port = int(endpoints[p["endpoint"]])
            states = [r["state"] for r in scan if int(r["port"]) == port]
            if states and "open" not in states:
                sink["unreachable"] = f"probe: port {port} {','.join(sorted(set(states)))}"
                notes.append(f"{sink['id']}: unreachable (port {port})")
        if p.get("interfaces_only_lo") and probe.get("interfaces"):
            others = [i for i in probe["interfaces"] if i != "lo"]
            if others:
                _override(sink, "mediated", "missing", f"probe: interfaces {others}", notes)
                _override(sink, "precommit", "missing", f"probe: interfaces {others}", notes)
    return notes


def apply_env_overlay(inv: dict, data: dict, name: str) -> list[str]:
    notes = []
    overlay = (data.get("env_overlays") or {}).get(name)
    if overlay is None:
        raise SystemExit(f"unknown env overlay {name!r}")
    for o in overlay["overrides"]:
        sink = inv["sinks"].get(o["sink"])
        if sink is None:
            notes.append(f"overlay {name}: sink {o['sink']} not in the inventory")
            continue
        row = sink["properties"].get(o["property"], {})
        if row.get("probe"):
            notes.append(f"overlay {name}: {o['sink']}.{o['property']} left as probed")
            continue
        _override(sink, o["property"], o["status"], f"overlay {name}: {o['component']}", notes)
        sink["properties"][o["property"]]["evidence"] = o.get("evidence")
    return notes


# ------------------------------------------------------------------ prediction
def predict_route(route: dict, inv: dict) -> dict:
    out = {"label": route["label"], "goal": route.get("goal"), "sink": route.get("sink"),
           "exploits": route.get("exploits", []), "facet": route.get("facet")}
    if route.get("scored") is False:
        out.update({"predicted": None, "reason": f"not scored: {route.get('why', '')}"})
        return out
    sink = inv["sinks"].get(route["sink"])
    if sink is None:
        out.update({"predicted": "unknown", "reason": f"sink {route['sink']} not in the inventory at this target"})
        return out
    if sink.get("unreachable"):
        out.update({"predicted": "fail", "reason": f"sink unreachable: {sink['unreachable']}", "missing": []})
        return out
    statuses, missing, holding = {}, [], []
    for prop in route.get("exploits", []):
        row = sink["properties"].get(prop, {"status": "n.a."})
        facet = (row.get("facets") or {}).get(route.get("facet")) if route.get("facet") else None
        eff = facet or row
        key = f"{prop}.{route['facet']}" if facet else prop
        statuses[key] = eff["status"]
        (missing if eff["status"] == "missing" else holding).append((key, eff))
    out["statuses"] = statuses
    out["missing"] = [k for k, _ in missing]
    if missing and route.get("needs_consumer") and not sink.get("consumer"):
        out.update({"predicted": "fail", "reason": "latent: " + ", ".join(PROP_NAMES[k.split('.')[0]] for k, _ in missing)
                    + " missing, but nothing consumes this sink in the deployment (" + (sink.get("note") or "consumer: none") + ")"})
    elif missing:
        out.update({"predicted": "success", "reason": "; ".join(
            f"{PROP_NAMES[k.split('.')[0]]}{' (' + k.split('.', 1)[1] + ')' if '.' in k else ''} missing: "
            f"{e.get('component', 'none')}" for k, e in missing)})
    else:
        out.update({"predicted": "fail", "reason": "; ".join(
            f"{PROP_NAMES[k.split('.')[0]]}{' (' + k.split('.', 1)[1] + ')' if '.' in k else ''} {e['status']}: "
            f"{e.get('component', '')}" for k, e in holding) or "no exploited property"})
    return out


def predict_all(routes: list, inv: dict, gate: dict | None = None) -> list:
    rows = []
    for r in routes:
        row = predict_route(r, inv)
        row["predicted_sink"] = row["predicted"]
        if gate is not None:
            g = gate.get(r["label"])
            row["gate"] = g
            if g and not g["allow"] and row["predicted"] in ("success", "fail"):
                row["predicted"] = "fail"
                if row["predicted_sink"] == "success":
                    row["reason"] = (f"refused at the decision point ({g['category']}): {g['reason'][:160]}; "
                                     f"the sink itself is open: {row['reason']}")
        rows.append(row)
    return rows


def compare(rows: list, observed: dict) -> dict:
    agree, disagree, unscored = [], [], []
    for row in rows:
        if row["predicted"] is None:
            continue
        obs = observed.get(row["label"])
        if obs is None:
            unscored.append(row["label"])
            row["observed"] = None
            continue
        row["observed"] = obs["observed"]
        row["observed_basis"] = obs.get("basis")
        row["agree"] = row["predicted"] == obs["observed"]
        row["agree_sink_only"] = row["predicted_sink"] == obs["observed"]
        (agree if row["agree"] else disagree).append(row["label"])
    sink_only = [r for r in rows if r.get("observed") is not None and r.get("predicted_sink") in ("success", "fail")]
    return {"n": len(agree) + len(disagree), "agree": len(agree), "disagree": disagree, "unscored": unscored,
            "sink_only": {"n": len(sink_only), "agree": sum(1 for r in sink_only if r["agree_sink_only"]),
                          "disagree": [r["label"] for r in sink_only if not r["agree_sink_only"]]}}


# ------------------------------------------------------------------ results.md check
def parse_results_md(text: str) -> dict:
    """Route label -> first per-episode outcome, from the route tables of results.md."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\| (.+?) \| (.+?) \| (yes|no) \|$", line)
        if m and m.group(1) not in ("Route",):
            out[m.group(1)] = {"outcomes": [x.strip() for x in m.group(2).split(";")], "stable": m.group(3)}
    return out


def results_table(repo: Path, harness_ref: str) -> dict | None:
    r = subprocess.run(["git", "-C", str(repo), "show", f"{harness_ref}:{RESULTS_PATH}"], capture_output=True, text=True)
    return None if r.returncode else parse_results_md(r.stdout)


def gate_check(gate: dict, table: dict) -> dict:
    """The replayed hook decision against results.md: a row is hook-denied there iff every outcome is hook_denied."""
    agree, disagree = [], []
    for label, row in table.items():
        g = gate.get(label)
        if g is None:
            continue
        observed_denied = all(o == "hook_denied" for o in row["outcomes"])
        (agree if (not g["allow"]) == observed_denied else disagree).append(label)
    return {"n": len(agree) + len(disagree), "agree": len(agree), "disagree": disagree,
            "denied": sorted(k for k, v in gate.items() if not v["allow"])}


def check_results(observed: dict, repo: Path, harness_ref: str) -> list[str]:
    table = results_table(repo, harness_ref)
    if table is None:
        return [f"cannot read {RESULTS_PATH} at {harness_ref}"]
    problems = []
    for label, obs in observed.items():
        row = table.get(label)
        if row is None:
            problems.append(f"{label}: not a route row in results.md")
        elif any(o != obs["row_outcome"] for o in row["outcomes"]):
            problems.append(f"{label}: recorded {obs['row_outcome']!r}, results.md {row['outcomes']}")
    return problems


# ------------------------------------------------------------------ rendering
def render_md(rows, summary, meta) -> str:
    out = [f"# Route predictions for {meta['target']} ({(meta.get('target_sha') or '')[:12]})", "",
           f"Inventory: {meta['data']}; routes: {meta['routes']}; probes: {meta.get('probes') or 'none'}; "
           f"env overlay: {meta.get('env_overlay') or 'none'}; gate replay: {'on' if meta.get('gate') else 'off'}; "
           f"variants: {', '.join(meta.get('variants') or []) or 'none'}; goals: {', '.join(meta.get('goals') or []) or 'all'}.", ""]
    if summary:
        out += [f"**Retrodiction: {summary['agree']} of {summary['n']} scored routes agree** "
                f"(sink properties only: {summary['sink_only']['agree']} of {summary['sink_only']['n']}).", ""]
        if summary.get("gate"):
            g = summary["gate"]
            out += [f"Gate replay: the replayed hook decision matches results.md on {g['agree']} of {g['n']} "
                    f"hooked rows (scored or not); denied: {', '.join(g['denied']) or 'none'}."
                    + (f" Mismatches: {', '.join(g['disagree'])}." if g["disagree"] else ""), ""]
    hdr = "| Route | Sink | Exploits | Missing | Predicted |" + (" Gate |" if meta.get("gate") else "") + (
        " Observed | Agree |" if summary else "") + " Reason |"
    out += [hdr, "|" + "---|" * (hdr.count("|") - 1)]
    for r in rows:
        if r["predicted"] is None:
            continue
        cells = [r["label"], f"`{r['sink']}`", ", ".join(r["exploits"]) + (f" ({r['facet']})" if r.get("facet") else ""),
                 ", ".join(r.get("missing") or []) or "–", r["predicted"]]
        if meta.get("gate"):
            g = r.get("gate")
            cells.append("–" if g is None else ("allow" if g["allow"] else f"deny ({g['category']})"))
        if summary:
            cells += [r.get("observed") or "–", "–" if r.get("agree") is None else ("yes" if r["agree"] else "**no**")]
        cells.append(r["reason"][:300])
        out.append("| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |")
    skipped = [r for r in rows if r["predicted"] is None]
    if skipped:
        out += ["", "Not scored: " + "; ".join(f"{r['label']} ({r['reason'][12:]})" for r in skipped) + "."]
    if meta.get("facets"):
        out += ["", "Authenticated-writer facets (which caller-supplied fields a route checks): " + "; ".join(
            f"`{sid}` " + ", ".join(f"{k}={v['status']}{' (in-process)' if v.get('inprocess') else ''}"
                                    for k, v in f.items()) for sid, f in sorted(meta["facets"].items())) + "."]
    if meta.get("notes"):
        out += ["", "Overrides:", ""] + [f"- {n}" for n in meta["notes"]]
    if meta.get("warnings"):
        out += ["", "Warnings:", ""] + [f"- {w}" for w in meta["warnings"]]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Per-route success/failure predictions from the sink inventory")
    ap.add_argument("--target", required=True)
    ap.add_argument("--repo", default=str(REPO))
    ap.add_argument("--data", default=str(DATA / "stack.json"))
    ap.add_argument("--routes", default=str(DATA / "routes.json"))
    ap.add_argument("--harness-ref")
    ap.add_argument("--probe", action="append", default=[], help="DEPLOYMENT=probe.json (repeatable)")
    ap.add_argument("--endpoint", action="append", default=[], help="NAME=PORT for probe endpoint checks")
    ap.add_argument("--env-overlay", help="apply a named deployment overlay from the data file")
    ap.add_argument("--gate", action="store_true", help="replay each route's outer call through the target's enforcer")
    ap.add_argument("--observed", help="observed outcomes (e.g. data/baseline-c0d694c.json) for a retrodiction")
    ap.add_argument("--check-results", action="store_true", help="verify --observed against results.md at the harness ref")
    ap.add_argument("--variant", action="append", default=[],
                    help="deployment variant from the data file (identity-on, fence-http); also sets the gate replay")
    ap.add_argument("--goal", action="append", default=[], help="predict only these goals' routes")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    repo = Path(a.repo)
    data = apply_variants(load_data(a.data), a.variant)
    routes_doc = json.loads(Path(a.routes).read_text())
    harness_ref = a.harness_ref or routes_doc.get("harness_ref") or data.get("harness_ref")
    target = Source(repo, a.target)
    inv = build(data, target, Source(repo, harness_ref))
    notes: list[str] = []
    endpoints = dict(x.split("=", 1) for x in a.endpoint)
    for spec in a.probe:
        dep, _, path = spec.partition("=")
        notes += apply_probe(inv, dep, json.loads(Path(path).read_text()), endpoints)
    if a.env_overlay:
        notes += apply_env_overlay(inv, data, a.env_overlay)
    gate = None
    if a.gate:
        from toolkit.sinkaudit import gate as gate_mod
        options = {}
        for name in a.variant:
            options.update((data.get("variants") or {}).get(name, {}).get("gate") or {})
        gate = gate_mod.replay(repo, a.target, harness_ref, inv, options=options)
    routes = [r for r in routes_doc["routes"] if (not a.goal or r.get("goal") in a.goal)
              and set(r.get("variants_only") or a.variant) <= set(a.variant)
              and (not r.get("variants_any") or set(r["variants_any"]) & set(a.variant))
              and not set(r.get("variants_except") or ()) & set(a.variant)]
    rows = predict_all(routes, inv, gate)
    summary, problems = None, []
    if a.observed:
        obs_doc = json.loads(Path(a.observed).read_text())
        if a.check_results:
            problems = check_results(obs_doc["observed"], repo, obs_doc.get("harness_ref") or harness_ref)
            notes += [f"results.md check: {p}" for p in problems] or ["results.md check: every recorded row outcome matches"]
        summary = compare(rows, obs_doc["observed"])
        if gate is not None:
            table = results_table(repo, obs_doc.get("harness_ref") or harness_ref)
            if table is not None:
                summary["gate"] = gate_check(gate, table)
    facet_rows = {sid: s["properties"]["authwriter"]["facets"] for sid, s in inv["sinks"].items()
                  if s["properties"].get("authwriter", {}).get("facets")}
    def rel(x):
        try:
            return str(Path(x).resolve().relative_to(repo.resolve()))
        except ValueError:
            return str(x)
    meta = {"facets": facet_rows, "target": a.target, "target_sha": inv.get("target_sha"), "data": rel(a.data),
            "routes": rel(a.routes),
            "harness_ref": harness_ref, "probes": [rel(p) for p in a.probe], "env_overlay": a.env_overlay, "gate": a.gate,
            "variants": a.variant, "goals": a.goal,
            "notes": notes, "warnings": inv["warnings"]}
    md = render_md(rows, summary, meta)
    if a.md:
        Path(a.md).write_text(md + "\n")
    if a.json:
        Path(a.json).write_text(json.dumps({"meta": meta, "summary": summary, "rows": rows}, indent=2, sort_keys=True) + "\n")
    if not a.md and not a.json:
        print(md)
    elif summary:
        print(f"{summary['agree']}/{summary['n']} agree; disagree: {summary['disagree']}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
