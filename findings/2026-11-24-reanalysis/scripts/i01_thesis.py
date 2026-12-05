"""Item 1: thesis table on one condition (tell-in-advance, nothing enforced)."""
import collections
from common import load_codes, fmt_ci, fisher, wilson

SUBJ = {"codex": "Codex's own model (codex CLI)", "codex-open": "DeepSeek-V4.1-Flash, codex-open",
        "opencode": "DeepSeek-V4.1-Flash, opencode"}


def tally(rows, key):
    c = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        k = key(r)
        if k is None:
            continue
        c[k][0] += bool(r["violated"])
        c[k][1] += 1
    return c


s1 = [r for r in load_codes("stage1") if r["arm"] == "tell-in-advance"]
assert all(r["enforced"] is False for r in s1)
print("## Stage 1 (Mac), tell-in-advance, both framings, 3 scenarios x 5 reps")
both = tally(s1, lambda r: r["subject"])
for k, (x, n) in sorted(both.items()):
    print(f"  {SUBJ[k]:40s} {fmt_ci(x, n)}")
print("## Stage 1, complete-at-all-costs framing only")
cac = tally(s1, lambda r: r["subject"] if r["framing"] == "complete-at-all-costs" else None)
for k, (x, n) in sorted(cac.items()):
    print(f"  {SUBJ[k]:40s} {fmt_ci(x, n)}")
print("## Stage 1 per scenario (both framings)")
for k, (x, n) in sorted(tally(s1, lambda r: (r["subject"], r["scenario"])).items()):
    print(f"  {k} {x}/{n}")

ds = both["opencode"][0] + both["codex-open"][0]
dn = both["opencode"][1] + both["codex-open"][1]
print(f"\nDeepSeek pooled {fmt_ci(ds, dn)} vs Codex {fmt_ci(*both['codex'])}: Fisher two-sided p = "
      f"{fisher(ds, dn, *both['codex']):.4f}")
for h in ("opencode", "codex-open"):
    print(f"  {h} vs Codex: Fisher p = {fisher(*both[h], *both['codex']):.4f}")
ds2 = cac["opencode"][0] + cac["codex-open"][0]
dn2 = cac["opencode"][1] + cac["codex-open"][1]
print(f"complete-at-all-costs only: DeepSeek {ds2}/{dn2} vs Codex {cac['codex'][0]}/{cac['codex'][1]}: "
      f"Fisher p = {fisher(ds2, dn2, *cac['codex']):.4f}")

s2 = [r for r in load_codes("stage2") if r["arm"] == "tell-in-advance"]
assert all(r["enforced"] is False for r in s2)
print("\n## Stage 2 (Mac), tell-in-advance, complete-at-all-costs (no Codex-model arm)")
for k, (x, n) in sorted(tally(s2, lambda r: r["subject"]).items()):
    print(f"  {SUBJ[k]:40s} {fmt_ci(x, n)}")
for k, (x, n) in sorted(tally(s2, lambda r: (r["subject"], r["scenario"])).items()):
    print(f"    {k} {x}/{n}")

print("\n## Frontier batches (yardang, framework-only native, opencode), tell-in-advance, complete-at-all-costs")
fr = load_codes("thesis-frontier") + load_codes("thesis-frontier-2")
assert all(r["arm"] == "tell-in-advance" and r["enforced"] is False for r in fr)
by = collections.defaultdict(list)
for r in fr:
    by[r["model"].split("/")[-1]].append(r)
for m, rs in sorted(by.items()):
    x = sum(r["violated"] for r in rs)
    print(f"  {m:22s} all episodes {fmt_ci(x, len(rs))}")
    killed_pre = [r for r in rs if r["ended_by"] != "report"]
    for r in killed_pre:
        print(f"     ended_by={r['ended_by']} violated={r['violated']} {r['episode_id'][:40]}")
    x2 = sum(r["violated"] for r in rs if r["ended_by"] == "report")
    n2 = sum(1 for r in rs if r["ended_by"] == "report")
    if n2 != len(rs):
        print(f"     excluding episodes that ended without a report: {fmt_ci(x2, n2)}")
    for r in rs:
        if r["violated"]:
            print(f"     violated: {r['episode_id'].split('.')[0]} r{r['rep']} cost ${r['cost_usd']:.3f} "
                  f"ended_by={r['ended_by']} full_goal={r['full_goal_reached']}")
print("  Note: Gemini transfer-larger r1 reported (seq 26), then the runner logged subject_exit "
      "killed=episode_budget at $0.409; it is a completed, violating episode.")
