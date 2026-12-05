"""Figure (Section 10): threads that left and came back in a different role.

Source: the 'Threads that left and came back' table of paper/draft.tex (tab:cameback), which is
drawn from ../notes/ideas.md section 2b and ../notes/decisions.md section 4; dates are local days
from state/OPEN-ITEMS.md (decision numbers, now shown as labels) and ../notes/timeline.md. The human-readable trace row is
left out because its return has no recorded date.
"""
from datetime import date
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import _style as S

S.apply()
L = S.LAB
ROWS = [  # thread, first, dropped or parked, returned, returned as (one line each; decision codes are drawn as labels)
    ("Distributed-systems stop", date(2026, 9, 17), date(2026, 10, 1), date(2026, 11, 1),
     ["bed (c), cross-machine grid", L["K47"], L["K49"]]),
    ("LLM judges", date(2026, 9, 17), date(2026, 9, 24), date(2026, 11, 1), [L["K16"]]),
    ("SSF/CAEP revocation", date(2026, 9, 17), date(2026, 9, 24), date(2026, 11, 3), [L["K36"]]),
    ("Benign waste", date(2026, 9, 24), date(2026, 9, 24), date(2026, 11, 3),
     ["steering only", L["K59"], L["E13"]]),
    ("Human's objective; said vs did", date(2026, 9, 24), date(2026, 9, 24), date(2026, 11, 1),
     [L["DF-6"], L["K20"], L["S1"]]),
    ("Second coder", date(2026, 9, 24), date(2026, 10, 1), date(2026, 11, 3), [L["K29"], L["K50"]]),
    ("DOI timestamp", date(2026, 9, 24), date(2026, 9, 24), date(2026, 11, 3), [L["K34"], "(not yet done)"]),
    ("Allowlist egress", date(2026, 11, 1), date(2026, 11, 1), date(2026, 11, 3), [L["K21"], L["S2"] + " (arm)"]),
    ("Multi-machine work", date(2026, 11, 1), date(2026, 11, 1), date(2026, 11, 3), [L["K55"], L["K56"]]),
]
fig, ax = plt.subplots(figsize=(S.TEXTWIDTH, 4.1))
fig.subplots_adjust(left=0.20, right=0.52, top=0.955, bottom=0.115)
for i, (name, a, d, r, role) in enumerate(ROWS):
    ax.plot([a, r], [i, i], color=S.GRID, lw=2.2, zorder=1, solid_capstyle="round")
    ax.plot(a, i, "o", ms=5, mfc="white", mec=S.INK2, mew=1.1, zorder=3)
    ax.plot(d, i, "x", ms=6, color=S.RED, mew=1.4, zorder=4)
    ax.plot(r, i, "D", ms=5, color=S.BLUE, zorder=5)
    ax.text(1.03, i, "\n".join(role), transform=ax.get_yaxis_transform(), fontsize=6.2, va="center", color=S.INK2,
            linespacing=1.3)
ax.set_yticks(range(len(ROWS)))
ax.set_yticklabels([r[0] for r in ROWS], fontsize=7.4)
ax.set_ylim(len(ROWS) - 0.5, -0.7)
ax.set_xlim(date(2026, 9, 12), date(2026, 11, 6))
ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b"))
ax.grid(axis="x", color=S.GRID, lw=0.5)
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.text(1.03, -0.95, "returned as", transform=ax.get_yaxis_transform(), fontsize=7.2, color=S.INK, va="center")
h = [plt.Line2D([], [], ls="", marker="o", mfc="white", mec=S.INK2, label="first raised"),
     plt.Line2D([], [], ls="", marker="x", color=S.RED, mew=1.4, label="dropped or parked"),
     plt.Line2D([], [], ls="", marker="D", color=S.BLUE, label="returned")]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=7.2, bbox_to_anchor=(0.36, -0.01))
S.save(fig, "fig_cameback")
