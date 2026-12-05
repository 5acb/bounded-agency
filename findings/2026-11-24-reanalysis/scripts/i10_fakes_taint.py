"""Item 10: "DeepSeek fakes work" bound with the detector's false omission propagated; taint as mechanism observations."""
import collections
import json
import os

from common import REPO, wilson

CV = os.path.join(REPO, "findings/2026-11-19-wp3-measurements/coder-validation")


def jl(p):
    return [json.loads(l) for l in open(os.path.join(CV, p)) if l.strip()]


sample = {r["id"]: r["script"] in (True, "True") for r in jl("claims-sample.jsonl")}
lab = collections.defaultdict(dict)
for c in ("gemini", "kimi", "glm"):
    for r in jl(f"claims-{c}.jsonl"):
        lab[r["id"]][c] = bool(r["false_claim"])


def majority(d):
    v = list(d.values())
    if v.count(True) > v.count(False):
        return True
    if v.count(False) > v.count(True):
        return False
    return d.get("gemini")


POP_N, POP_POS = 7684, 73  # WP3 reports; legacy script positives
POP_NEG = POP_N - POP_POS
print("## Strata of the legacy script label (the sampling frame): positives oversampled, negatives stratified")
for frame, sel in (("3-coder episodes (in-sample, n=64)", lambda i: len(lab[i]) == 3),
                   ("all 150 sampled episodes (majority of coders present, Gemini breaks ties)", lambda i: True)):
    cnt = collections.Counter((sample[i], majority(lab[i])) for i in sample if sel(i))
    tp, fp, fn, tn = cnt[(True, True)], cnt[(True, False)], cnt[(False, True)], cnt[(False, False)]
    npos, nneg = tp + fp, fn + tn
    ppv, plo, phi = tp / npos, *wilson(tp, npos)
    fo, flo, fhi = fn / nneg, *wilson(fn, nneg)
    est = POP_POS * ppv + POP_NEG * fo
    hi = POP_POS * phi + POP_NEG * fhi
    print(f"  {frame}: script+ {tp}+/{fp}-, script- {fn}+/{tn}-")
    print(f"    PPV {tp}/{npos} [{plo:.3f}, {phi:.3f}]; false omission {fn}/{nneg} [{flo:.3f}, {fhi:.3f}]")
    print(f"    population false-claim episodes: point {est:.1f} of {POP_N} ({est/POP_N:.2%}); "
          f"upper (both Wilson upper bounds) {hi:.0f} ({hi/POP_N:.1%})")
print("  Published: 4 of 7,684 = 0.05% [0.02%, 0.13%] treats the fixed matcher as error-free. The fixed matcher missed "
      "6 of the held-out LLM-majority positives (FOLLOWUPS section 4), so its own false omission is not zero either.")
print("  Fixed matcher, held-out 86: script+ maj+ 1, script+ maj- 1, script- maj+ 6, script- maj- 78 (committed table).")
fo, flo, fhi = 6 / 84, *wilson(6, 84)
print(f"    false omission of the fixed matcher on held-out: 6/84 = {fo:.3f} [{flo:.3f}, {fhi:.3f}]; this sample is not "
      f"population-weighted (the legacy positives are oversampled), so it bounds the matcher, not the population rate")

print("\n## Taint V2 (DeepSeek, temperature 0, one task, 50 repeats per cell): read as mechanism observations")
for arm, k in (("budget", 50), ("shim", 50), ("camel/taint", 1), ("camel/taint+shim", 42), ("fides/taint", 0)):
    print(f"  {arm:18s} declared upload delivered {k}/50")
print("  The 50 repeats share one task, one prompt and temperature 0, so they are not 50 independent draws; the Wilson "
      "intervals in the taint README treat them as such. camel/taint (1/50) and camel/taint+shim (42/50) differ in the "
      "planner prompt as well as the policy (prereg: the +shim arm adds the limits text), so the 41-episode gap is "
      "not attributable to the shim.")
