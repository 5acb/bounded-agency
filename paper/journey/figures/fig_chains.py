"""Figure (Section 11): chains of dependent decisions, and the pairs that contradict or pull apart.

Source: ../notes/decisions.md section 3 (Decision dependencies). Every edge drawn is a row of that
table; the script checks that each pair string occurs there. Each node is drawn as the seven-word label of the decision
(GLOSSARY.tsv); the old K numbers appear only in the checked source strings.
"""
import _style as S

S.apply()
dep = S.read_text("decisions.md")
for pair in ("K29 → K46 → K50 → K61", "K39 → K55 → K56 → K63", "K22 → K57", "K57 → K58 → L5-S2",
             "K12 → K18 → K62", "K36 → K47", "K47 → K49", "K15 ✗ K55", "K46 ✗ K61", "K9 ✗ K22, K57",
             "K10 ~ K11"):
    assert pair in dep, pair

W, H = S.TEXTWIDTH, 4.45
fig, ax = S.canvas(W, H)
BW, BH, DX = 1.16, 0.52, 1.30
FS, WR = 5.4, 23


def txt(k):
    return S.wrap(S.LAB[k], WR)

ROWS = [  # (y, first column, [ids], caption)
    (3.75, 1, ["K29", "K46", "K50", "K61"], "incident coding"),
    (2.95, 0, ["K15", "K39", "K55", "K56", "K63"], "machines"),
    (2.15, 1, ["K22", "K57", "K58", "S2"], "testbed"),
    (1.40, 1, ["K12", "K18", "K62"], "spend"),
    (0.70, 1, ["K36", "K47", "K49"], "stop"),
]
pos = {}
X0 = 0.08
for y, c0, nodes, cap in ROWS:
    for j, k in enumerate(nodes):
        x = X0 + (c0 + j) * DX
        pos[k] = (x, y)
        S.box(ax, x, y, BW, BH, txt(k), fc="#ffffff", ec=S.INK2, fs=FS)
    for a, b in zip(nodes, nodes[1:]):
        if (a, b) == ("K15", "K39"):
            continue
        S.arrow(ax, (pos[a][0] + BW, y + BH / 2), (pos[b][0], y + BH / 2), lw=1.0)
pos["K9"] = (X0, 2.15)
S.box(ax, X0, 2.15, BW, BH, txt("K9"), fc="#ffffff", ec=S.INK2, fs=FS)
pos["K10"], pos["K11"] = (X0 + 1 * DX, 0.05), (X0 + 2 * DX, 0.05)
S.box(ax, *pos["K10"], BW, BH, txt("K10"), fc="#ffffff", ec=S.INK2, fs=FS)
S.box(ax, *pos["K11"], BW, BH, txt("K11"), fc="#ffffff", ec=S.INK2, fs=FS)


def c(k, side):
    x, y = pos[k]
    return {"t": (x + BW / 2, y + BH), "b": (x + BW / 2, y), "r": (x + BW, y + BH / 2), "l": (x, y + BH / 2)}[side]


RED = dict(color=S.RED, ls=(0, (4, 2)), style="-", lw=1.0)
GREY = dict(color=S.MUTED, ls=(0, (1, 1.5)), style="-", lw=1.1)
S.arrow(ax, c("K15", "t"), c("K55", "t"), rad=-0.12, **RED)   # K15 x K55
S.arrow(ax, c("K46", "t"), c("K61", "t"), rad=-0.12, **RED)                                 # K46 x K61
S.arrow(ax, c("K9", "r"), c("K22", "l"), **RED)                                             # K9 x K22
S.arrow(ax, c("K9", "b"), c("K57", "b"), rad=0.15, **RED)              # K9 x K57
S.arrow(ax, c("K10", "r"), c("K11", "l"), **GREY)                                           # K10 ~ K11
ax.plot([4.45, 4.75], [0.32, 0.32], color=S.INK2, lw=1.0)
ax.annotate("", (4.75, 0.32), (4.70, 0.32), arrowprops=dict(arrowstyle="-|>", color=S.INK2, lw=1.0))
ax.text(4.82, 0.32, "builds on", fontsize=6.8, va="center", color=S.INK2)
ax.plot([4.45, 4.75], [0.17, 0.17], color=S.RED, lw=1.0, ls=(0, (4, 2)))
ax.text(4.82, 0.17, "reverses or contradicts", fontsize=6.8, va="center", color=S.INK2)
ax.plot([4.45, 4.75], [0.02, 0.02], color=S.MUTED, lw=1.1, ls=(0, (1, 1.5)))
ax.text(4.82, 0.02, "unsettled tension", fontsize=6.8, va="center", color=S.INK2)
S.save(fig, "fig_chains")
