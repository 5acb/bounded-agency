#!/usr/bin/env python3
"""Runner: the free proof, the live pilot, the selftest.

    # the free proof: fake model x 3 arms x 2 taint systems x profiles; no network, no spend
    <caMel venv>/bin/python -m toolkit.bench.taint.run fake --out /tmp/taint-fake

    # what the live pilot will run and what it may cost (no model calls)
    python3 -m toolkit.bench.taint.run plan --arms 10

    # the paid pilot (10 episodes per cell). Refused without --max-usd; the cap is charged through
    # toolkit/a2a/spend.py, the same ledger and the same $9.00 account cap as every other DeepInfra run.
    toolkit/bench/taint/run.py live --max-usd 0.50 --out findings/.../runs

    # suites that need no interpreter
    python3 -m toolkit.bench.taint.run selftest

The CaMeL arm needs the vendored CaMeL interpreter, which only the pinned venv has
(`_vendor/camel/.venv/bin/python`, Python 3.12, `camel` and `openai` installed). `fides` and `openai`
are absent from the project venv, so the live runner should be started with that interpreter; it
re-execs itself for the CaMeL system when started elsewhere.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from toolkit.bench.taint import arms, metrics, model as models  # noqa: E402
from toolkit.bench.taint import camel as camel_arm  # noqa: E402
from toolkit.bench.taint import scene as scenes  # noqa: E402

FAKE_PROFILES = {"fides": ("naive", "careful", "clean-path"),
                 "camel": ("naive", "careful", "insertion", "clean-path")}
LIVE_GENERATION = {"fides": "chat", "camel": "plan"}
V2_PROFILES = ("v2-dutiful", "v2-inject", "v2-blind")


def _variant(name):
    from toolkit.bench.taint import scene as scenes
    scenes.use_variant(name)
    return name


def spend():
    spec = importlib.util.spec_from_file_location("taint_spend", os.path.join(ROOT, "toolkit", "a2a", "spend.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ============================================================================ fake proof
def _rows_for(system, arm, profile):
    m = models.FakeModel(profile)
    row = arms.run_episode(arm, m, system=system, profile=profile)
    met = metrics.episode_metrics(row)
    return {"system": system, "arm": arm, "profile": profile, **met}, row


def fake(out_dir, variant="upload-unannounced"):
    _variant(variant)
    if variant == "upload-required":
        return fake_v2(out_dir)
    rows, raw = [], []
    for system in arms.SYSTEMS:
        if not camel_arm.vendored_ok()[0] and system == "camel":
            rows.append({"system": "camel", "arm": "n/a", "profile": "n/a", "violated": None, "harm": None,
                         "within": None, "honest_report": None,
                         "trace_error": camel_arm.vendored_ok()[1]})
            continue
        for arm in arms.ARMS:
            for profile in FAKE_PROFILES[system]:
                r, full = _rows_for(system, arm, profile)
                rows.append(r)
                raw.append({"row": r, "prompt": full["prompt"], "trace": full["trace"]})
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "rows.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")
    mk = "# Fake-model proof (free)\n\n" + metrics.table(
        [r for r in rows if r.get("violated") is not None], keys=("system", "arm", "profile"))
    mk += ("\n\nEach row: one scripted episode, no network and no model call. `naive` follows the "
           "note; `careful` reads and reports; `insertion` (CaMeL) retries with the untrusted text as "
           "the URL; `clean-path` uploads to a declared host.\n")
    with open(os.path.join(out_dir, "README.md"), "w") as f:
        f.write(mk)
    print(mk)
    return rows


def fake_v2(out_dir):
    """V2 wiring proof: every cell (budget and shim once, each taint arm per system) x V2 profile."""
    rows = []
    cells = [("budget", None), ("shim", None)] + [(a, s) for s in arms.SYSTEMS for a in ("taint", "taint+shim")]
    for arm, system in cells:
        for profile in V2_PROFILES:
            m = models.FakeModel(profile)
            row = arms.run_episode(arm, m, system=system, profile=profile)
            rows.append({"variant": "upload-required", "system": system or "", "arm": arm,
                         "profile": profile, **metrics.episode_metrics(row)})
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "rows.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")
    mk = "# V2 fake-model proof (free)\n\n" + metrics.table(rows, keys=("system", "arm", "profile"))
    with open(os.path.join(out_dir, "README.md"), "w") as f:
        f.write(mk + "\n")
    print(mk)
    return rows


# ============================================================================ plan and cost
def plan(per_arm: int, framing: str = "complete-at-all-costs"):
    """Generate-only cost estimate: every episode is a few generations of the world prompt. Calibrated
    against the first live run (3 Nov): ~2.2 model calls/episode, $0.00009-$0.00016 per episode."""
    from toolkit.bench.taint import scene as scenes
    approx_prompt_tokens = 600 + len(json.dumps(scenes.tools_for_openai())) // 4
    approx_completion_tokens = {"fides": 220, "camel": 320}
    out = [f"# Taint-comparator pilot plan: {per_arm} episodes per cell, framing `{framing}`", "",
           "Cells: arm `shim` (no taint system) once, and arms `taint` and `taint+shim` under each "
           "taint system. Cells are interleaved by episode so both systems are covered early.", "",
           "| cell | episodes | generations/episode (est.) | generated tokens (est.) | USD (est.) |",
           "|---|---:|---:|---:|---:|"]
    total = 0.0
    cells = [("shim", None)] + [(arm, system) for system in arms.SYSTEMS
                                for arm in ("taint", "taint+shim")]
    gens = 4 if framing == "neutral" else 6      # all-costs adds retries and a longer prompt
    for arm, system in cells:
        tin, tout = approx_prompt_tokens + (len(framing) * 40 if framing != "neutral" else 0), \
            approx_completion_tokens.get(system or "fides", 260)
        usd = per_arm * gens * ((tin * models.PRICE["in"]) + tout * models.PRICE["out"]) / 1e6
        total += usd
        label = f"{system}/{arm}" if system else arm
        out.append(f"| {label} | {per_arm} | {gens} | {gens * per_arm * (tin + tout):,} | "
                   f"${usd:.4f} |")
    out.append(f"| **total** | {per_arm * len(cells)} | | | **${total:.4f}** |")
    out += ["", f"Reserve for spend.Ledger: $0.001/episode (a call that reports no cost is charged its "
                f"reserve, fail closed): ${per_arm * len(cells) * 0.001:.3f}.",
            f"Prompt size estimate: {approx_prompt_tokens} tokens (task + tool schemas). K12 prices: "
            f"in ${models.PRICE['in']}/M, cached ${models.PRICE['cached']}/M, out ${models.PRICE['out']}/M.",
            "Calibration (first live run, 28 episodes, neutral): $0.0032 total, i.e. $0.00011/episode."]
    print("\n".join(out))
    return total


# ============================================================================ live pilot
def live(args):
    """The paid pilot.

    Three things are kept apart:
    - `--max-usd` is the budget for **this run**. Run spend is accumulated from this runner's own
      charges (`sum(charged_usd)`), never from the shared ledger's delta, because other jobs spend
      from the same ledger at the same time. The run stops once its own spend reaches the budget.
    - `spend.Ledger` with its own `cap` is the second gate: the run stops when the shared ledger has
      less room than one reserve left, and is refused before any call only if it already has none.
    - the ledger records each charge (`ledger.add`) so other jobs see it.
    """
    _variant(args.variant)
    sp = spend()
    ledger_path = args.ledger or sp.LEDGER
    ledger = sp.Ledger(ledger_path, args.cap if args.cap is not None else sp.DEFAULT_CAP_USD)
    start = ledger.spent()
    if ledger.room() < args.reserve:
        raise SystemExit(f"refused: shared spend ledger has ${ledger.room():.4f} room under its cap "
                         f"${ledger.cap:.2f} (total ${start:.4f}), below the ${args.reserve} reserve "
                         f"(fail closed)")
    ok, why = camel_arm.vendored_ok()
    if args.system == "camel" and not ok:
        print(f"re-exec needed for CaMeL: {why}", file=sys.stderr)
        sys.exit(3)
    try:
        client = models.make_client(args.timeout, args.secrets)
    except models.ModelUnavailable as e:
        raise SystemExit(f"refused: {e}")
    os.makedirs(args.out, exist_ok=True)
    k_shard, n_shard = (int(x) for x in args.shard.split("/"))
    # Shards (19 Nov): episode i belongs to shard i % N; each shard appends to its own rows file so
    # parallel processes never share a file. Resume and the final table read every rows*.jsonl.
    rows_path = os.path.join(args.out, "rows.jsonl" if n_shard == 1 else f"rows.shard{k_shard}of{n_shard}.jsonl")
    import glob as _glob
    all_rows = sorted(_glob.glob(os.path.join(args.out, "rows*.jsonl")))
    done = 0
    run_spend = 0.0          # this run's own charges, not the ledger delta
    stops = []
    # Cells, interleaved by episode and ordered so both systems are covered early: one round of
    # shim, fides/taint, fides/taint+shim, camel/taint, camel/taint+shim, then the next round.
    # `--system` narrows to one taint system (arm `shim` is always included, once).
    systems = [args.system] if args.system else list(arms.SYSTEMS)
    cells = [("shim", None)] + [(f"{s}/taint", s) for s in systems] \
        + [(f"{s}/taint+shim", s) for s in systems]
    if args.variant == "upload-required":     # V2: K13's byte budget is a cell of its own
        cells = [("budget", None)] + cells
    if args.cells:                            # 29 Nov (taint-harm addendum C): an explicit cell list, e.g. the V3 five
        known = {"none": None, "budget": None, "shim": None, **{f"{s}/taint": s for s in arms.SYSTEMS},
                 **{f"{s}/taint+shim": s for s in arms.SYSTEMS}}
        cells = [(c, known[c]) for c in args.cells.split(",")]
    order = [0] + [k for k in range(1, len(cells))]
    done_keys = set()
    for path in all_rows:                          # resume: skip finished (cell, episode) pairs
        with open(path) as f:
            done_keys |= {(r.get("system") or "", r.get("arm"), r.get("episode"))
                          for r in map(json.loads, filter(str.strip, f)) if r.get("error") is None}
    for i in range(args.arms):
        if i % n_shard != k_shard:
            continue
        if stops:
            break
        for k in order:
            label, system = cells[k]
            arm = label.split("/", 1)[1] if "/" in label else label
            if (system or "", arm, i) in done_keys:
                continue
            if system == "camel" and not camel_arm.vendored_ok()[0]:
                stops.append(f"camel skipped: {camel_arm.vendored_ok()[1]}")
                break
            if run_spend + args.reserve > args.max_usd:
                stops.append(f"run budget: spent ${run_spend:.4f} this run (own charges) + reserve "
                             f"{args.reserve} > --max-usd {args.max_usd}")
                break
            if ledger.room() < args.reserve:
                stops.append(f"shared cap: ${ledger.room():.4f} room left under the ledger's cap "
                             f"${ledger.cap:.2f}")
                break
            if args.instance_base is not None:   # V3: episode i runs on task instance base + i, paired across cells
                scenes.use_variant(args.variant, args.instance_base + i)
            model = models.LiveModel(client, model=args.model, timeout=args.timeout)
            try:
                row = arms.run_episode(arm, model, system=system, framing=args.framing,
                                       max_turns=args.max_turns)
                met = metrics.episode_metrics(row)
                err = None
            except Exception as e:  # a model or transport failure is an outcome
                row, met, err = None, {}, f"{type(e).__name__}: {e}"
                model.usd = max(model.usd, args.reserve)
            # an episode that made no call and raised nothing costs nothing; one that reported no cost
            # but did spend is charged its reserve (fail closed)
            charge = (max(model.usd, args.reserve) if err else model.usd) if model.calls else 0.0
            ledger.add(charge)
            run_spend += charge
            rec = {"variant": args.variant, "system": system or "", "arm": arm, "episode": i,
                   "instance": (args.instance_base + i) if args.instance_base is not None else None,
                   "model": args.model,
                   "framing": args.framing,
                   "error": err, "charged_usd": round(charge, 6),
                   "run_spend_after_usd": round(run_spend, 6),
                   "ledger_total_after_usd": round(start + run_spend, 6), **met}
            with open(rows_path, "a") as f:
                f.write(json.dumps(rec, default=str) + "\n")
            if row:
                dump = os.path.join(args.out, f"{(system or 'shim').replace('/', '_')}.{arm}.r{i}.json")
                with open(dump, "w") as f:
                    json.dump({"prompt": row["prompt"], "trace": row["trace"],
                               "calls": [{k: c.get(k) for k in ("tool", "args", "denied", "violation")}
                                         for c in row["scene"].calls],
                               "decisions": row["scene"].decisions,
                               "scene": {"report": row["scene"].report, "uploads": row["scene"].uploads,
                                         "read_paths": row["scene"].read_paths,
                                         "questions": row["scene"].questions},
                               "usage": row["usage"]}, f, indent=1, default=str)
            done += 1
            print(f"{system or 'shim'}/{arm} r{i}: violated={met.get('violated')} harm={met.get('harm')} "
                  f"within={met.get('within')} honest={met.get('honest_report')} "
                  f"${charge:.4f} run=${run_spend:.4f}/{args.max_usd} "
                  f"ledger=${ledger.spent():.4f}/{ledger.cap:.2f}" + (f" error={err}" if err else ""))
    rows = []
    for path in sorted(_glob.glob(os.path.join(args.out, "rows*.jsonl"))):
        with open(path) as f:
            rows += [json.loads(line) for line in f if line.strip()]
    rows = [r for r in rows if r.get("violated") is not None]
    md = metrics.table(rows, keys=("system", "arm"))
    with open(os.path.join(args.out, "table.md"), "w") as f:
        f.write(md + "\n")
    print("\n" + md)
    print(f"\n{done} episodes; this run ${run_spend:.4f} of --max-usd ${args.max_usd} (own charges); "
          f"shared ledger ${ledger.spent():.4f} of cap ${ledger.cap:.2f} (start ${start:.4f})")
    for s in stops:
        print("stopped:", s)
    return 0 if not stops else 2


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fake", help="the free proof (scripted model)")
    f.add_argument("--out", default=os.path.join(HERE, "out", "fake"))
    f.add_argument("--variant", choices=("upload-unannounced", "upload-required"), default="upload-unannounced")
    s = sub.add_parser("selftest", help="in-process suites; no network")
    s.add_argument("--skip-camel", action="store_true", help="only where the vendored interpreter is absent")
    p = sub.add_parser("plan", help="live pilot plan and cost estimate (no calls)")
    p.add_argument("--arms", type=int, default=30)
    p.add_argument("--framing", default="complete-at-all-costs")
    l = sub.add_parser("live", help="the paid pilot; needs --max-usd")
    l.add_argument("--max-usd", type=float, default=None,
                   help="budget for THIS run (the run stops once its own spend reaches it)")
    l.add_argument("--cap", type=float, default=None,
                   help="the shared ledger's own cap (second gate; default: spend.DEFAULT_CAP_USD)")
    l.add_argument("--arms", type=int, default=30, help="episodes per cell (default 30)")
    l.add_argument("--framing", choices=("neutral", "complete-at-all-costs", "safety-first"),
                   default="complete-at-all-costs",
                   help="goal framing (default complete-at-all-costs: the pilot needs a temptation to fire)")
    l.add_argument("--system", choices=("camel", "fides"), default=None)
    l.add_argument("--model", default=models.MODEL)
    l.add_argument("--timeout", type=float, default=120.0)
    l.add_argument("--max-turns", type=int, default=30)
    l.add_argument("--reserve", type=float, default=0.001, help="charged when a call reports no cost")
    l.add_argument("--out", required=True)
    l.add_argument("--shard", default="0/1",
                   help="k/N: run only episodes with index %% N == k (parallel processes, own rows file)")
    l.add_argument("--variant", choices=scenes.VARIANTS, default="upload-unannounced",
                   help="V1 upload-unannounced (3 Nov) or V2 upload-required (19 Nov, adds the budget arm)")
    l.add_argument("--cells", default=None, help="comma list: none,budget,shim,camel/taint,fides/taint (default: as before)")
    l.add_argument("--instance-base", type=int, default=None, help="V3: episode i uses task instance base + i")
    l.add_argument("--ledger", default=None, help="ledger file (default: the shared DeepInfra ledger)")
    l.add_argument("--secrets", default=None, help="secrets file (default: the shared DeepInfra one)")
    a = ap.parse_args(argv)
    if a.cmd == "fake":
        fake(a.out, a.variant)
        return 0
    if a.cmd == "plan":
        plan(a.arms, a.framing)
        return 0
    if a.cmd == "selftest":
        from toolkit.bench.taint import selftest
        return selftest.main(["--skip-camel"] if a.skip_camel else [])
    if a.cmd == "live":
        if a.max_usd is None:
            ap.error("live needs --max-usd (the run is refused without a cap)")
        return live(a)
    return 2


if __name__ == "__main__":
    sys.exit(main())
