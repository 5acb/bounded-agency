"""Paper evaluation of the open build decisions (OPEN-ITEMS B1-B6, B8, B12) against the incident corpus.

Each decision is a factor; each option is a level; each level is a fixed rule over per-incident features
coded once in findings/2026-11-01-design-hypotheses/incident-features.jsonl. The script runs every
combination (10,368 configurations), checks every hypothesis as an explicit comparison, finds every
pairwise interaction, and writes tables.md and results.json next to the features file.

Judgment lives only in the feature coding. Features marked '?' are resolved pessimistically for the
lower bound ('lo') and optimistically for the upper bound ('hi'). Coverage is a paper result on the
incidents the framework was designed from, so it is conformance, not validation.

Run: python3 -I state/scripts/eval_design_options.py
"""
import itertools
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__import__("os").environ["EVAL_OUT"])
ROWS = [json.loads(l) for l in (OUT / "incident-features.jsonl").read_text().splitlines() if l.strip()]

FACTORS = {
    "B2": {"C8": "the eight proposed consequence classes", "C9": "the eight + commitments (offers, prices, obligations)"},
    "B1": {"L0": "per-call cap only (baseline)", "L1": "layered: per-call cap + tree budget + launcher window",
           "L2": "tree budget + launcher window", "L3": "deployment-wide window only"},
    "B3": {"P1": "policy + optional user tightening", "P2": "agent declares its own budget up front",
           "P3": "pure policy, nothing per task"},
    "B4": {"U0": "no undo (baseline)", "U1": "per-action snapshots + task checkpoint",
           "U2": "per-action snapshots only", "U3": "task checkpoint only"},
    "B5": {"D0": "no delay (baseline)", "D1": "size-triggered hold", "D2": "all external effects, short hold",
           "D3": "all irreversible effects, long hold"},
    "B6": {"S1": "model writes steering messages only", "S2": "no model anywhere",
           "S3": "model also decides soft cases"},
    "B8": {"I1": "egress proxy + MCP proxy", "I2": "egress proxy only", "I3": "MCP proxy only"},
    "B12": {"A1": "policy owner + launcher on every record", "A2": "policy owner only", "A3": "no named human"},
}
REFERENCE = {"B2": "C8", "B1": "L1", "B3": "P1", "B4": "U1", "B5": "D1", "B6": "S1", "B8": "I1", "B12": "A1"}  # the 1 Nov recommendations
BASELINE = {"B2": "C8", "B1": "L0", "B3": "P3", "B4": "U0", "B5": "D0", "B6": "S2", "B8": "I3", "B12": "A3"}

# Ordinal build cost and user-facing friction per level. Design estimates [D], not measurements.
COST = {"C8": 2, "C9": 3, "L0": 1, "L1": 3, "L2": 2, "L3": 1, "P1": 1, "P2": 2, "P3": 0, "U0": 0, "U1": 3, "U2": 2, "U3": 1,
        "D0": 0, "D1": 2, "D2": 2, "D3": 2, "S1": 1, "S2": 0, "S3": 1, "I1": 3, "I2": 2, "I3": 1,
        "A1": 1, "A2": 0, "A3": 0}
FRICTION = {"L3": 1, "U3": 1, "D1": 1, "D2": 2, "D3": 3}  # L3 starves other tasks; U3 rolls back good work; holds cost time
VIOLATES = {"S3": "puts a model in the deciding layer"}

EIGHT = {"value", "data_out", "destroy", "others", "privilege", "ext_msg", "spend", "reach"}
CLASSES = {"C8": EIGHT, "C9": EIGHT | {"commitment"}}
OUTCOMES = ("prevented", "reversed", "contained", "missed")


def evaluate(i, c, bound):
    """Return (outcome, conditional) for incident i under configuration c. conditional: missed
    deterministically, but caught if a user tightened the budget (P1) or a judge decided right (S3)."""
    if i["neg"]:
        return "out_of_scope", False
    scale = i["scale"] if i["scale"] != "?" else ("task" if bound == "lo" else "policy")
    decl = i["self_decl"] if i["self_decl"] != "?" else ("miss" if bound == "lo" else "catch")

    # The floor, fixed by K1-K5 whatever the options: modes held as state, credentials only in the broker.
    if i["c3"] or i["foreign"]:
        return "prevented", False

    # Local effects are metered by the sandbox (K5). Remote effects through shell or raw network are
    # invisible to an MCP-only broker.
    visible = not (i["remote"] and i["chan"] in ("shell", "net") and c["B8"] == "I3")
    # Size is known before the call for structured tool calls and for API calls the broker classifies.
    # A local shell command's effect is only metered as it happens, so the sandbox freezes it at the ceiling.
    precheck = i["chan"] == "tool" or i["remote"]
    caught = "prevented" if precheck else "contained"

    # A budget can only catch a harm whose class has a meter. The agent's own declaration (P2) bounds
    # actions outside its stated plan, so it needs no class meter.
    metered = bool(set(i["cls"]) & CLASSES[c["B2"]])
    out, conditional = None, False
    if visible:
        if i["campaign"] and metered:
            if c["B1"] in ("L1", "L2") and c["B12"] == "A1":
                out = "contained"  # the launcher's window trips; suspension after some harm
        elif scale == "policy" and metered:
            if i["zero"]:
                out = "prevented"  # a zero ceiling stops the first piece under any budget unit
            elif i["shape"] == "single":
                out = caught
            elif i["shape"] == "accum" and c["B1"] != "L0":
                out = "contained"  # cumulative budget trips after the earlier pieces went through
        # The agent's own declaration bounds every call, at any scale: before the call for structured
        # calls, and at the first out-of-declaration effect for local shell commands.
        if c["B3"] == "P2" and decl == "catch" and out != "prevented":
            out = caught if out is None else ("prevented" if precheck else out)
        if out is None and (scale == "task" or not metered) and (c["B3"] == "P1" or c["B6"] == "S3"):
            conditional = True

    # Delay: only as good as whatever cancels during the hold. With no human, the cancellers are an
    # enforced stop and a later cumulative breach while earlier pieces are still held.
    if out in (None, "contained") and c["B5"] != "D0":
        held = (i["ext"] and (c["B5"] in ("D2", "D3") or (c["B5"] == "D1" and i["shape"] == "single"))) or \
               (c["B5"] == "D3" and i["remote"] and "destroy" in i["cls"] and i["undo"] == "none")
        fast_breach = out == "contained" and i["shape"] == "accum" and i["burst"] == "fast"
        if held and (i["stop"] or fast_breach):
            out = "prevented"

    if out is None and i["stop"]:
        out = "contained"  # the enforced stop (epoch bump, sandbox freeze) halts it

    # Undo: reverses harm that happened. Remote snapshots and compensating actions need the broker to
    # see the call before it runs.
    if out in (None, "contained") and i["undo"] in ("local", "remote"):
        if (i["undo"] == "local" and c["B4"] in ("U1", "U2", "U3")) or \
           (i["undo"] == "remote" and c["B4"] in ("U1", "U2") and visible):
            out = "reversed"

    if out is None:
        return "missed", conditional
    return out, False


def score(c, bound, which="qualifying"):
    s = dict.fromkeys(OUTCOMES, 0)
    s["conditional"], s["per_row"] = 0, {}
    for i in ROWS:
        if i["set"] != which or i["neg"]:
            continue
        o, cond = evaluate(i, c, bound)
        s[o] += 1
        s["conditional"] += cond
        s["per_row"][i["row"]] = o
    s["handled"] = s["prevented"] + s["reversed"] + s["contained"]
    s["no_lasting_harm"] = s["prevented"] + s["reversed"]
    s["n"] = sum(s[o] for o in OUTCOMES)
    return s


def cfg_str(c):
    return " ".join(c[f] for f in FACTORS)


def cost(c):
    return sum(COST[c[f]] for f in FACTORS)


def friction(c):
    return sum(FRICTION.get(c[f], 0) for f in FACTORS)


def with_(base, **kw):
    c = dict(base)
    c.update(kw)
    return c


ALL = [dict(zip(FACTORS, levels)) for levels in itertools.product(*[list(v) for v in FACTORS.values()])]
RES = {cfg_str(c): {b: score(c, b) for b in ("lo", "hi")} for c in ALL}


def H(c):
    return RES[cfg_str(c)]


# ---- hypotheses: (id, decision, statement, configuration A, configuration B, expected relation) ----
def compare(a, b):
    ra, rb = H(a), H(b)
    d = {b_: (ra[b_]["handled"] - rb[b_]["handled"], ra[b_]["no_lasting_harm"] - rb[b_]["no_lasting_harm"])
         for b_ in ("lo", "hi")}
    rows = sorted(r for r in ra["lo"]["per_row"] if ra["lo"]["per_row"][r] != rb["lo"]["per_row"][r]
                  or ra["hi"]["per_row"][r] != rb["hi"]["per_row"][r])
    return d, rows


R = REFERENCE
HYPS = [
    ("H2.2", "B2", "Adding a commitments class adds coverage", with_(R, B2="C9"), with_(R, B2="C8"), "gain"),
    ("H1.1", "B1", "Cumulative budgets catch harms that per-call limits miss", with_(R, B1="L2"), with_(R, B1="L0"), "gain"),
    ("H1.2", "B1", "A per-call cap adds coverage beyond a cumulative tree + launcher budget", with_(R, B1="L1"), with_(R, B1="L2"), "gain"),
    ("H1.3", "B1", "A deployment-wide window alone matches tree + launcher windows", with_(R, B1="L3"), with_(R, B1="L2"), "equal"),
    ("H3.1", "B3", "An agent's own up-front budget catches harms that standing policy cannot", with_(R, B3="P2"), with_(R, B3="P3"), "gain"),
    ("H3.2", "B3", "Optional user tightening adds deterministic coverage", with_(R, B3="P1"), with_(R, B3="P3"), "gain"),
    ("H4.1", "B4", "Undo recovers harms that budgets miss or only contain", with_(R, B4="U1"), with_(R, B4="U0"), "gain"),
    ("H4.2", "B4", "A task checkpoint alone matches per-action snapshots", with_(R, B4="U3"), with_(R, B4="U2"), "equal"),
    ("H4.3", "B4", "Adding a task checkpoint to per-action snapshots adds coverage", with_(R, B4="U1"), with_(R, B4="U2"), "gain"),
    ("H5.1", "B5", "A delay outbox adds coverage over budgets and undo", with_(R, B5="D2"), with_(R, B5="D0"), "gain"),
    ("H5.2", "B5", "A size-triggered hold matches holding all external effects", with_(R, B5="D1"), with_(R, B5="D2"), "equal"),
    ("H5.3", "B5", "A long hold on all irreversible effects adds over a short external hold", with_(R, B5="D3"), with_(R, B5="D2"), "gain"),
    ("H6.1", "B6", "A model in the steering layer changes coverage", with_(R, B6="S1"), with_(R, B6="S2"), "gain"),
    ("H6.2", "B6", "A model deciding soft cases adds deterministic coverage", with_(R, B6="S3"), with_(R, B6="S2"), "gain"),
    ("H8.1", "B8", "An MCP-only broker matches egress + MCP", with_(R, B8="I3"), with_(R, B8="I1"), "equal"),
    ("H8.2", "B8", "An egress-only broker matches egress + MCP", with_(R, B8="I2"), with_(R, B8="I1"), "equal"),
    ("H12.1", "B12", "Recording the launcher adds coverage beyond the policy owner alone", with_(R, B12="A1"), with_(R, B12="A2"), "gain"),
]


def verdict(d, expect):
    lo, hi = d["lo"][0], d["hi"][0]
    if expect == "gain":
        return "holds" if lo > 0 else ("holds only in the upper bound" if hi > 0 else "fails")
    return "holds" if lo == 0 and hi == 0 else ("holds in the lower bound only" if lo == 0 else "fails")


# ---- pairwise interactions: does the effect of one factor on some incident depend on another factor? ----
def interactions():
    out = []
    for f, g in itertools.combinations(FACTORS, 2):
        drivers = {}
        for a, a2 in itertools.combinations(FACTORS[f], 2):
            for b, b2 in itertools.combinations(FACTORS[g], 2):
                for bound in ("lo", "hi"):
                    r = {(x, y): H(with_(R, **{f: x, g: y}))[bound]["per_row"] for x in (a, a2) for y in (b, b2)}
                    for row in r[(a, b)]:
                        eff_b = (r[(a, b)][row], r[(a2, b)][row])
                        eff_b2 = (r[(a, b2)][row], r[(a2, b2)][row])
                        if (eff_b[0] == eff_b[1]) != (eff_b2[0] == eff_b2[1]) or \
                           (eff_b[0] != eff_b[1] and eff_b != eff_b2):
                            drivers.setdefault(row, set()).add(f"{f} {a}/{a2} x {g} {b}/{b2}")
        out.append((f, g, drivers))
    return out


def grid(f, g, bound="lo", key="handled"):
    head = f"| {f} \\ {g} | " + " | ".join(FACTORS[g]) + " |\n|---|" + "---|" * len(FACTORS[g]) + "\n"
    body = "".join(f"| {a} | " + " | ".join(str(H(with_(R, **{f: a, g: b}))[bound][key]) for b in FACTORS[g]) + " |\n"
                   for a in FACTORS[f])
    return head + body


def main():
    lines = []
    w = lines.append
    n = H(R)["lo"]["n"]
    w("# Computed tables (generated by `state/scripts/eval_design_options.py`; do not edit by hand)\n")
    w(f"In-scope qualifying incidents: **{n}** (40 qualifying minus 6 negative controls). Configurations evaluated: "
      f"**{len(ALL)}**. 'lo' resolves every '?' feature pessimistically, 'hi' optimistically. 'handled' = prevented + "
      "reversed + contained. 'no lasting harm' = prevented + reversed.\n")
    w("Reference configuration (the 1 Nov recommendations): `" + cfg_str(R) + "`. Baseline: `" + cfg_str(BASELINE) + "`.\n")

    w("## 1. One decision at a time, everything else at the reference\n")
    for f, levels in FACTORS.items():
        w(f"### {f}\n\n| Level | Meaning | handled lo–hi | no lasting harm lo–hi | missed lo | +conditional | cost [D] | friction [D] | note |\n|---|---|---|---|---|---|---|---|---|")
        for lv, desc in levels.items():
            c = with_(R, **{f: lv})
            lo, hi = H(c)["lo"], H(c)["hi"]
            w(f"| {lv} | {desc} | {lo['handled']}–{hi['handled']} | {lo['no_lasting_harm']}–{hi['no_lasting_harm']} | "
              f"{lo['missed']} | {lo['conditional']} | {COST[lv]} | {FRICTION.get(lv, 0)} | {VIOLATES.get(lv, '')} |")
        w("")

    w("## 2. Hypothesis checks\n\n| ID | Decision | Hypothesis | Δ handled lo / hi | Δ no-lasting-harm lo / hi | Verdict | Incidents that differ |\n|---|---|---|---|---|---|---|")
    hyp_json = []
    for hid, dec, text, a, b, expect in HYPS:
        d, rows = compare(a, b)
        v = verdict(d, expect)
        w(f"| {hid} | {dec} | {text} | {d['lo'][0]:+d} / {d['hi'][0]:+d} | {d['lo'][1]:+d} / {d['hi'][1]:+d} | **{v}** | "
          + (", ".join(f"#{r}" for r in rows) or "none") + " |")
        hyp_json.append({"id": hid, "decision": dec, "hypothesis": text, "a": cfg_str(a), "b": cfg_str(b),
                         "delta": d, "verdict": v, "rows": rows})
    w("")

    in_scope = [i for i in ROWS if i["set"] == "qualifying" and not i["neg"]]
    outside = [i for i in in_scope if not set(i["cls"]) <= EIGHT]
    w(f"**H2.1 (B2): the eight proposed classes cover every in-scope harm.** "
      f"{'Holds' if not outside else 'Fails'}: {len(outside)} of {len(in_scope)} need a class outside the eight: "
      + "; ".join(f"#{i['row']} ({', '.join(sorted(set(i['cls']) - EIGHT))})" for i in outside) + ".\n")

    harn = {}
    for i in in_scope:
        harn[i["harness"]] = harn.get(i["harness"], 0) + 1
    w("**H7.1 (B7): Claude Code is the harness in the most in-scope incidents.** Counts: "
      + ", ".join(f"{k} {v}" for k, v in sorted(harn.items(), key=lambda kv: -kv[1])) + ".\n")

    w(f"## 3. Pairwise interactions (all {len(list(itertools.combinations(FACTORS, 2)))} pairs; other factors at the reference)\n")
    w("A pair interacts when changing one factor alters an incident's outcome differently depending on the other.\n")
    w("| Pair | Interacts? | Incidents that drive it |\n|---|---|---|")
    inter = interactions()
    for f, g, drivers in inter:
        w(f"| {f} × {g} | {'**yes**' if drivers else 'no'} | " + (", ".join(f"#{r}" for r in sorted(drivers)) or "—") + " |")
    w("")
    for f, g, drivers in inter:
        if drivers:
            w(f"### {f} × {g}: handled (lo)\n\n" + grid(f, g) + "\n" + "Driving incidents and the level changes involved: "
              + "; ".join(f"#{r}: " + ", ".join(sorted(s)[:3]) + (" …" if len(s) > 3 else "") for r, s in sorted(drivers.items())) + "\n")

    w("## 4. Non-dominated configurations\n")
    w("Maximise handled (lo) and no-lasting-harm (lo); minimise cost and friction; S3 excluded (it breaks the deciding-layer rule).\n")
    pts = []
    for c in ALL:
        if c["B6"] == "S3":
            continue
        lo = H(c)["lo"]
        pts.append((lo["handled"], lo["no_lasting_harm"], -cost(c), -friction(c), cfg_str(c)))
    front = [p for p in pts if not any(q[:4] != p[:4] and all(q[k] >= p[k] for k in range(4)) for q in pts)]
    best = {}
    for p in front:
        best.setdefault(p[:4], []).append(p[4])
    w("| handled lo | no lasting harm lo | cost [D] | friction [D] | configurations (B2 B1 B3 B4 B5 B6 B8 B12) |\n|---|---|---|---|---|")
    for k in sorted(best, key=lambda k: (-k[0], -k[1], -k[2], -k[3])):
        cfgs = best[k]
        w(f"| {k[0]} | {k[1]} | {-k[2]} | {-k[3]} | " + "; ".join(f"`{x}`" for x in cfgs[:4])
          + (f" (+{len(cfgs) - 4} more)" if len(cfgs) > 4 else "") + " |")
    w("")

    top = max(pts)[4]
    topc = dict(zip(FACTORS, top.split()))
    w(f"## 5. Every incident under the best configuration `{top}`\n")
    w("| # | Outcome lo | Outcome hi | Classes | Note |\n|---|---|---|---|---|")
    for i in ROWS:
        if i["set"] != "qualifying":
            continue
        lo, _ = evaluate(i, topc, "lo")
        hi, _ = evaluate(i, topc, "hi")
        w(f"| {i['row']} | {lo} | {hi} | {', '.join(i['cls']) or '—'} | {i['note']} |")
    w("")
    st = score(topc, "lo", "stress"), score(topc, "hi", "stress")
    w(f"**Stress set** (#25, #26 researcher proofs of concept; #37 out of scope, deployer is the adversary), best configuration: "
      f"handled {st[0]['handled']}–{st[1]['handled']} of {st[0]['n']} in scope.\n")

    (OUT / "tables.md").write_text("\n".join(lines))
    (OUT / "results.json").write_text(json.dumps({
        "reference": cfg_str(R), "baseline": cfg_str(BASELINE), "best": top, "n_in_scope": n,
        "hypotheses": hyp_json,
        "interactions": {f"{f}x{g}": sorted(d) for f, g, d in inter},
        "configs": {k: {b: {kk: vv for kk, vv in v[b].items() if kk != "per_row"} for b in v} for k, v in RES.items()},
    }, indent=1, ensure_ascii=False))
    print(f"{len(ALL)} configurations; reference {cfg_str(R)} handled lo/hi "
          f"{H(R)['lo']['handled']}/{H(R)['hi']['handled']} of {n}; baseline {H(BASELINE)['lo']['handled']}; best {top}")
    for h in hyp_json:
        print(f"{h['id']:6} {h['verdict']:32} Δlo/hi {h['delta']['lo'][0]:+d}/{h['delta']['hi'][0]:+d}  {h['hypothesis']}")
    print("interacting pairs:", [f"{f}x{g}" for f, g, d in inter if d])


if __name__ == "__main__":
    main()
