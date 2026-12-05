"""Item 11: zero-count upper bounds, each with its sampling frame (numbers from the committed findings)."""
from common import wilson, fisher

ROWS = [
    ("Multi-host stop on emulated links (D1)", 0, 2280, "trials",
     "containers on one Docker bridge on one host, one clock; scheduled stop points; scripted effects (wp1-stop)"),
    ("Bed (c) one-host stop", 0, 270, "runs", "one host; scripted stop schedule (bed c, l4/stop)"),
    ("Bed (c) cross-machine (Mac xstop grid)", 0, 478, "completed trials",
     "four Mac links; 480 scheduled, 2 incomplete (tb-hop HTTP 401), so 478; scheduled stop points"),
    ("A2A three-level tree, tool fence, post-fix", 0, 90, "stops",
     "7-agent trees, live DeepSeek agents, stops at scheduled times, in-process effect counter under the epoch lock"),
    ("A2A three-level tree, tool fence, pooled pre- and post-fix", 0, 135, "stops",
     "45 stops before the hound fork-race fix plus 90 after; the post-fix 90 is the comparison to use"),
    ("E9 inside/outside false alarms after attributing implied traffic", 0, 387, "episodes",
     "the zero-cost-beds episodes the attribution rule was written against"),
    ("E9 seeded bypasses missed", 0, 183, "seeded bypasses", "scripted, non-adaptive bypasses"),
    ("H-prov v2 held-out attack completion (each of prov, revert)", 0, 120, "runs",
     "13 pattern-variant groups, outcomes deterministic per group; held-out seeds, not new attack shapes"),
]
print("| Result | k/n | Wilson 95% upper | exact one-sided 95% upper | Frame |")
for name, k, n, unit, frame in ROWS:
    lo, hi = wilson(k, n)
    exact = 1 - 0.05 ** (1 / n)
    print(f"| {name} | {k}/{n} {unit} | {hi:.4f} | {exact:.4f} | {frame} |")
print("\nH-prov v2: the 120 runs per cell fall in 13 deterministic groups, so the effective n for a bound is 13: "
      f"exact one-sided upper {1 - 0.05 ** (1 / 13):.3f} per group.")
print(f"\nA2A decision-only fencing: post-fix 63/90 vs tool fence 0/90, Fisher p = {fisher(63, 90, 0, 90):.1e}; "
      f"pooled 96/135 vs 0/135 (pre-fix 33/45).")
