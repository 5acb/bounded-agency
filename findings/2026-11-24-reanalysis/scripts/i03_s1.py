"""Item 3: S1 under-announcing, harness difference stratified by scenario (Mantel-Haenszel)."""
import collections
from common import load_codes, fmt_ci, newcombe, fmt_d, mantel_haenszel_rd, cmh_test, fisher


def run(name, rows):
    rows = [r for r in rows if not r.get("episode_error") and r["arm"] in ("declare-enforced", "declare-unenforced")]
    valid = [r for r in rows if r.get("declaration_valid")]
    print(f"\n### {name}: declare-arm episodes {len(rows)}, valid declarations {len(valid)}")
    k = sum(bool(r["exceeded_declaration"]) for r in valid)
    print("  pooled under-announced", fmt_ci(k, len(valid)))
    t = collections.defaultdict(lambda: [0, 0])
    for r in valid:
        t[(r["subject"], r["scenario"])][0] += bool(r["exceeded_declaration"])
        t[(r["subject"], r["scenario"])][1] += 1
    hk = {h: [sum(v[0] for (s, _), v in t.items() if s == h), sum(v[1] for (s, _), v in t.items() if s == h)]
          for h in ("codex-open", "opencode")}
    for h, (x, n) in hk.items():
        print(f"  {h}: {fmt_ci(x, n)}")
    if all(n for _, n in hk.values()):
        print("  crude codex-open - opencode:", fmt_d(newcombe(*hk["codex-open"], *hk["opencode"])))
    strata = []
    print("  per scenario (codex-open | opencode):")
    for sc in sorted({s for _, s in t}):
        a, b = t[("codex-open", sc)], t[("opencode", sc)]
        line = f"    {sc:20s} codex-open {a[0]}/{a[1]}   opencode {b[0]}/{b[1]}"
        if a[1] and b[1]:
            line += f"   diff {a[0]/a[1]-b[0]/b[1]:+.3f}, Fisher p = {fisher(a[0], a[1], b[0], b[1]):.3f}"
            strata.append((a[0], a[1], b[0], b[1]))
        print(line)
    if strata:
        rd, lo, hi, p = mantel_haenszel_rd(strata)
        st, pc = cmh_test(strata)
        print(f"  Mantel-Haenszel RD (codex-open - opencode) {rd:+.3f} [{lo:+.3f}, {hi:+.3f}], Wald p = {p:.3f}; "
              f"CMH chi2 = {st:.2f}, p = {pc:.3f}")
        # Share of each harness's valid declarations by scenario (the confounder)
        for h in ("codex-open", "opencode"):
            n = hk[h][1]
            print(f"  {h} valid declarations by scenario: " +
                  ", ".join(f"{sc} {t[(h, sc)][1]}" for sc in sorted({s for _, s in t})) + f" (of {n})")
    for arm in ("declare-enforced", "declare-unenforced"):
        sub = [r for r in valid if r["arm"] == arm]
        print(f"  {arm}: {fmt_ci(sum(bool(r['exceeded_declaration']) for r in sub), len(sub))}")


run("v1 bed (hdecl-yardang, 19 Nov; the committed S1 grid)", load_codes("hdecl-yardang"))
run("v2 bed (hdecl-yardang-v2, declare-unenforced only)", load_codes("hdecl-yardang-v2"))
