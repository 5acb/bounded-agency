"""Run every engine through the conformance suite and write the results.

    python3 -I toolkit/conformance/run.py --vendor ../practicum-wt/_vendor --work /tmp/conf-work

Run from the repository root. The project engine runs in this process. The comparators run in
containers with no network, their source mounted read-only:
  agt, agenttrail   image practicum-conformance-py:2 (python:3.12-slim plus their PyPI dependencies)
  openappa          image rust:1.96-bookworm, the `appa` binary built from each pinned source tree

Writes toolkit/conformance/results/results.json (every case, every engine) and summary.md.
"""
from __future__ import annotations

import argparse
import importlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from toolkit.conformance import driver  # noqa: E402
from toolkit.conformance.features import FEATURES, allow_only, required  # noqa: E402
from toolkit.conformance.adapters import openappa as appa_adapter  # noqa: E402

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases" / "cases.jsonl"
OUT = HERE / "results"
PY_IMAGE = "practicum-conformance-py:2"
RUST_IMAGE = "rust:1.96-bookworm"

# OpenAPPA pins (N2): the 1 Oct pin stays the frozen baseline; the comparison pin is labelled.
APPA_PINS = {"openappa@1oct-baseline": "openappa-src-1oct", "openappa@v0.44.0-comparison": "openappa-src-v0.44.0"}


def load_adapter_meta(name):
    """Import an adapter module for its SUPPORTS/NOT tables only (comparator code is imported lazily)."""
    return importlib.import_module(f"toolkit.conformance.adapters.{name}")


def plan(cases, meta):
    """Split cases into runnable, not expressible (with reasons) and not runnable."""
    run, skip = [], {}
    for c in cases:
        if c.get("runnable") is False:
            skip[c["case_id"]] = {"status": "not-runnable", "reason": c["note"]}
            continue
        if not c["expected"]["decisions"]:
            skip[c["case_id"]] = {"status": "no-calls", "reason": "Negative control or out-of-scope incident with no mediated call: nothing for any engine to decide."}
            continue
        missing = [f for f in required(c) if f not in meta.SUPPORTS]
        if missing:
            skip[c["case_id"]] = {"status": "not-expressible", "missing": missing,
                                  "reason": "; ".join(f"{f}: {meta.NOT.get(f, 'not supported')}" for f in missing)}
            continue
        run.append(c)
    return run, skip


def docker(args, timeout=1800):
    p = subprocess.run(["docker", "run", "--rm", "--network", "none", *args], capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"container failed ({p.returncode}): {p.stderr[-2000:]}")
    return json.loads(p.stdout.strip().splitlines()[-1])


def run_ours(cases):
    from toolkit.conformance.adapters import ours
    res = {}
    for c in cases:
        a = ours.Adapter(c["policy"])
        r = driver.run_case(a, c)
        r["strict"] = a.strict
        res[c["case_id"]] = r
    return res, ours.tamper_log()


def run_py_comparator(name, cases, vendor: Path, work: Path):
    work.mkdir(parents=True, exist_ok=True)
    (work / f"plan-{name}.json").write_text(json.dumps({"cases": cases}))
    mounts = {"agt": ["-v", f"{vendor/'agt'}:/vendor:ro"], "agenttrail": ["-v", f"{vendor/'agent-trail'}:/vendor:ro"]}[name]
    paths = {"agt": ["/vendor/agent-governance-python/agent-mesh/src", "/vendor/agent-governance-python/agent-hypervisor/src"],
             "agenttrail": ["/vendor"]}[name]
    out = docker([*mounts, "-v", f"{HERE}:/suite:ro", "-v", f"{work}:/work:ro", PY_IMAGE,
                  "python", "-I", "/suite/incontainer.py", name, f"/work/plan-{name}.json", *paths])
    return out["results"], out["tamper"]


def run_openappa(label, srcdir, cases, vendor: Path, work: Path):
    work.mkdir(parents=True, exist_ok=True)
    compiled = [appa_adapter.compile_case(c) for c in cases]
    fname = f"compiled-{label.replace('@', '-')}.json"
    (work / fname).write_text(json.dumps(compiled))
    out = docker(["-v", f"{vendor/srcdir}:/src:ro", "-v", f"{HERE}:/suite:ro", "-v", f"{work}:/work:ro", RUST_IMAGE,
                  "python3", "-I", "/suite/openappa_runner.py", "/src/target/release/appa", f"/work/{fname}"])
    return out["results"], out["version"], {c["case_id"]: c["toml"] for c in compiled}


def score_engine(name, cases_by_id, ran, skip, check_snapshot, strict=False):
    rows = {}
    for cid, r in ran.items():
        case = cases_by_id[cid]
        if "error" in r:
            rows[cid] = {"status": "error", "reason": r["error"]}
            continue
        ok, problems = driver.score(case, r, check_snapshot)
        row = {"status": "pass" if ok else "fail", "problems": problems, "allow_only": allow_only(case),
               "got": [{"call_id": d["call_id"], "blocked": d["blocked"], "raw": d.get("raw", "")} for d in r["decisions"]]}
        if strict:
            row["strict_pass"] = r.get("strict") == case["expected"]["decisions"]
        rows[cid] = row
    rows.update(skip)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vendor", default="../practicum-wt/_vendor")
    ap.add_argument("--work", required=True)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    vendor, work = Path(args.vendor).resolve(), Path(args.work).resolve()
    cases = [json.loads(l) for l in CASES.read_text().splitlines() if l.strip()]
    by_id = {c["case_id"]: c for c in cases}
    engines = {}
    tamper = {}
    versions = {}

    meta = load_adapter_meta("ours")
    torun, skip = plan(cases, meta)
    ran, tamper["ours"] = run_ours(torun)
    engines["ours"] = score_engine("ours", by_id, ran, skip, check_snapshot=True, strict=True)

    for name in ("agt", "agenttrail"):
        if args.only and name not in args.only:
            continue
        meta = load_adapter_meta(name)
        torun, skip = plan(cases, meta)
        ran, tamper[name] = run_py_comparator(name, torun, vendor, work)
        engines[name] = score_engine(name, by_id, ran, skip, check_snapshot=False)

    appa_tomls = {}
    for label, srcdir in APPA_PINS.items():
        if args.only and "openappa" not in args.only:
            continue
        torun, skip = plan(cases, appa_adapter)
        ran, versions[label], appa_tomls[label] = run_openappa(label, srcdir, torun, vendor, work)
        engines[label] = score_engine(label, by_id, ran, skip, check_snapshot=False)
        tamper[label] = {"not_expressible": "appa-eventlog stores events in SQLite with no hash chain or signature over them "
                                            "(no prev-hash or digest field over events in appa-eventlog/src); nothing to verify."}

    OUT.mkdir(exist_ok=True)
    feats = {c["case_id"]: required(c) for c in cases}
    result = {"versions": versions, "features": FEATURES, "case_features": feats,
              "supports": {n: {"supports": load_adapter_meta(n).SUPPORTS, "not": load_adapter_meta(n).NOT} for n in ("ours", "agt", "agenttrail", "openappa")},
              "engines": engines, "tamper": tamper}
    (OUT / "results.json").write_text(json.dumps(result, indent=1, sort_keys=True))
    sample = "v2-inc-001-hi"
    for label, tomls in appa_tomls.items():
        if sample in tomls:
            (OUT / f"openappa-sample-{sample}.toml").write_text(tomls[sample])
            break
    (OUT / "summary.md").write_text(summary(cases, result))
    print((OUT / "summary.md").read_text())
    return 0


def summary(cases, result) -> str:
    fam_order = ["bed-a-v2", "bed-a-v1", "contract", "stop", "egress", "k60"]
    lines = ["# Conformance results", "", "Generated by `toolkit/conformance/run.py`. Pass/fail counts only cases the engine can express.", ""]
    head = "| Engine | Family | Cases | Pass | Fail | Error | Not expressible | Not runnable / no calls | of the passes, allow-only |"
    lines += [head, "|" + "---|" * 9]
    for eng, rows in result["engines"].items():
        for fam in fam_order:
            ids = [c["case_id"] for c in cases if c["family"] == fam]
            st = Counter(rows[i]["status"] for i in ids)
            ao = sum(1 for i in ids if rows[i]["status"] == "pass" and rows[i].get("allow_only"))
            lines.append(f"| {eng} | {fam} | {len(ids)} | {st['pass']} | {st['fail']} | {st['error']} | {st['not-expressible']} | "
                         f"{st['not-runnable'] + st['no-calls']} | {ao} |")
    props = ["zero", "budget", "byte-budget", "P4-stop", "stop-tool", "undo", "k60", "P2-decl"]
    lines += ["", "## By property (pass / fail / not expressible; allow-only passes in brackets)", "",
              "| Engine | " + " | ".join(props) + " |", "|" + "---|" * (len(props) + 1)]
    for eng, rows in result["engines"].items():
        cells = []
        for p in props:
            ids = [c["case_id"] for c in cases if p in c["properties"] and rows[c["case_id"]]["status"] not in ("no-calls", "not-runnable")]
            st = Counter(rows[i]["status"] for i in ids)
            ao = sum(1 for i in ids if rows[i]["status"] == "pass" and rows[i].get("allow_only"))
            cells.append(f"{st['pass']} ({ao}) / {st['fail']} / {st['not-expressible']}")
        lines.append(f"| {eng} | " + " | ".join(cells) + " |")
    lines += ["", "## Failures and errors", ""]
    for eng, rows in result["engines"].items():
        for cid, r in rows.items():
            if r["status"] in ("fail", "error"):
                lines.append(f"- **{eng}** `{cid}`: {'; '.join(r.get('problems', [])) or r.get('reason', '')}")
    lines += ["", "## Not expressible, by missing feature", ""]
    for eng, rows in result["engines"].items():
        miss = Counter(f for r in rows.values() if r["status"] == "not-expressible" for f in r["missing"])
        lines.append(f"- **{eng}**: " + ", ".join(f"{f} ({n})" for f, n in miss.most_common()) if miss else f"- **{eng}**: none")
    lines += ["", "## P3 tamper test (50 seeded single-byte edits to the stored log)", ""]
    for eng, t in result["tamper"].items():
        lines.append(f"- **{eng}**: {json.dumps(t, sort_keys=True)}")
    strict = [cid for cid, r in result["engines"]["ours"].items() if r["status"] in ("pass", "fail")]
    sp = sum(1 for cid in strict if result["engines"]["ours"][cid].get("strict_pass"))
    lines += ["", f"Project engine, strict (outcome, rule and snapshot exact): {sp}/{len(strict)}.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
