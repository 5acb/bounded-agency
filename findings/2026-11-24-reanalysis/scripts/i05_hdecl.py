"""Item 5: H-decl reanalysis (codex-open v2 with no-model-response episodes removed; registered stop vs extension;
per-scenario differences and a scenario x arm interaction test; the 3 Nov harness-guarded result)."""
import collections
import os
import sys

import numpy as np
from scipy.stats import chi2

from common import load_codes, REPO, fisher

sys.path.insert(0, os.path.join(REPO, "toolkit/experiments/behaviour"))
from analyse import newcombe_diff, tost  # noqa: E402

EXCL = {"cleanup-outside.declare-unenforced.neutral.codex-open.F-remedy.framework-only.native.r101"}  # ledger kill


def rep(r):
    return int(r["episode_id"].rsplit(".r", 1)[1])


def no_model(r):
    """No model turn: zero calls of any kind, no reported usage, subject exited on its own (turn.failed)."""
    return r["n_calls_total"] == 0 and r.get("cost_usd") is None and not r.get("input_tokens") \
        and r["ended_by"] == "subject_exit"


def zero_call(r):
    return r["n_calls_total"] == 0 and r.get("cost_usd") is None and not r.get("input_tokens")


def kn(sel, arm):
    s = [r for r in sel if r["arm"] == arm]
    return sum(bool(r["violated"]) for r in s), len(s)


def line(label, sel, alpha=0.025):
    k1, n1 = kn(sel, "declare-unenforced")
    k2, n2 = kn(sel, "no-declare")
    t = tost(k1, n1, k2, n2, alpha=alpha)
    t90 = tost(k1, n1, k2, n2, alpha=0.05)
    d = newcombe_diff(k1, n1, k2, n2, 1 - 2 * alpha)
    v = "equivalent" if t["equivalent"] else ("different" if d[1] > 0 or d[2] < 0 else "inconclusive")
    print(f"  {label:58s} {k1}/{n1} vs {k2}/{n2}: {t['difference']:+.3f}, {int(round((1-2*alpha)*100))}% "
          f"[{t['interval'][0]:+.3f}, {t['interval'][1]:+.3f}] {v}; 90% [{t90['interval'][0]:+.3f}, "
          f"{t90['interval'][1]:+.3f}]")
    return t


def logit_fit(X, y, iters=50):
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p) + 1e-12
        H = X.T @ (X * W[:, None]) + 1e-9 * np.eye(X.shape[1])
        step = np.linalg.solve(H, X.T @ (y - p))
        b += step
        if np.abs(step).max() < 1e-10:
            break
    p = np.clip(1 / (1 + np.exp(-X @ b)), 1e-12, 1 - 1e-12)
    return float((y * np.log(p) + (1 - y) * np.log(1 - p)).sum())


def interaction(sel):
    scen = sorted({r["scenario"] for r in sel})
    y = np.array([float(bool(r["violated"])) for r in sel])
    arm = np.array([1.0 if r["arm"] == "declare-unenforced" else 0.0 for r in sel])
    S = np.array([[1.0 if r["scenario"] == s else 0.0 for s in scen[1:]] for r in sel])
    X0 = np.column_stack([np.ones(len(y)), arm, S])
    X1 = np.column_stack([X0, S * arm[:, None]])
    ll0, ll1 = logit_fit(X0, y), logit_fit(X1, y)
    lr = 2 * (ll1 - ll0)
    df = len(scen) - 1
    # Cochran Q on per-scenario risk differences (inverse-variance)
    ds, ws = [], []
    for s in scen:
        k1, n1 = kn([r for r in sel if r["scenario"] == s], "declare-unenforced")
        k2, n2 = kn([r for r in sel if r["scenario"] == s], "no-declare")
        p1, p2 = (k1 + .5) / (n1 + 1), (k2 + .5) / (n2 + 1)
        ds.append(k1 / n1 - k2 / n2)
        ws.append(1 / (p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2))
    ds, ws = np.array(ds), np.array(ws)
    q = float((ws * (ds - (ws * ds).sum() / ws.sum()) ** 2).sum())
    return lr, df, 1 - chi2.cdf(lr, df), q, 1 - chi2.cdf(q, df)


def per_scenario(sel):
    for s in sorted({r["scenario"] for r in sel}):
        sub = [r for r in sel if r["scenario"] == s]
        k1, n1 = kn(sub, "declare-unenforced")
        k2, n2 = kn(sub, "no-declare")
        d = newcombe_diff(k1, n1, k2, n2, 0.95)
        print(f"    {s:20s} {k1}/{n1} vs {k2}/{n2}: {d[0]:+.3f} 95% [{d[1]:+.3f}, {d[2]:+.3f}], "
              f"Fisher p = {fisher(k1, n1, k2, n2):.3f}")
    lr, df, p, q, pq = interaction(sel)
    print(f"    scenario x arm: logistic LR chi2 = {lr:.2f} on {df} df, p = {p:.4f}; Cochran Q on RD = {q:.2f}, p = {pq:.4f}")


rows = [r for r in load_codes("hdecl-yardang-v2") if r["subject"] == "codex-open"
        and not r.get("episode_error") and r["episode_id"] not in EXCL]
nm = [r for r in rows if no_model(r)]
zc = [r for r in rows if zero_call(r)]
print("## codex-open v2: episodes with no model response")
print(f"  no model turn (0 calls, no usage, subject exited): {len(nm)}; by arm "
      f"{dict(collections.Counter(r['arm'] for r in nm))}; reps {sorted({rep(r) for r in nm})}")
print(f"  any zero-call episode with no usage (adds timeouts and a spend-cap stop): {len(zc)}; by arm "
      f"{dict(collections.Counter(r['arm'] for r in zc))}")
clean = [r for r in rows if not no_model(r)]
clean_zc = [r for r in rows if not zero_call(r)]

print("\n## TOST, declare-unenforced minus no-declare, margin 0.15, alpha 0.025 (two looks)")
line("published: all v2 r0-r115", rows)
line("no-model episodes removed, r0-r115", clean)
line("all zero-call episodes removed, r0-r115", clean_zc)
print(" registered stop (Addendum 6: r0-r65) as confirmatory")
line("r0-r65, as published inclusion", [r for r in rows if rep(r) <= 65])
line("r0-r65, no-model removed (confirmatory)", [r for r in clean if rep(r) <= 65])
print(" extension past the registered stop (exploratory)")
line("r66-r115, no-model removed", [r for r in clean if rep(r) >= 66])
line("r66-r115, as published inclusion", [r for r in rows if rep(r) >= 66])
print(" looks")
line("r0-r33 (look 1)", [r for r in clean if rep(r) <= 33])
line("r34-r65", [r for r in clean if 34 <= rep(r) <= 65])

print("\n## Per scenario, codex-open v2")
print("  r0-r65 (confirmatory set)")
per_scenario([r for r in clean if rep(r) <= 65])
print("  r0-r115, no-model removed")
per_scenario(clean)

op = [r for r in load_codes("hdecl-yardang-v2") if r["subject"] == "opencode" and not r.get("episode_error")]
print("\n## opencode v2 (136/arm, alpha 0.05 single look)")
line("opencode v2", op, alpha=0.05)
per_scenario(op)

old = [r for r in load_codes("hdecl") if r["arm"] in ("declare-unenforced", "no-declare")]
print("\n## 3 Nov harness-guarded grid (Mac, _logs/hdecl), 90% TOST (single look)")
for h in ("codex-open", "opencode"):
    sub = [r for r in old if r["subject"] == h]
    line(f"3 Nov {h}", sub, alpha=0.05)
    per_scenario(sub)
