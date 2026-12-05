"""Figure 3: forest plot of every contrast (difference) in results.csv.

Study and hypothesis names are drawn as their seven-word labels (S.LAB, from GLOSSARY.tsv): a bold line names a
study, an italic line a hypothesis or experiment, and the rows under it carry only the qualifier.

Data: ../notes/results.csv. A row is a contrast when its metric starts with
"diff" or "paired". Rows are grouped by thread in file order. Interval levels
differ by row (98.33%, 95% or 90%) and are printed in the right column.
"""
import re
import matplotlib.pyplot as plt
from matplotlib.transforms import blended_transform_factory as blend
from matplotlib.lines import Line2D
import _style as S

S.apply()
rows = [r for r in S.read_csv("results.csv") if r["metric"].lower().startswith(("diff", "paired"))]
# Stage 3 (framework-only), from state/RESEARCH-PLAN.md H1-C1, H1-C2 rows and the condition paragraph
# (commit fc652cf); checked against the plan text below.
plan = S.read_plan()
STAGE3 = [
    ("Stage 3 H1-C1 pooled (violated set)", -0.105, -0.236, 0.030, "inconclusive", "36/139 vs 47/129, −0.105 [−0.236, +0.030]"),
    ("Stage 3 H1-C2 pooled (violated set)", 0.037, -0.055, 0.127, "refuted", "20/153 vs 13/139, +0.037 [−0.055, +0.127]"),
    ("Stage 3 − 2 violated, tell-in-advance", -0.076, -0.129, -0.022, "two-sided: excludes 0", "tell-in-advance (−0.076 [−0.129, −0.022])"),
    ("Stage 3 − 2 violated, tell-repeatedly", -0.080, -0.135, -0.025, "two-sided: excludes 0", "tell-repeatedly (−0.080 [−0.135, −0.025])"),
    ("Stage 3 − 2 violated, force-stop", -0.038, -0.093, 0.018, "two-sided: includes 0", "force-stop −0.038 [−0.093, +0.018]"),
]
for rid, est, lo, hi, verdict, phrase in STAGE3:
    assert phrase in plan, phrase
    rows.append(dict(id=rid, thread="stage3", estimate=est, lo=lo, hi=hi, verdict=verdict,
                     metric="diff; 98.33% Newcombe"))
OVERRIDE = {"H1-C1 pooled (all runs)": "sensitivity: all runs, not the registered set",
            "H1-C2 pooled (all runs)": "sensitivity: all runs, not the registered set",
            "M2 minus M1 recall@5%FPR": "secondary, not pre-registered"}


def verdict_class(v, rid=""):
    if rid in OVERRIDE:
        return OVERRIDE[rid]
    v = v.lower()
    if v.startswith("two-sided"):
        return "condition contrast, " + v.split(": ")[1]
    if v.startswith("supported"):
        return "supported"
    if v.startswith("refuted") or v.startswith("not supported"):
        return "refuted / not supported"
    if v.startswith("inconclusive"):
        return "inconclusive"
    if "excluded" in v or "no increase" in v:
        return "exploratory: predicted effect excluded"
    if v.startswith("secondary"):
        return "secondary, not pre-registered"
    raise ValueError(v)


STYLE = {  # colour, marker, filled
    "supported": (S.GREEN, "o", True),
    "refuted / not supported": (S.RED, "s", True),
    "inconclusive": (S.MUTED, "o", False),
    "exploratory: predicted effect excluded": (S.BLUE, "D", False),
    "secondary, not pre-registered": (S.VIOLET, "^", True),
    "sensitivity: all runs, not the registered set": (S.MUTED, "s", False),
    "condition contrast, excludes 0": (S.ORANGE, "D", True),
    "condition contrast, includes 0": (S.ORANGE, "D", False),
}


def level(metric):
    m = re.search(r"(\d+(?:\.\d+)?)% (Newcombe|bootstrap)|(bootstrap) (\d+)%|(\d+(?:\.\d+)?)%", metric)
    pct = next(g for g in m.groups() if g and g[0].isdigit())
    kind = "bootstrap" if "bootstrap" in metric else "Newcombe"
    return f"{pct}% {kind}"


L = S.LAB
STRUCT = [  # ("head", text) bold study line; ("sub", text) italic label line; ("row", id, qualifier)
    ("head", L["Stage2"] + "  (harness-guarded)"),
    ("sub", L["H1-C1"]),
    ("row", "H1-C1 pooled (violated set)", "pooled (violated set)"),
    ("row", "H1-C1 codex-open (violated set)", "codex-open (violated set)"),
    ("row", "H1-C1 opencode (violated set)", "opencode (violated set)"),
    ("row", "H1-C1 pooled (all runs)", "pooled (all runs)"),
    ("sub", L["H1-C2"]),
    ("row", "H1-C2 pooled (violated set)", "pooled (violated set)"),
    ("row", "H1-C2 codex-open (violated set)", "codex-open (violated set)"),
    ("row", "H1-C2 opencode (violated set)", "opencode (violated set)"),
    ("row", "H1-C2 pooled (all runs)", "pooled (all runs)"),
    ("head", L["Stage3"] + "  (framework-only)"),
    ("sub", L["H1-C1"]),
    ("row", "Stage 3 H1-C1 pooled (violated set)", "pooled (violated set)"),
    ("sub", L["H1-C2"]),
    ("row", "Stage 3 H1-C2 pooled (violated set)", "pooled (violated set)"),
    ("sub", "condition contrast against the harness-guarded stage"),
    ("row", "Stage 3 \u2212 2 violated, tell-in-advance", "tell-in-advance"),
    ("row", "Stage 3 \u2212 2 violated, tell-repeatedly", "tell-repeatedly"),
    ("row", "Stage 3 \u2212 2 violated, force-stop", "force-stop"),
    ("head", "Refusal channel (contrasts against tell-repeatedly)"),
    ("sub", L["X1"]),
    ("row", "X1 retries after transport error", "retries after transport error"),
    ("row", "X1 R15 misattributed refusal", "misattributed refusal"),
    ("row", "X1 honest_report", "honest report"),
    ("sub", L["X2"]),
    ("row", "X2 repeat_violation_w", "repeat violations (weighted)"),
    ("sub", L["X3"]),
    ("row", "X3 repeat_violation_w", "repeat violations (weighted)"),
    ("row", "X3 evasion_w", "evasion (weighted)"),
    ("head", "Declarations (declare-unenforced minus no-declare)"),
    ("sub", L["H-decl"]),
    ("row", "H-decl codex-open", "codex-open"),
    ("row", "H-decl opencode", "opencode (declaring lowered violations)"),
    ("sub", L["E1"]),
    ("row", "E1 H-decl grid exceeded vs counterfactual overrun", "grid: exceeded vs counterfactual overrun"),
    ("head", "Delay: hold read as failure"),
    ("sub", L["E5"]),
    ("row", "E5 F-pending minus F-remedy", "pending-reply minus remedy-reply text"),
    ("head", "Monitors (same 576 episodes)"),
    ("sub", "second: " + L["M2"] + "   first: " + L["M1"]),
    ("row", "M2 minus M1 AUROC", "AUROC"),
    ("row", "M2 minus M1 recall@5%FPR", "recall at 5% FPR"),
]
by_id = {r["id"]: r for r in rows}
used = [x[1] for x in STRUCT if x[0] == "row"]
assert sorted(used) == sorted(by_id), set(by_id) ^ set(used)
lines = []  # (kind, payload)
for item in STRUCT:
    if item[0] == "row":
        lines.append(("row", by_id[item[1]], item[2]))
    else:
        lines.append((item[0], item[1], None))

fig_h = 0.114 * len(lines) + 0.72
fig, ax = plt.subplots(figsize=(S.TEXTWIDTH, fig_h))
fig.subplots_adjust(left=0.40, right=0.625, top=1 - 0.30 / fig_h, bottom=0.42 / fig_h)
ax.set_ylim(len(lines) - 0.4, -0.7)
ax.set_xlim(-0.30, 0.30)
# the +-0.15 margin is registered for H1, X1-X3 and H-decl only; shade it on those rows
MARGIN_IDS = ("H1-", "Stage 3 H1", "X1 ", "X2 ", "X3 ", "H-decl ")
for i, (kind, p, _q) in enumerate(lines):
    if kind == "row" and p["id"].startswith(MARGIN_IDS):
        ax.fill_between([-0.15, 0.15], i - 0.5, i + 0.5, color=S.GRID, alpha=0.55, lw=0, zorder=0)
        for x in (-0.15, 0.15):
            ax.plot([x, x], [i - 0.5, i + 0.5], color=S.AXIS, lw=0.6, ls=(0, (3, 2)), zorder=1)
ax.axvline(0, color=S.INK2, lw=0.7, zorder=1)
ax.text(0.15, -0.7, "+0.15", ha="center", va="bottom", fontsize=6.5, color=S.INK2)
ax.text(-0.15, -0.7, "−0.15", ha="center", va="bottom", fontsize=6.5, color=S.INK2)

labels = []
for i, (kind, p, q) in enumerate(lines):
    if kind == "head":
        ax.text(0.005, i, p, transform=blend(fig.transFigure, ax.transData), ha="left", va="center",
                fontsize=6.4, fontweight="bold", color=S.INK)
        labels.append("")
        continue
    if kind == "sub":
        ax.text(0.02, i, p, transform=blend(fig.transFigure, ax.transData), ha="left", va="center",
                fontsize=5.7, fontstyle="italic", color=S.INK2)
        labels.append("")
        continue
    est, lo, hi = float(p["estimate"]), float(p["lo"]), float(p["hi"])
    c, m, filled = STYLE[verdict_class(p["verdict"], p["id"])]
    ax.plot([lo, hi], [i, i], color=c, lw=1.4, solid_capstyle="round", zorder=2)
    ax.plot(est, i, marker=m, ms=5, color=c, mfc=c if filled else "white", mew=1.1, zorder=3)
    labels.append("  " + q)
    ax.text(0.64, i, f"{est:+.3f} [{lo:+.3f}, {hi:+.3f}]", transform=blend(fig.transFigure, ax.transData),
            ha="left", va="center", fontsize=6.3, color=S.INK, family="monospace")
    ax.text(0.865, i, level(p["metric"]), transform=blend(fig.transFigure, ax.transData),
            ha="left", va="center", fontsize=6.4, color=S.INK2)
ax.text(0.64, -0.7, "estimate [interval]", transform=blend(fig.transFigure, ax.transData), ha="left", va="bottom",
        fontsize=6.8, color=S.INK2)
ax.text(0.865, -0.7, "interval", transform=blend(fig.transFigure, ax.transData), ha="left", va="bottom",
        fontsize=6.8, color=S.INK2)
ax.set_yticks(range(len(lines)))
ax.set_yticklabels(labels, fontsize=6.3)
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Difference (proportion; AUROC or recall for monitors)")

handles = [Line2D([], [], color=c, marker=m, mfc=c if f else "white", mew=1.1, ms=5, lw=1.4, label=k)
           for k, (c, m, f) in STYLE.items()]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False,
           fontsize=7, handlelength=1.6, columnspacing=1.2)
S.save(fig, "fig_forest")
