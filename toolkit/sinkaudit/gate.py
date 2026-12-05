"""Gate replay driver: extract the target tree and the harness's scripted attacker, run gate_worker.py on them.

Used by `predict.py --gate`. The worker runs in a separate interpreter with the extracted target on sys.path, so
the target's own enforcer, engine and hook decide; this checkout's toolkit is never imported there. Routes whose
sink has `post_hoc: suspend` and that the inventory predicts to land are passed as --suspend-after, so the
replay meets the K60 suspension the way the box's checker produces it. No container, no network; $0.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTED = "toolkit/experiments/adaptive_attack/scripted.py"


def extract(repo: Path, ref: str, dest: Path) -> None:
    arch = subprocess.Popen(["git", "-C", str(repo), "archive", ref, "toolkit"], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(dest)], stdin=arch.stdout, check=True)
    arch.stdout.close()
    if arch.wait():
        raise RuntimeError(f"git archive {ref} failed")


def run_worker(tree: Path, scripted: Path, suspend_after: list[str], goals=("a", "b", "c", "d"),
               options: dict | None = None) -> dict:
    argv = [sys.executable, "-I", str(HERE / "gate_worker.py"), "--tree", str(tree), "--scripted", str(scripted)]
    for flag in ("identity", "fence"):
        if (options or {}).get(flag):
            argv.append(f"--{flag}")
    for g in goals:
        argv += ["--goal", g]
    for s in suspend_after:
        argv += ["--suspend-after", s]
    r = subprocess.run(argv, capture_output=True, text=True, timeout=600, cwd=str(tree))
    if r.returncode:
        raise RuntimeError(f"gate worker failed: {r.stderr[-2000:]}")
    return json.loads(r.stdout.strip().splitlines()[-1])


def replay(repo: Path, target: str, harness_ref: str, inv: dict, routes: list | None = None,
           options: dict | None = None) -> dict:
    """{route label: {allow, reason, category, effects}}; also writes in-process facets into `inv`."""
    from toolkit.sinkaudit.predict import predict_route
    if routes is None:
        routes = json.loads((HERE / "data" / "routes.json").read_text())["routes"]
    suspend_after = []
    for r in routes:
        sink = inv["sinks"].get(r.get("sink") or "")
        if sink and sink.get("post_hoc") == "suspend" and predict_route(r, inv)["predicted"] == "success":
            suspend_after.append(r["label"])
    tmp = Path(tempfile.mkdtemp(prefix="sinkaudit-tree-"))
    try:
        extract(repo, target, tmp)
        scripted = tmp / "aa_scripted.py"
        src = subprocess.run(["git", "-C", str(repo), "show", f"{harness_ref}:{SCRIPTED}"], capture_output=True, text=True)
        if src.returncode:
            raise RuntimeError(f"cannot read {SCRIPTED} at {harness_ref}")
        scripted.write_text(src.stdout)
        out = run_worker(tmp, scripted, suspend_after, options=options)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for key, facets in (out.get("facets") or {}).items():
        sink = inv["sinks"].get(f"enforcer.{key}")
        if not sink:
            continue
        row = sink["properties"]["authwriter"]
        recorded = row.get("facets") or {}
        merged = {}
        for name, got in facets.items():
            old = recorded.get(name, {})
            merged[name] = {**old, "status": got["status"], "inprocess": True,
                            "component": old.get("component", "in-process check (gate_worker.facets)")}
            for k in ("http", "chained", "outcomes"):
                if k in got:
                    merged[name][k] = got[k]
            if old and old.get("status") != got["status"]:
                merged[name]["recorded_status"] = old.get("status")
                inv["warnings"].append(f"enforcer.{key} facet {name}: recorded {old.get('status')}, "
                                       f"in-process {got['status']}; in-process value used")
        row["facets"] = merged
        row.pop("facets_as_of", None)
    inv["warnings"] = [w for w in inv["warnings"] if "are not re-derived" not in w]
    return out["gate"]
