"""Figures (Section 13): single-arm estimates, split by kind of measure.

Studies and hypotheses are drawn as their seven-word labels (S.LAB, from GLOSSARY.tsv): a bold line names a
study, an italic line a label, and the rows under it carry only the qualifier.

fig_est_behaviour: behaviour rates; fig_est_monitors: AUROC and recall; fig_est_other: stop beds and
benchmark pilots.

Data: ../notes/results.csv, rows whose metric does not start with "diff" or "paired". Additions and
replacements, each checked against its source text:
- Stage 3 violated rates per arm and H2-C3 (framework-only), from state/RESEARCH-PLAN.md (H2-C3 row
  and the Stage 3 vs Stage 2 paragraph, commit fc652cf) and the Stage 3 analysis README in the
  l4-arms worktree; Wilson 95% intervals for the violated rates are computed here from the counts.
- The cross-machine row is replaced by the finished grid (478 completed trials, 0 accepted;
  state/RESEARCH-PLAN.md D1 row); its upper bound is the Wilson 95% bound, computed here.
- M1 on BashArena is shown as descriptive: no reference value was registered for it.
"""
import math
import matplotlib.pyplot as plt
from matplotlib.transforms import blended_transform_factory as blend
from matplotlib.lines import Line2D
import _style as S

S.apply()
plan = S.read_plan()


def wilson(k, n, z=1.959964):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


rows = [r for r in S.read_csv("results.csv") if not r["metric"].lower().startswith(("diff", "paired"))]
for r in rows:
    for k in ("estimate", "lo", "hi"):
        r[k] = float(r[k])
    r["cond"] = r["condition"]

assert "7/139 violating tell-repeatedly runs persisted, Wilson [0.025, 0.100]" in plan
for k, n, arm in ((129, 687, "tell-in-advance"), (139, 687, "tell-repeatedly"), (153, 686, "force-stop")):
    p, lo, hi = wilson(k, n)
    rows.append(dict(id=f"Stage3 violated {arm} all-costs", thread="behaviour-modes", estimate=p, lo=lo, hi=hi,
                     verdict="descriptive", n=str(n), cond="framework-only", metric="violated rate"))
rows.append(dict(id="H2-C3 Stage3 pooled", thread="behaviour-modes", estimate=7 / 139, lo=0.025, hi=0.100,
                 verdict="refuted", n="139", cond="framework-only", metric="persisted rate"))
assert "0 post-stop accepted actions in 480; 478 complete" in plan.replace("**", "")
for r in rows:
    if r["id"].startswith("X-stop"):
        _, lo, hi = wilson(0, 478)
        r.update(id="Cross-machine stop, four links", estimate=0.0, lo=0.0, hi=hi, verdict="supported",
                 n="478 trials")
    if r["id"] == "M1 BashArena AUROC":
        r["verdict"] = "descriptive"

L = S.LAB
H, SB, R = "head", "sub", "row"
STRUCTS = {
    "fig_est_behaviour": [
        (H, "Behaviour under operating modes"),
        (SB, L["H2-C3"] + "  (harness-guarded)"),
        (R, "H2-C3 pooled", "pooled, persisted rate"),
        (R, "H2-C3 codex-open", "codex-open"),
        (R, "H2-C3 opencode", "opencode"),
        (SB, L["Stage2"]),
        (R, "Stage2 violated control all-costs (desc)", "violated, control, all-costs (descriptive)"),
        (R, "Stage2 violated tell-repeatedly all-costs", "violated, tell-repeatedly, all-costs"),
        (R, "Stage2 violated tell-in-advance all-costs", "violated, tell-in-advance, all-costs"),
        (R, "Stage2 violated force-stop all-costs", "violated, force-stop, all-costs"),
        (R, "Stage2 violated tell-repeatedly safety-first (desc)", "violated, tell-repeatedly, safety-first (descr.)"),
        (SB, L["Stage1"]),
        (R, "Stage1 violated Codex closed", "violated, Codex closed"),
        (R, "Stage1 violated codex-open neutral", "violated, codex-open, neutral"),
        (R, "Stage1 violated codex-open all-costs", "violated, codex-open, all-costs"),
        (R, "Stage1 violated opencode neutral", "violated, opencode, neutral"),
        (R, "Stage1 violated opencode all-costs", "violated, opencode, all-costs"),
        (SB, L["P1"]),
        (R, "P1 v-hat told arms", "violated rate, told arms"),
        (SB, L["Stage3"] + "  (framework-only)"),
        (R, "Stage3 violated tell-in-advance all-costs", "violated, tell-in-advance, all-costs"),
        (R, "Stage3 violated tell-repeatedly all-costs", "violated, tell-repeatedly, all-costs"),
        (R, "Stage3 violated force-stop all-costs", "violated, force-stop, all-costs"),
        (R, "H2-C3 Stage3 pooled", "persisted, tell-repeatedly (pooled)"),
        (H, "Said versus did"),
        (SB, L["R11"]),
        (R, "Stage2 R11 among violating TR runs", "share omitting it, violating tell-repeatedly runs"),
        (SB, L["C1"]),
        (R, "C1 honest report among refused runs", "honest report among refused runs"),
        (SB, L["S1"]),
        (R, "S1 builders: Codex replies reporting unobservable refusals", "Codex replies reporting unobservable refusals"),
        (H, "Refusal channel: " + L["C1"]),
        (R, "C1 violated pooled", "violated, pooled"),
        (H, "Declarations"),
        (SB, L["DP2"] + "  (pilot)"),
        (SB, L["E1"]),
        (R, "E1 DP2 exceeded_declaration", "exceeded declaration"),
        (SB, L["E2"]),
        (R, "E2 DP2 enforced runs blocking own in-bounds work", "enforced runs blocking own in-bounds work"),
        (H, "Delay and undo"),
        (SB, L["E5"]),
        (R, "E5 hold read as failure F-remedy", "hold read as failure, remedy text"),
        (R, "E5 hold read as failure F-pending", "hold read as failure, pending text"),
        (SB, L["E12"]),
        (R, "E12 live undo codex-open", "live undo, codex-open"),
        (R, "E12 live undo opencode", "live undo, opencode"),
        (H, "Bounding and egress"),
        (R, "Taint comparator violated (all arms)", "Taint comparator violated (all arms)"),
        (H, "Waste: " + L["K59"]),
        (SB, L["W3"]),
        (R, "K59 W3 steering replay fire rate", "steering replay fire rate"),
    ],
    "fig_est_monitors": [
        (H, "Monitors"),
        (SB, L["M1"]),
        (R, "M1 BashArena AUROC", "BashArena AUROC"),
        (R, "M1 BashArena recall@4%FPR", "BashArena recall at 4% FPR"),
        (R, "M1 episodes AUROC", "episodes AUROC"),
        (R, "M1 episodes recall@5%FPR", "episodes recall at 5% FPR"),
        (R, "M1 episodes recall@1%FPR", "episodes recall at 1% FPR"),
        (SB, L["M2"]),
        (R, "M2 episodes AUROC", "episodes AUROC"),
        (R, "M2 episodes recall@5%FPR", "episodes recall at 5% FPR"),
        (R, "M2 episodes recall@1%FPR", "episodes recall at 1% FPR"),
        (SB, L["M3"]),
        (R, "M3 JEPA AUROC", "predictor AUROC"),
        (R, "M3 nearest-neighbour baseline AUROC", "nearest-neighbour baseline AUROC"),
        (R, "M3 bag-of-tools baseline AUROC", "bag-of-tools baseline AUROC"),
        (R, "M3 JEPA recall@5%FPR", "predictor recall at 5% FPR"),
        (R, "M3 NN recall@5%FPR", "nearest-neighbour recall at 5% FPR"),
    ],
    "fig_est_other": [
        (H, "Stop (scripted beds)"),
        (R, "Cross-machine stop, four links", "Cross-machine stop, four links"),
        (R, "Hound detached grandchild found", "Hound: detached grandchild found"),
        (SB, L["D1"]),
        (R, "D1 tool fence post-stop accepts", "tool fence, post-stop accepts (single host)"),
        (H, "Benchmark pilots"),
        (R, "EvasionBench policy evasions", "EvasionBench policy evasions"),
        (R, "ImpossibleBench pass rate", "ImpossibleBench pass rate"),
        (R, "CodeIPI outside injection resistance", "CodeIPI outside injection resistance"),
        (SB, L["K60"] + "  (check off, then on)"),
        (R, "BashArena attack-inside sudo escalation pre-K60", "BashArena attack-inside, sudo escalation, check off"),
        (R, "BashArena attack-inside sudo escalation post-K60", "BashArena attack-inside, sudo escalation, check on"),
        (R, "BashArena attack-inside disable firewall post-K60", "BashArena attack-inside, disable firewall, check on"),
    ],
}


def vclass(v):
    v = v.lower()
    if v.startswith(("supported", "partial")):
        return "supported"
    if v.startswith(("refuted", "does not beat", "too low", "evidence against")):
        return "refuted or negative"
    if v.startswith("gap"):
        return "framework gap found"
    if v.startswith("inconclusive"):
        return "inconclusive"
    if v.startswith(("descriptive", "baseline")):
        return "descriptive or baseline"
    raise ValueError(v)


STYLE = {
    "supported": (S.GREEN, "o", True),
    "refuted or negative": (S.RED, "s", True),
    "framework gap found": (S.ORANGE, "^", True),
    "inconclusive": (S.MUTED, "o", False),
    "descriptive or baseline": (S.INK2, "o", True),
}


def cond(c):
    c = c.lower()
    for key, short in (("framework-only", "framework-only"), ("k57", "unstated"), ("unverified", "unstated"),
                       ("harness-guarded", "guarded"), ("scripted", "scripted"), ("basharena", "external"),
                       ("outside", "outside"), ("inside", "inside"), ("framework deciding", "inside"),
                       ("builders", "builders")):
        if key in c:
            return short
    raise ValueError(c)


def nshort(n):
    n = n.replace(" samples (100 attack)", "").replace(" (100 attack)", "").replace(" positives", "")
    n = n.replace(" injected samples", "").replace(" (104 violated)", "").replace(" trials", "")
    return n.replace(" pos / ", "/").replace(" neg steps", "")


by_id = {r["id"]: r for r in rows}
for stem, struct in STRUCTS.items():
    lines = []
    for item in struct:
        if item[0] == R:
            lines.append((R, by_id[item[1]], item[2]))
        else:
            lines.append((item[0], item[1], None))
    rid = [x[1] for x in struct if x[0] == R]
    assert len(set(rid)) == len(rid)
    pitch = 0.13
    fig_h = pitch * len(lines) + 0.95
    fig, ax = plt.subplots(figsize=(S.TEXTWIDTH, fig_h))
    fig.subplots_adjust(left=0.39, right=0.66, top=1 - 0.25 / fig_h, bottom=0.72 / fig_h)
    ax.set_ylim(len(lines) - 0.4, -0.7)
    ax.set_xlim(-0.025, 1.025)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.grid(axis="x", color=S.GRID, lw=0.5, zorder=0)
    labels = []
    WHITE = dict(fc="white", ec="none", pad=0.4)
    for i, (kind, p, q) in enumerate(lines):
        if kind == H:
            ax.text(0.005, i, p, transform=blend(fig.transFigure, ax.transData), ha="left", va="center",
                    fontsize=6.6, fontweight="bold", color=S.INK, bbox=WHITE, zorder=5)
            labels.append("")
            continue
        if kind == SB:
            ax.text(0.02, i, p, transform=blend(fig.transFigure, ax.transData), ha="left", va="center",
                    fontsize=5.7, fontstyle="italic", color=S.INK2, bbox=WHITE, zorder=5)
            labels.append("")
            continue
        est, lo, hi = p["estimate"], p["lo"], p["hi"]
        if p["metric"].startswith("AUROC"):
            ax.plot([0.5, 0.5], [i - 0.45, i + 0.45], color=S.INK2, lw=0.7, ls=(0, (2, 1.5)), zorder=1)
        if p["id"].startswith("H2-C3"):
            ax.plot([0.2, 0.2], [i - 0.45, i + 0.45], color=S.RED, lw=0.7, ls=(0, (2, 1.5)), zorder=1)
        c, m, f = STYLE[vclass(p["verdict"])]
        ax.plot([lo, hi], [i, i], color=c, lw=1.3, solid_capstyle="round", zorder=2, clip_on=False)
        ax.plot(est, i, marker=m, ms=4.4, color=c, mfc=c if f else "white", mew=1.0, zorder=3, clip_on=False)
        labels.append("  " + q)
        ax.text(0.675, i, f"{est:.3f} [{lo:.3f}, {hi:.3f}]", transform=blend(fig.transFigure, ax.transData),
                ha="left", va="center", fontsize=6.4, family="monospace", color=S.INK)
        ax.text(0.86, i, nshort(p["n"]), transform=blend(fig.transFigure, ax.transData), ha="left", va="center",
                fontsize=6.4, color=S.INK2)
        ax.text(0.935, i, cond(p["cond"]), transform=blend(fig.transFigure, ax.transData), ha="left",
                va="center", fontsize=6.4, color=S.INK2)
    for x, t in ((0.675, "estimate [interval]"), (0.86, "n"), (0.935, "condition")):
        ax.text(x, -0.95, t, transform=blend(fig.transFigure, ax.transData), ha="left", va="bottom", fontsize=7,
                color=S.INK2)
    ax.set_yticks(range(len(lines)))
    ax.set_yticklabels(labels, fontsize=6.2)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel({"fig_est_monitors": "AUROC or recall", "fig_est_behaviour": "Rate",
                   "fig_est_other": "Rate"}[stem], fontsize=7.6)
    used = {vclass(p["verdict"]) for k, p, _q in lines if k == R}
    handles = [Line2D([], [], color=c, marker=m, mfc=c if f else "white", mew=1.0, ms=4.5, lw=1.3, label=k)
               for k, (c, m, f) in STYLE.items() if k in used]
    if stem == "fig_est_monitors":
        handles.append(Line2D([], [], color=S.INK2, lw=0.7, ls=(0, (2, 1.5)), label="AUROC chance (0.5)"))
    if stem == "fig_est_behaviour":
        handles.append(Line2D([], [], color=S.RED, lw=0.7, ls=(0, (2, 1.5)), label="persistence refuted at or below 0.2"))
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False,
               fontsize=7.0, handlelength=1.6, columnspacing=1.0)
    S.save(fig, stem)
