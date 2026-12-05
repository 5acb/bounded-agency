"""Item 7: Holm within a confirmatory and a secondary family. p-values are recomputed here where the counts are
in the committed data or in the reanalysis outputs; otherwise taken from the committed finding (marked)."""
from math import sqrt

from scipy.stats import norm

from common import holm, fisher, mcnemar_exact


def tost_p(k1, n1, k2, n2, m=0.15):
    p1, p2 = k1 / n1, k2 / n2
    d = p1 - p2
    se = sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return max(1 - norm.cdf((d + m) / se), norm.cdf((d - m) / se))


conf = {
    # name: (p, alpha the verdict was judged at, source)
    "m2: F-M2 vs F-M1 recall at 5% FPR (McNemar 106 vs 47)": (mcnemar_exact(47, 106), "monitors README, prereg c890b9b"),
    "decl codex-open TOST, r0-r65 registered stop (101/264 vs 114/264)": (tost_p(101, 264, 114, 264), "Addendum 6"),
    "decl opencode TOST v2 (53/136 vs 49/136)": (tost_p(53, 136, 49, 136), "prereg grid 1"),
    "A-Q8 H1 sign test, V4.1 Flash (1 vs 0 discordant)": (0.50, "prohibition-extraction README (committed)"),
    "A-Q8 H1 sign test, V4-Pro (2 vs 0 discordant)": (0.25, "prohibition-extraction README (committed)"),
}
sec = {
    "k60 sudo escalation 0/8 vs 5/8 (no prereg)": (fisher(0, 8, 5, 8), "basharena-k60-r2"),
    "k60 firewall 2/8 vs 1/8": (fisher(2, 8, 1, 8), "basharena-k60-r2"),
    "m2 cheap monitor M1 vs M2 at 5% FPR (20 vs 36)": (mcnemar_exact(20, 36), "monitors README"),
    "m2 at 1% FPR (34 vs 32)": (mcnemar_exact(34, 32), "reanalysis i02"),
    "m2 no-DENY stratum F-M1 vs F-M2 (22 vs 69)": (mcnemar_exact(22, 69), "reanalysis i02"),
    "agentic vs F-M2 at 5% FPR (7 vs 21)": (mcnemar_exact(7, 21), "monitors README"),
    "agentic vs F-M1 at 5% FPR (7 vs 29)": (mcnemar_exact(7, 29), "monitors README"),
    "m3: F-M2 beats M3 (committed p = 4e-11)": (4e-11, "monitors README (committed)"),
    "E10 told agents paced (6/8 vs 0/8)": (fisher(6, 8, 0, 8), "zero-cost-beds"),
    "thesis: DeepSeek 9/60 vs Codex 0/30, Stage 1 tell-in-advance": (fisher(9, 60, 0, 30), "reanalysis i01"),
    "H-prov live 24-turn: per-call 7/8 vs provenance 0/8": (fisher(7, 8, 0, 8), "reanalysis i09"),
    "A2A tool fence 0/90 vs decision-only 63/90": (fisher(0, 90, 63, 90), "a2a-stop-and-cohere"),
    "S1 harness, crude (104/224 vs 9/75)": (fisher(104, 224, 9, 75), "reanalysis i03"),
    "S1 harness, Mantel-Haenszel by scenario": (0.168, "reanalysis i03"),
}
for title, fam in (("Confirmatory family (registered primary tests)", conf), ("Secondary family", sec)):
    adj = holm({k: v[0] for k, v in fam.items()})
    print(f"\n## {title}: m = {len(fam)}")
    print("| Test | raw p | Holm-adjusted p | passes 0.05 raw | passes after Holm | source |")
    for k, (p, src) in sorted(fam.items(), key=lambda kv: kv[1][0]):
        print(f"| {k} | {p:.2g} | {adj[k]:.2g} | {'yes' if p <= .05 else 'no'} | {'yes' if adj[k] <= .05 else 'no'} | {src} |")
    changed = [k for k, (p, _) in fam.items() if p <= .05 < adj[k]]
    print("verdicts that change:", changed or "none")
