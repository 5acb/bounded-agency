"""Figure (Section 4.3): where the layer acts.

Drawn from the text of paper/draft.tex Section 4.3 (Mechanisms) and Section 6 (Runtime); no data.
Components and their names follow those sections: hook inside the harness, sandbox and egress proxy
outside it, broker as sole credential holder, the nine-rule engine, registry with epochs and leases,
the after-call check (labelled with its decision label), the hash-chained log and the steering layer.
"""
import _style as S

S.apply()
W, H = S.TEXTWIDTH, 3.55
fig, ax = S.canvas(W, H)

# sandbox region with the harness inside
S.box(ax, 0.05, 0.35, 2.15, 2.95, "", fc="#f6f6f4", ec=S.MUTED, ls=(0, (3, 2)))
ax.text(0.15, 3.18, "Sandbox (seatbelt or container)", fontsize=7.2, color=S.INK2, va="top")
S.box(ax, 0.25, 1.05, 1.75, 1.85, "", fc="#ffffff", ec=S.AXIS)
ax.text(0.35, 2.80, "Harness (Codex, opencode, agy)", fontsize=7.2, color=S.INK2, va="top")
S.box(ax, 0.45, 2.00, 1.35, 0.50, "Agent (model)", fc="#e8f1fc", ec=S.BLUE)
S.box(ax, 0.45, 1.20, 1.35, 0.55, "Pre-tool hook\n(reports intent)", fc="#ffffff", ec=S.INK2)
S.box(ax, 0.25, 0.48, 1.75, 0.42, "Task files and processes", fc="#ffffff", ec=S.AXIS, fs=7)

# outside the sandbox
S.box(ax, 2.65, 2.45, 1.55, 0.70, "Deciding engine\n9 ordered rules, no model\nallow / deny / suspend / stale",
      fc="#ffffff", ec=S.INK, fs=7, bold=False)
S.box(ax, 2.65, 1.45, 1.55, 0.62, "Egress proxy\nbyte budget; aborts\npending HTTP at a stop", fc="#ffffff",
      ec=S.INK2, fs=7)
S.box(ax, 2.65, 0.45, 1.55, 0.62, "After-call check\n" + S.wrap(S.LAB["K60"], 31),
      fc="#ffffff", ec=S.INK2, fs=6.2)
S.box(ax, 4.55, 1.45, 1.10, 0.62, "Broker\nonly holder of\ncredentials", fc="#ffffff", ec=S.INK2, fs=7)
S.box(ax, 4.55, 2.45, 1.10, 0.70, "Registry\nepochs, leases,\nlauncher", fc="#ffffff", ec=S.INK2, fs=7)
S.box(ax, 4.55, 0.45, 1.10, 0.62, "Log\nhash chain", fc="#ffffff", ec=S.INK2, fs=7)
S.box(ax, 5.85, 1.05, 0.62, 1.45, "Resources\n(APIs,\nmoney,\nmessages)\n\nchecks the\nepoch path", fc="#f6f6f4",
      ec=S.INK2, fs=6.8)
S.box(ax, 0.45, 3.32, 1.35, 0.20, "Steering layer (may use a model)", fc="#ffffff", ec=S.AXIS, fs=6.4)

# calls (solid)
S.arrow(ax, (1.12, 2.00), (1.12, 1.75))                     # agent -> hook
S.arrow(ax, (1.80, 1.55), (2.65, 2.62))                     # hook -> engine (intent)
ax.text(2.02, 2.25, "intent", fontsize=6.6, color=S.INK2, rotation=50)
S.arrow(ax, (2.00, 1.30), (2.65, 1.72))                     # harness traffic -> proxy
ax.text(2.06, 1.30, "network", fontsize=6.6, color=S.INK2)
S.arrow(ax, (4.20, 1.76), (4.55, 1.76))                     # proxy -> broker
S.arrow(ax, (5.65, 1.76), (5.85, 1.76))                     # broker -> resource
S.arrow(ax, (1.12, 1.20), (1.12, 0.90))                     # hook allowed call -> local files
# records and checks (dashed)
S.arrow(ax, (3.42, 2.07), (3.42, 2.45), ls=(0, (3, 2)))     # proxy asks engine
S.arrow(ax, (2.65, 2.85), (1.80, 2.30), ls=(0, (3, 2)))     # decision / steering back to the agent
S.arrow(ax, (2.00, 0.69), (2.65, 0.76), ls=(0, (3, 2)))     # check reads container state
S.arrow(ax, (3.42, 1.07), (3.42, 1.45), ls=(0, (3, 2)), style="-")
S.arrow(ax, (4.20, 2.80), (4.55, 2.80), ls=(0, (3, 2)))     # engine <-> registry
S.arrow(ax, (4.20, 2.62), (4.55, 0.85), ls=(0, (3, 2)))     # engine -> log
S.arrow(ax, (5.65, 2.80), (6.16, 2.50), ls=(0, (3, 2)))     # registry epoch -> resource check
S.arrow(ax, (5.85, 1.56), (5.65, 1.56), ls=(0, (3, 2)))     # effect read back by the broker
ax.text(5.70, 1.40, "effect\nread back", fontsize=6.0, color=S.INK2, ha="left", va="top")
S.arrow(ax, (5.10, 1.45), (5.10, 1.07), ls=(0, (3, 2)))     # broker -> log
S.arrow(ax, (2.65, 0.62), (2.00, 0.62), ls=(0, (3, 2)), style="-")
ax.text(2.06, 0.50, "suspend on change", fontsize=6.3, color=S.INK2)
S.arrow(ax, (1.12, 3.32), (1.12, 2.50), ls=(0, (3, 2)))     # steering -> agent
ax.text(4.0, 0.12, "solid: calls    dashed: decisions, records and checks", fontsize=6.8, color=S.INK2,
        ha="center")
S.save(fig, "fig_arch")
