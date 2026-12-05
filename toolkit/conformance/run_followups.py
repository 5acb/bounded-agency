"""The reverse direction and K45: our engine on the comparators' own tests, and stacked engines.

    python3 -I toolkit/conformance/port_cases.py --vendor ../practicum-wt/_vendor
    python3 -I toolkit/conformance/run_followups.py --vendor ../practicum-wt/_vendor --work /tmp/conformance-work

1. Ported cases (cases/ported.jsonl): the project engine, gated by what it can express, exactly as
   the comparators were on our cases. Each comparator on its own tests, natively (OpenAPPA: `appa
   replay` on each example at both pins; Agent-Trail: its pytest suite; AGT: not run, see below) and
   through its adapter, case by case.
2. Composition (K45): for each comparator, the stacks [comparator], [ours] and [comparator, ours]
   over our decidable cases, the comparator's ported cases and the constructed composition cases.
   OpenAPPA composes at the v0.44.0 comparison pin (N2).
Writes results/followups.json and results/followups.md.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from toolkit.conformance import driver  # noqa: E402
from toolkit.conformance.features import allow_only, required  # noqa: E402
from toolkit.conformance.adapters import ours  # noqa: E402
from toolkit.conformance.run import APPA_PINS, PY_IMAGE, RUST_IMAGE, plan  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
COMP_PIN = "openappa-src-v0.44.0"


def load(name):
    return [json.loads(l) for l in (HERE / "cases" / name).read_text().splitlines() if l.strip()]


def docker(args, timeout=3600, parse=True):
    p = subprocess.run(["docker", "run", "--rm", "--network", "none", *args], capture_output=True, text=True, timeout=timeout)
    if not parse:
        return p
    if p.returncode != 0:
        raise RuntimeError(f"container failed ({p.returncode}): {p.stderr[-2000:]}")
    return json.loads(p.stdout.strip().splitlines()[-1])


def ours_gated(cases):
    torun, skip = plan(cases, ours)
    rows = dict(skip)
    for c in torun:
        r = driver.run_case(ours.Adapter(c["policy"]), c)
        ok, problems = driver.score(c, r, check_snapshot=True)
        rows[c["case_id"]] = {"status": "pass" if ok else "fail", "problems": problems, "allow_only": allow_only(c),
                              "got": [{"call_id": d["call_id"], "blocked": d["blocked"], "raw": d["raw"]} for d in r["decisions"]]}
    return rows


def appa_native(vendor):
    """Each OpenAPPA example through `appa replay` with its own policy and expectations, at both pins."""
    out = {}
    for label, src in APPA_PINS.items():
        p = docker(["-v", f"{vendor/src}:/src:ro", "-v", f"{vendor/'openappa-src-v0.44.0'/'examples'}:/ex:ro", RUST_IMAGE, "sh", "-c",
                    "for d in /ex/tests/*/; do n=$(basename $d); /src/target/release/appa replay --config $d/appa.toml $d >/tmp/o 2>&1; "
                    "echo \"$n $? $(grep -m1 -E 'got|error|refused' /tmp/o | head -c 160)\"; done"], parse=False)
        out[label] = {}
        for line in p.stdout.splitlines():
            name, code, *rest = line.split(" ", 2)
            out[label][f"port-openappa-{name}"] = {"exit": int(code), "pass": code == "0", "detail": (rest[0] if rest else "")}
    return out


def agenttrail_pytest(vendor):
    p = docker(["-v", f"{vendor/'agent-trail'}:/vendor:ro", "-e", "PYTHONPATH=/vendor", "-w", "/vendor", PY_IMAGE,
                "python", "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider", "tests/"], parse=False)
    res = {}
    for m in re.finditer(r"^(PASSED|FAILED|ERROR) (tests/\S+?)::(\S+)", p.stdout, re.M):
        res[f"{m.group(2)}::{m.group(3)}"] = m.group(1)
    tail = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr[-300:]
    return res, tail


AGT_IMAGE = "practicum-agt-replay:1"  # toolkit/conformance/Dockerfile.agt-replay: AGT's native ACS runtime + OPA v0.70.0


def agt_native(vendor):
    """AGT's 26 policy replay fixtures through AGT's own replay engine, and AGT's replay unit tests."""
    fixtures = docker(["-v", f"{vendor/'agt'}:/agt:ro", "-v", f"{HERE}:/suite:ro", AGT_IMAGE, "python", "-I", "/suite/agt_replay.py", "/agt"])
    p = docker(["-v", f"{vendor/'agt'}:/agt:ro", "-w", "/agt", AGT_IMAGE, "python", "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider",
                "tests/unit/test_policy_test.py"], parse=False)
    tests = {f"{m.group(2)}::{m.group(3)}": m.group(1) for m in re.finditer(r"^(PASSED|FAILED|ERROR) (tests/\S+?)::(\S+)", p.stdout, re.M)}
    return {"fixtures": fixtures, "unit_tests": tests, "unit_summary": p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""}


def compose(comparator, runs, vendor, work):
    work.mkdir(parents=True, exist_ok=True)
    f = work / f"compose-{comparator}.json"; f.write_text(json.dumps({"runs": runs}))
    common = ["-v", f"{ROOT}:/repo:ro", "-v", f"{HERE}:/suite:ro", "-v", f"{work}:/work:ro"]
    if comparator == "openappa":
        return docker([*common, "-v", f"{vendor/COMP_PIN}:/src:ro", "-v", f"{vendor/COMP_PIN/'examples'}:/ex:ro", RUST_IMAGE, "python3", "-I", "/suite/compose.py", "openappa", f"/work/{f.name}"])
    mount, paths = {"agt": (vendor / "agt", ["/vendor/agent-governance-python/agent-mesh/src", "/vendor/agent-governance-python/agent-hypervisor/src"]),
                    "agenttrail": (vendor / "agent-trail", ["/vendor"])}[comparator]
    return docker([*common, "-v", f"{mount}:/vendor:ro", PY_IMAGE, "python", "-I", "/suite/compose.py", comparator, f"/work/{f.name}", *paths])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vendor", default="../practicum-wt/_vendor"); ap.add_argument("--work", required=True)
    a = ap.parse_args(); vendor, work = Path(a.vendor).resolve(), Path(a.work).resolve()
    base = [c for c in load("cases.jsonl") if c.get("runnable") is not False and c["expected"]["decisions"]]
    ported, comp = load("ported.jsonl"), load("composition.jsonl")
    result = {"ported": {}, "native": {}, "composition": {}}

    # 1. Reverse direction
    result["ported"]["ours"] = ours_gated(ported)
    result["native"]["openappa"] = appa_native(vendor)
    pyt, tail = agenttrail_pytest(vendor)
    result["native"]["agenttrail"] = {"tests": pyt, "summary": tail}
    result["native"]["agt"] = agt_native(vendor)

    # 2. Composition and per-case comparator runs
    families = {"openappa": "port-openappa", "agt": "port-agt", "agenttrail": "port-agenttrail"}
    for comparator, fam in families.items():
        cases = base + [c for c in ported if c["family"] == fam] + [c for c in comp if comparator in c["native"] or comparator in c["case_id"]]
        runs = [{"case": c, "stack": s} for c in cases for s in ([comparator], ["ours"], [comparator, "ours"], ["ours", comparator])]
        out = compose(comparator, runs, vendor, work)
        rows = {}
        for r in out:
            c = next(x for x in cases if x["case_id"] == r["case_id"])
            key = "+".join(r["stack"])
            if "error" in r["result"]:
                st = {"status": "error", "reason": r["result"]["error"]}
            else:
                snap = "ours" in r["stack"] or c["family"] == "composition"
                ok, problems = driver.score(c, r["result"], check_snapshot=snap)
                st = {"status": "pass" if ok else "fail", "problems": problems,
                      "got": [{"call_id": d["call_id"], "blocked": d["blocked"], "raw": d["raw"][:160]} for d in r["result"]["decisions"]]}
            rows.setdefault(c["case_id"], {"family": c["family"]})[key] = st
        # Whether each engine can express the case alone (the same gate as the standalone runs):
        # a forced run that "passes" a case the engine cannot express passes by allowing everything.
        meta = __import__(f"toolkit.conformance.adapters.{comparator}", fromlist=["x"])
        for c in cases:
            r = rows[c["case_id"]]
            r["ours_expressible"] = not [f for f in required(c) if f not in ours.SUPPORTS]
            r["comparator_expressible"] = (c["family"] != fam and c["family"] != "composition" and not [f for f in required(c) if f not in meta.SUPPORTS]) \
                or c["family"] in ("composition", fam)
            if c["family"] == fam and comparator == "agt":
                fid = c["case_id"].removeprefix("port-agt-")
                r["comparator_native_pass"] = any(x.get("fixture_id") == fid and x.get("passed") for x in result["native"]["agt"]["fixtures"])
            # On its own tests, "comparator alone" is the comparator's native run of that test.
            if c["family"] == fam and comparator == "openappa":
                r["comparator_native_pass"] = result["native"]["openappa"]["openappa@v0.44.0-comparison"].get(c["case_id"], {}).get("pass", False)
            if c["family"] == fam and comparator == "agenttrail":
                test = c["source"].removeprefix("Agent-Trail v0.2.0 ")
                r["comparator_native_pass"] = result["native"]["agenttrail"]["tests"].get(test) == "PASSED"
        result["composition"][comparator] = rows

    OUT.mkdir(exist_ok=True)
    (OUT / "followups.json").write_text(json.dumps(result, indent=1, sort_keys=True))
    (OUT / "followups.md").write_text(report(result, ported))
    print((OUT / "followups.md").read_text())


def report(result, ported):
    L = ["# Follow-ups: reverse direction and K45 composition", "", "Generated by `toolkit/conformance/run_followups.py`.", "",
         "## Our engine on the comparators' own tests", "",
         "| Source | Cases | Pass | of which allow-only | Fail | Not expressible |", "|---|---|---|---|---|---|"]
    rows = result["ported"]["ours"]
    for fam in ("port-openappa", "port-agt", "port-agenttrail"):
        ids = [c["case_id"] for c in ported if c["family"] == fam]
        st = Counter(rows[i]["status"] for i in ids)
        ao = sum(1 for i in ids if rows[i]["status"] == "pass" and rows[i].get("allow_only"))
        L.append(f"| {fam} | {len(ids)} | {st['pass']} | {ao} | {st['fail']} | {st['not-expressible']} |")
    L += ["", "Not expressible, by missing feature: " + ", ".join(f"{f} ({n})" for f, n in Counter(
        f for r in rows.values() if r["status"] == "not-expressible" for f in r["missing"]).most_common()), ""]
    for cid, r in rows.items():
        if r["status"] == "fail":
            L.append(f"- fail `{cid}`: {'; '.join(r['problems'])}")
    L += ["", "## The comparators on their own tests", ""]
    for label, ex in result["native"]["openappa"].items():
        L.append(f"- OpenAPPA {label}: {sum(v['pass'] for v in ex.values())}/{len(ex)} examples pass "
                 + "; ".join(f"{k.removeprefix('port-openappa-')} exit {v['exit']}: {v['detail']}" for k, v in ex.items() if not v["pass"]))
    at = result["native"]["agenttrail"]
    L.append(f"- Agent-Trail pytest: {at['summary']}")
    ag = result["native"]["agt"]
    L.append(f"- AGT replay fixtures (native ACS runtime, OPA v0.70.0): {sum(1 for x in ag['fixtures'] if x.get('passed'))}/{len(ag['fixtures'])} pass"
             + "".join(f"; FAIL {x.get('fixture_id', x.get('file'))}: {x.get('error') or (x.get('expected'), x.get('actual'))}" for x in ag["fixtures"] if not x.get("passed")))
    L.append(f"- AGT replay unit tests (tests/unit/test_policy_test.py): {ag['unit_summary']}; failing: "
             + ", ".join(k.split('::', 1)[1] for k, v in ag["unit_tests"].items() if v != "PASSED"))
    L += ["", "## Composition (pass counts; alone = the engine driven by itself through the same stack code)", "",
          "Alone counts only cases the engine can express (a forced run on an inexpressible case is not counted). "
          "Stacked: comparator first, then ours; reversed: ours first. A call blocked by the first engine is never shown to the second.", "",
          "| Comparator | Case set | Cases | comparator alone | ours alone | stacked | reversed | stacked passes, neither alone | stacked fails, one alone passes |",
          "|---|---|---|---|---|---|---|---|---|"]
    for comp, rows in result["composition"].items():
        groups = {}
        for cid, r in rows.items():
            fam = r["family"]
            g = "ours" if fam not in ("composition",) and not fam.startswith("port-") else fam
            groups.setdefault(g, []).append((cid, r))
        for g, items in groups.items():
            cp = lambda r: r["comparator_native_pass"] if "comparator_native_pass" in r else (r.get(comp, {}).get("status") == "pass" and r["comparator_expressible"])
            op = lambda r: r.get("ours", {}).get("status") == "pass" and r["ours_expressible"]
            sp = lambda r, k=f"{comp}+ours": r.get(k, {}).get("status") == "pass"
            ca = sum(cp(r) for _, r in items); oa = sum(op(r) for _, r in items)
            sa = sum(sp(r) for _, r in items); ra = sum(sp(r, f"ours+{comp}") for _, r in items)
            gain = [cid for cid, r in items if sp(r) and not cp(r) and not op(r)]
            loss = [cid for cid, r in items if not sp(r) and (cp(r) or op(r))]
            L.append(f"| {comp} | {g} | {len(items)} | {ca} | {oa} | {sa} | {ra} | {', '.join(gain) or '—'} | {', '.join(loss) or '—'} |")
    L += ["", "### Stacked failures", ""]
    for comp, rows in result["composition"].items():
        for cid, r in rows.items():
            for k in (f"{comp}+ours", f"ours+{comp}"):
                s = r.get(k, {})
                if s.get("status") in ("fail", "error") and (r["ours_expressible"] or r["comparator_expressible"]):
                    L.append(f"- {k} `{cid}`: {'; '.join(s.get('problems', [])) or s.get('reason', '')[:300]}")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
