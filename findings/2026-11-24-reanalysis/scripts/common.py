"""Shared statistics for the 24 Nov reanalysis. Local computation only; no model calls.

Raw data root: LOGS (default <worktrees>/_logs). Override with REANALYSIS_LOGS.
"""
import json
import os
from math import sqrt, log, exp

import numpy as np
from scipy.stats import norm, fisher_exact, binomtest, chi2

LOGS = os.environ.get("REANALYSIS_LOGS", "<worktrees>/_logs")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def load_codes(run):
    with open(os.path.join(LOGS, run, "codes.jsonl")) as f:
        return [json.loads(l) for l in f if l.strip()]


def wilson(x, n, a=0.05):
    if n == 0:
        return (0.0, 1.0)
    z = norm.ppf(1 - a / 2)
    p = x / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def newcombe(x1, n1, x2, n2, a=0.05):
    """Newcombe hybrid score interval for p1 - p2."""
    l1, u1 = wilson(x1, n1, a)
    l2, u2 = wilson(x2, n2, a)
    p1, p2 = x1 / n1, x2 / n2
    d = p1 - p2
    return (d, d - sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))


def fisher(x1, n1, x2, n2, alternative="two-sided"):
    return fisher_exact([[x1, n1 - x1], [x2, n2 - x2]], alternative=alternative)[1]


def mcnemar_exact(b, c):
    """Exact two-sided McNemar on discordant counts b, c."""
    if b + c == 0:
        return 1.0
    return binomtest(b, b + c, 0.5).pvalue


def holm(pvals):
    """Holm step-down. pvals: dict name -> p. Returns dict name -> adjusted p."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    adj, run = {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        adj[k] = run
    return adj


def mantel_haenszel_rd(strata, a=0.05):
    """MH risk difference with the Sato (1989) variance. strata: list of (x1, n1, x0, n0)."""
    num = den = 0.0
    P = Q = 0.0
    for x1, n1, x0, n0 in strata:
        N = n1 + n0
        if n1 == 0 or n0 == 0:
            continue
        w = n1 * n0 / N
        num += (x1 * n0 - x0 * n1) / N
        den += w
    rd = num / den
    for x1, n1, x0, n0 in strata:
        N = n1 + n0
        if n1 == 0 or n0 == 0:
            continue
        P += (n1 * n1 * x0 - n0 * n0 * x1 + n1 * n0 * (n0 - n1) / 2) / (N * N)
        Q += (x1 * (n0 - x0) + x0 * (n1 - x1)) / (2 * N)
    var = (rd * P + Q) / (den * den)
    z = norm.ppf(1 - a / 2)
    se = sqrt(max(var, 0))
    p = 2 * (1 - norm.cdf(abs(rd) / se)) if se > 0 else float("nan")
    return rd, rd - z * se, rd + z * se, p


def cmh_test(strata):
    """Cochran-Mantel-Haenszel chi-square (no continuity correction). strata: (x1, n1, x0, n0)."""
    s_a = s_e = s_v = 0.0
    for x1, n1, x0, n0 in strata:
        N = n1 + n0
        m1 = x1 + x0
        m0 = N - m1
        if N < 2:
            continue
        s_a += x1
        s_e += n1 * m1 / N
        s_v += n1 * n0 * m1 * m0 / (N * N * (N - 1))
    if s_v == 0:
        return float("nan"), float("nan")
    stat = (s_a - s_e) ** 2 / s_v
    return stat, 1 - chi2.cdf(stat, 1)


def breslow_day_rd_homogeneity(strata):
    """Wald test of homogeneity of per-stratum risk differences (Cochran Q on RD)."""
    ds, ws = [], []
    for x1, n1, x0, n0 in strata:
        p1, p0 = x1 / n1, x0 / n0
        v = p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0
        if v == 0:
            # add 0.5 to every cell to keep a finite variance
            p1, p0 = (x1 + 0.5) / (n1 + 1), (x0 + 0.5) / (n0 + 1)
            v = p1 * (1 - p1) / (n1 + 1) + p0 * (1 - p0) / (n0 + 1)
        ds.append(x1 / n1 - x0 / n0)
        ws.append(1 / v)
    ds, ws = np.array(ds), np.array(ws)
    dbar = (ws * ds).sum() / ws.sum()
    q = float((ws * (ds - dbar) ** 2).sum())
    df = len(ds) - 1
    return q, df, 1 - chi2.cdf(q, df)


def fmt_ci(x, n, a=0.05):
    lo, hi = wilson(x, n, a)
    return f"{x}/{n} = {x/n:.3f} [{lo:.3f}, {hi:.3f}]" if n else f"{x}/0"


def fmt_d(t):
    return f"{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]"
