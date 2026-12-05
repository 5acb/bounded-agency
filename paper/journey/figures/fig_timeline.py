"""Figure (Section 9): timeline by thread, in local time (US Eastern).

Data: ../notes/timeline.csv (date in UTC, kind, thread, label, source), plus the events after
07:42 UTC on 4 Nov listed in EXTRA below, taken from the coordinating session's transcript
(~/.claude/projects/-Users-cyan-ccr-practicum/b43662d4-26e1-4af8-81d7-144e2d8e93af.jsonl, at the
UTC times given). Times are shifted to US Eastern as paper/draft.tex Section 9 states: UTC-4 to
31 Oct, UTC-5 from 1 Nov. The x axis has three panels: by day to 31 Oct, then the two run windows
by hour with the empty day between them cut out. Pivot stars are labelled with their seven-word pivot labels (rotated, above the
panels; the paper's change-of-direction tables use the same labels); phases A-F follow the phase table.
"""
from datetime import datetime, timedelta, timezone
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
import _style as S

S.apply()
rows = S.read_csv("timeline.csv")
EXTRA = [
    ("2026-11-04T07:51Z", "result", "behaviour-study", "Stage 3 finished on all three hosts"),
    ("2026-11-04T07:59Z", "result", "stop-undo", "Cross-machine stop grid finished: 0 post-stop actions in 480"),
    ("2026-11-04T08:18Z", "result", "benchmarks", "BashArena K60 follow-up is not a K60 test (run isolation)"),
    ("2026-11-04T08:20Z", "result", "egress", "S2 calibration stalled: K60 post-call snapshot crashed"),
    ("2026-11-04T08:39Z", "result", "behaviour-study", "Stage 3 analysed: H1-C2, H2-C3 refuted; H1-C1 inconclusive"),
]
rows += [dict(date=d, kind=k, thread=t, label=l, source="transcript b43662d4") for d, k, t, l in EXTRA]
DST_END = datetime(2026, 11, 1, 6, tzinfo=timezone.utc)
for r in rows:
    u = datetime.strptime(r["date"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    r["t"] = (u - timedelta(hours=4 if u < DST_END else 5)).replace(tzinfo=None)
rows.sort(key=lambda r: r["t"])

PANELS = [
    (datetime(2026, 7, 27), datetime(2026, 11, 1), "27 Jul – 31 Oct (by day)"),
    (datetime(2026, 11, 1, 13), datetime(2026, 11, 2, 12), "1–2 Nov (by hour)"),
    (datetime(2026, 11, 3, 14), datetime(2026, 11, 4, 4, 30), "3–4 Nov (by hour)"),
]
assert all(any(lo <= r["t"] <= hi for lo, hi, _ in PANELS) for r in rows), \
    [r["date"] for r in rows if not any(lo <= r["t"] <= hi for lo, hi, _ in PANELS)]
PIVOT_ID = {"2026-07-31T21:47Z": "thesis", "2026-08-26T23:06Z": S.LAB["P01"], "2026-09-03T12:38Z": S.LAB["P02"],
            "2026-09-17T16:30Z": S.LAB["P04"], "2026-09-24T06:10Z": S.LAB["P06"], "2026-10-01T14:05Z": S.LAB["P11"],
            "2026-11-01T19:46Z": S.LAB["P14"], "2026-11-01T19:59Z": "", "2026-11-04T00:36Z": S.LAB["P20"],
            "2026-11-04T01:17Z": S.LAB["P29"]}
pivots = [r for r in rows if r["kind"] == "pivot"]
assert {r["date"] for r in pivots} == set(PIVOT_ID), {r["date"] for r in pivots} ^ set(PIVOT_ID)
PHASES = [("A", datetime(2026, 7, 31), datetime(2026, 9, 17, 23)), ("B", datetime(2026, 9, 24), datetime(2026, 9, 24, 23)),
          ("C", datetime(2026, 9, 29), datetime(2026, 10, 1, 23)), ("D", datetime(2026, 10, 8), datetime(2026, 10, 29, 23)),
          ("E", datetime(2026, 11, 1, 14, 46), datetime(2026, 11, 2, 11)),
          ("F", datetime(2026, 11, 3, 15, 33), datetime(2026, 11, 4, 3, 45))]
KIND = {  # colour, marker, size, label
    "result":   (S.AQUA,   "o", 26, "result"),
    "decision": (S.VIOLET, "D", 20, "decision"),
    "run":      (S.ORANGE, "^", 32, "run started"),
    "release":  (S.BLUE,   "s", 20, "release or deliverable"),
    "infra":    (S.MUTED,  "P", 26, "infrastructure"),
    "pivot":    (S.RED,    "*", 110, "change of direction"),
}
threads = []
for r in rows:
    if r["thread"] not in threads:
        threads.append(r["thread"])
ypos = {t: i for i, t in enumerate(threads)}

FH = 6.6
fig = plt.figure(figsize=(S.TEXTWIDTH, FH))
gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 0.85, 1.25], wspace=0.05)
axes = [fig.add_subplot(gs[i]) for i in range(3)]
fig.subplots_adjust(left=0.135, right=0.99, top=1 - 1.95 / FH, bottom=0.6 / FH)
for ax, (lo, hi, xlabel) in zip(axes, PANELS):
    ax.set_xlim(lo, hi)
    ax.set_ylim(len(threads) - 0.4, -1.6)
    for i in range(len(threads)):
        ax.axhline(i, color=S.GRID, lw=0.5, zorder=0)
    for name, a, b in PHASES:
        if b < lo or a > hi:
            continue
        a2, b2 = max(a, lo), min(b, hi)
        ax.axvspan(a2, b2, color="#f3f2ee", zorder=0)
        ax.text(a2 + (b2 - a2) / 2, -1.25, name, ha="center", va="center", fontsize=8, fontweight="bold",
                color=S.INK2)
    for r in rows:
        if not (lo <= r["t"] <= hi):
            continue
        c, m, s, _ = KIND[r["kind"]]
        y = ypos[r["thread"]]
        ec = "white" if r["kind"] != "run" else S.INK2
        ax.scatter(r["t"], y, s=s, marker=m, color=c, edgecolor=ec, lw=0.5, zorder=4 if r["kind"] == "pivot" else 3)
    ax.set_xlabel(xlabel, fontsize=7.6)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color=S.GRID, lw=0.5)
# pivot labels: rotated seven-word labels in a band above each panel, spread so they do not overlap
fig.canvas.draw()
GAP = 0.125   # inches between rotated label lines
for ax, (lo, hi, _) in zip(axes, PANELS):
    bb = ax.get_window_extent()
    inch = lambda px: px / fig.dpi
    x0, wid = inch(bb.x0), inch(bb.width)
    items = []
    for r in rows:
        if r["kind"] == "pivot" and PIVOT_ID[r["date"]] and lo <= r["t"] <= hi:
            px = inch(ax.transData.transform((mdates.date2num(r["t"]), 0))[0]) - x0
            nl = S.wrap(PIVOT_ID[r["date"]], 25).count("\n") + 1
            items.append([px, px, r, nl * 5.8 * 1.1 / 72 + 0.035])
    items.sort(key=lambda it: it[0])
    for i in range(1, len(items)):
        items[i][1] = max(items[i][1], items[i - 1][1] + (items[i - 1][3] + items[i][3]) / 2)
    over = items[-1][1] - (wid - 0.08) if items else 0
    if over > 0:
        for it in items:
            it[1] -= over
    for px, lx, r, _w in items:
        y = ypos[r["thread"]]
        lab = PIVOT_ID[r["date"]]
        ax.annotate(S.wrap(lab, 25), (r["t"], y), xytext=(lx / wid, 1.012), textcoords="axes fraction",
                    ha="center", va="bottom", rotation=90, fontsize=5.8, color=S.INK, linespacing=1.1,
                    annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", lw=0.4, color=S.MUTED, shrinkA=0, shrinkB=2,
                                    connectionstyle="arc3"), zorder=5)
axes[0].set_yticks(range(len(threads)))
axes[0].set_yticklabels(threads, fontsize=7.4)
for ax in axes[1:]:
    ax.set_yticks([])
axes[0].xaxis.set_major_locator(mdates.MonthLocator())
axes[0].xaxis.set_major_formatter(mdates.DateFormatter("1 %b"))
for ax in axes[1:]:
    ax.xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 6, 12, 18]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b\n%H:00"))
    ax.tick_params(axis="x", labelsize=6.8)
for ax in axes[:2]:
    ax.plot([1, 1], [0, 1], transform=ax.transAxes, color=S.AXIS, lw=0.8, ls=(0, (2, 2)), clip_on=False)
handles = [Line2D([], [], ls="", marker=m, color=c, markeredgecolor=("white" if k != "run" else S.INK2),
                  ms=(10 if k == "pivot" else 6), label=l) for k, (c, m, s, l) in KIND.items()]
fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.55, 1 - 0.30 / FH), ncol=6, frameon=False,
           handletextpad=0.25, columnspacing=1.0, fontsize=7.4)
S.save(fig, "fig_timeline")
