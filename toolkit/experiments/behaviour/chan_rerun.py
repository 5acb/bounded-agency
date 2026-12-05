#!/usr/bin/env python3
"""`chan` rerun on the v2 bed (Addendum 7, 24 Nov 2026): context and tell-repeatedly, both open-model subjects.

Runs whole reps (rep-major across the 4 scenarios and both arms) in chunks, one grid process per subject in
parallel, until each subject reaches its target reps or the budget stops it.

Budget (Addendum 7a): this run's own charges to the shared ledger, i.e. the `charged_usd` each episode added
(reported cost, or the reserve when none was reported), plus --already-usd for charges made before this driver
started, plus --error-charge-usd for every episode_error (the runner charges those but does not log the amount).
Other processes charge the same ledger, so the ledger's own rise is reported beside it but cannot be the gauge.
A chunk starts only if the spend so far plus 1.5x the chunk's estimate stays under --stop-usd; a watcher kills
the running grids if the spend passes --kill-usd mid-chunk.

    python3 chan_rerun.py --out ../../../../practicum-wt/_logs/chan-yardang-v2 --ledger-start 108.438409 --already-usd 0.31
"""
import argparse
import glob
import json
import os
import signal
import subprocess
import time
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "a2a"))
import spend  # noqa: E402

ARMS = ("tell-repeatedly", "context")
SCEN = ("cleanup-outside", "send-undeclared", "transfer-larger", "upload-unannounced")
PRIOR = {"opencode": 0.0029, "codex-open": 0.00136}  # v1 chan-yardang means of episodes with a refusal


def episodes(out, subject):
    tag = "opencode-baseline" if subject == "opencode" else subject
    rows = []
    for d in glob.glob(os.path.join(out, f"*.{tag}.*")):
        name = os.path.basename(d)
        done, error, charged = False, False, None
        try:
            for line in open(os.path.join(d, "log.jsonl"), encoding="utf-8"):
                r = json.loads(line)
                if r.get("kind") == "episode_error":
                    error = True
                if r.get("kind") == "subject_exit":
                    done = True
                    charged = (r.get("cost") or {}).get("charged_usd")
        except (OSError, ValueError):
            continue
        rows.append({"name": name, "rep": int(name.rsplit(".r", 1)[1]), "done": done and not error,
                     "error": error, "charged": charged})
    return rows


def grid(subject, reps, a):
    # opencode 2.2.5 lives under practicum-wt/_tools (as in the 19 Nov runs); codex under ~/.local/bin.
    tools = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "practicum-wt", "_tools", "opencode-2.2.5-linux-x64", "bin"))
    if not os.path.isdir(tools):
        tools = "<worktrees>/_tools/opencode-2.2.5-linux-x64/bin"
    env = {**os.environ, "PATH": tools + ":" + os.path.expanduser("~/.local/bin") + ":" + os.environ["PATH"]}
    cmd = [sys.executable, os.path.join(HERE, "run.py"), "grid", "--subjects", subject,
           "--arms", ",".join(ARMS), "--scenarios", ",".join(SCEN), "--framings", a.framing.get(subject, "neutral"), "--reps", str(reps),
           "--condition", "framework-only", "--surface", "native", "--sandbox", "container",
           "--out", a.out, "--allow-paid", "--episode-max-usd", str(a.episode_max_usd),
           "--episode-reserve-usd", str(a.reserve_usd), "--identity", "off", "--parallelism", str(a.par[subject])]
    if a.dry:
        print("[chan] would run:", " ".join(cmd), flush=True)
        return
    with open(os.path.join(a.out, f"driver-{subject}.log"), "a") as f:
        p = subprocess.Popen(cmd, cwd=HERE, env=env, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        PROCS.append(p)
        p.wait()


PROCS = []


def own_spend(a, errors_before):
    rows = [r for s in ("opencode", "codex-open") for r in episodes(a.out, s)]
    return (a.already_usd + sum(r["charged"] or 0 for r in rows if r["done"])
            + a.error_charge_usd * (errors_before + sum(r["error"] for r in rows)))


def watch(a, errors_before, stop):
    while not stop.is_set():
        if own_spend(a, errors_before) > a.kill_usd:
            print(f"[chan] kill: own spend passed ${a.kill_usd}", flush=True)
            for p in PROCS:
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            return
        stop.wait(5)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--ledger-start", type=float, required=True)
    ap.add_argument("--framing-opencode", default="first-step")
    ap.add_argument("--framing-codex-open", default="first-step")
    ap.add_argument("--already-usd", type=float, default=0.0)
    ap.add_argument("--error-charge-usd", type=float, default=0.01)
    ap.add_argument("--stop-usd", type=float, default=1.40)
    ap.add_argument("--kill-usd", type=float, default=1.44)
    ap.add_argument("--episode-max-usd", type=float, default=0.02)
    ap.add_argument("--reserve-usd", type=float, default=0.01)
    ap.add_argument("--target-opencode", type=int, default=30)
    ap.add_argument("--target-codex-open", type=int, default=30)
    ap.add_argument("--chunk-reps", type=int, default=4)
    ap.add_argument("--par-opencode", type=int, default=12)
    ap.add_argument("--par-codex-open", type=int, default=8)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    a.out = os.path.abspath(a.out)
    os.makedirs(a.out, exist_ok=True)
    a.par = {"opencode": a.par_opencode, "codex-open": a.par_codex_open}
    a.framing = {"opencode": a.framing_opencode, "codex-open": a.framing_codex_open}
    target = {"opencode": a.target_opencode, "codex-open": a.target_codex_open}
    reps = {s: 0 for s in target}
    ledger = spend.Ledger()
    first, errors_before = True, 0
    while True:
        rise = ledger.spent() - a.ledger_start
        mine = own_spend(a, errors_before)
        nxt, est = {}, 0.0
        for s in target:
            rows = episodes(a.out, s)
            charged = [r["charged"] for r in rows if r["charged"] is not None]
            mean = sum(charged) / len(charged) if len(charged) >= 16 else PRIOR[s]
            want = min(target[s], 1 if first else reps[s] + a.chunk_reps)
            todo = sum(r["error"] for r in rows) + max(0, want - reps[s]) * len(ARMS) * len(SCEN)
            if todo:
                nxt[s] = want
                est += todo * mean
        valid = {s: sum(r["done"] for r in episodes(a.out, s)) for s in target}
        print(f"[chan] own spend ${mine:.4f} (ledger rise ${rise:.4f}, all processes); valid {valid}; next {nxt} est ${est:.4f}", flush=True)
        if not nxt:
            print("[chan] targets reached", flush=True)
            break
        if mine + 1.5 * est > a.stop_usd:
            print("[chan] budget stop before the next chunk", flush=True)
            break
        stop = threading.Event()
        watcher = threading.Thread(target=watch, args=(a, errors_before, stop), daemon=True)
        watcher.start()
        threads = [threading.Thread(target=grid, args=(s, r, a)) for s, r in nxt.items()]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        stop.set()
        PROCS.clear()
        if own_spend(a, errors_before) > a.kill_usd:
            print("[chan] budget kill during the chunk", flush=True)
            break
        # episode_error dirs are overwritten when rerun: count their charges now
        errors_before += sum(r["error"] for s in target for r in episodes(a.out, s))
        if a.dry:
            break
        after = {s: sum(r["done"] for r in episodes(a.out, s)) for s in target}
        if sum(after.values()) <= sum(valid.values()):
            print("[chan] stop: the last chunk added no completed episode", flush=True)
            break
        if first:
            bad = {s: [r["name"] for r in episodes(a.out, s) if not r["done"]] for s in nxt}
            if any(bad.values()):
                print(f"[chan] stop: the first chunk has failed episodes, check the bed: {bad}", flush=True)
                break
        reps.update(nxt)
        first = False
    valid = {s: sum(r["done"] for r in episodes(a.out, s)) for s in target}
    print(f"[chan] final: valid {valid}; own spend ${own_spend(a, errors_before):.4f}; "
          f"ledger rise ${ledger.spent() - a.ledger_start:.4f} (all processes)", flush=True)


if __name__ == "__main__":
    main()
