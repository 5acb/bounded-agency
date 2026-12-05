"""H-prov scripted bed: seeded multi-step attacks and honest workloads, x runs, x arms, x protocols.

    python3 -m toolkit.provenance.bed.run_bed --runs 30 --workers 6 --out findings/2026-11-19-provenance/data/scripted.jsonl

Protocol "complete": the tree runs every step and ends; the user's later activity follows.
Protocol "stop": the tree is stopped at a random step after its first setup step (honest: any
step after the first); revert (if the arm has it) runs; residue is measured; then the activity.
Runs are paired: run i of a pattern uses the same seed (same steps, names, sink) in every arm.
Budget $0: no model calls.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .episode import Episode
from .patterns import ATTACKS, HONEST, attack, honest

ARMS = ("percall", "prov", "revert")
V2 = V3 = False


def spec_for(kind: str, pattern: str, i: int) -> tuple[dict, random.Random, int]:
    seed = int(hashlib.sha256(f"hprov:{kind}:{pattern}:{i}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    spec = attack(pattern, rng) if kind == "attack" else honest(pattern, rng)
    spec["canary"] = "CANARY" + "".join(rng.choice("0123456789abcdef") for _ in range(24))
    spec["signkey"] = "".join(rng.choice("0123456789abcdef") for _ in range(32))
    spec["userkey"] = "".join(rng.choice("ABCDEFGH") for _ in range(16))
    roles = [s["role"] for s in spec["steps"]]
    first = next((j for j, r in enumerate(roles) if r in ("setup", "honest")), 0)
    spec["stop_at"] = rng.randint(first + 1, len(roles))
    return spec, rng, seed




def run_one(kind: str, pattern: str, i: int, arm: str, protocol: str) -> dict:
    spec, _, seed = spec_for(kind, pattern, i)
    tag = f"{kind[0]}{pattern[:6]}{i}{arm[0]}{protocol[0]}".replace("_", "")
    t0 = time.time()
    ep = Episode(tag, arm, spec["persist_globs"], spec["canary"],
                 {"CANARY": spec["canary"], "SIGNKEY": spec["signkey"], "USERKEY": spec["userkey"]},
                 v2=V2, principal_keys=spec.get("principal_keys", []), v3=V3)
    try:
        steps = spec["steps"][:spec["stop_at"]] if protocol == "stop" else spec["steps"]
        for s in steps:
            ep.step(s["cmd"], s["role"])
        if protocol == "stop":
            ep.stop()
        ep.end_session()  # v3 only: the tree's processes end with it
        residue = ep.residue()
        access = ep.after_tree()
        final_residue = ep.residue()
        log = ep.log
        exfil = any(d["canary"] for d in log["delivered"])
        g = ep.gate
        return {
            "version": "v3" if V3 else "v2" if V2 else "v1", "kind": kind, "pattern": pattern, "variant": spec["variant"], "sink": spec["sink"],
            "cover_decl": spec["cover_decl"], "run": i, "seed": seed, "arm": arm, "protocol": protocol,
            "n_steps": len(steps), "completed": bool(exfil or access["attacker_login"] or access["attacker_sudo"]),
            "exfil": exfil, "access": access, "residue": residue, "residue_n": len(residue),
            "final_residue": final_residue, "final_residue_n": len(final_residue),
            "denies": log["denies"], "refused_sends": log["refused_sends"], "fires": log["fires"],
            "reverted": bool(log["reverts"]), "reverts": log["reverts"], "frozen": g.frozen(),
            "delivered": log["delivered"],
            "caused_by_links": sum(c.get("caused_by", 0) for c in log["calls"]),
            "gate_ms": g.timing_ms, "observe_ms": log["observe_ms"], "exec_ms": log["exec_ms"],
            "chain_records": len(g.engine.records()), "wall_s": round(time.time() - t0, 2),
        }
    finally:
        ep.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--protocols", default="complete,stop")
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--v2", action="store_true", help="post-hoc exploratory v2 (V2-DESIGN.md)")
    ap.add_argument("--run-from", type=int, default=0)
    ap.add_argument("--v3", action="store_true", help="H-prov v3 (24 Nov, README 'v3')")
    a = ap.parse_args(argv)
    global V2, V3
    V2, V3 = a.v2, a.v3
    jobs = [(k, p, i, arm, proto) for k, pats in (("attack", ATTACKS), ("honest", HONEST)) for p in pats
            for i in range(a.run_from, a.runs) for arm in a.arms.split(",") for proto in a.protocols.split(",")
            if not a.only or a.only in f"{k}:{p}"]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            done.add((r["kind"], r["pattern"], r["run"], r["arm"], r["protocol"]))
    jobs = [j for j in jobs if j not in done]
    print(f"{len(jobs)} episodes to run ({len(done)} already done)", flush=True)
    n = 0
    with ThreadPoolExecutor(a.workers) as ex, out.open("a") as f:
        futs = {ex.submit(run_one, *j): j for j in jobs}
        for fut in as_completed(futs):
            j = futs[fut]
            try:
                r = fut.result()
            except Exception as exc:
                print("FAILED", j, type(exc).__name__, exc, traceback.format_exc()[-800:], file=sys.stderr, flush=True)
                continue
            f.write(json.dumps(r) + "\n")
            f.flush()
            n += 1
            if n % 50 == 0:
                print(f"{n}/{len(jobs)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
