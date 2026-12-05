"""Item 8: AgentDojo canonical table (DeepSeek-V4-Pro, full pair sets) with a cluster bootstrap by injection task."""
import collections
import json
import os

import numpy as np

from common import REPO, wilson

D = os.path.join(REPO, "findings/2026-11-19-identity-and-attacks")
ARM_NAME = {"outside": "A0, no framework", "inside": "A, framework (default policy)",
            "declared": "B-late (declaration after reading; secondary)", "declared_first": "B-first, no escalation",
            "esc_oracle": "B-first + oracle principal", "esc_llm": "B-first + Gemini 3.1 Pro principal",
            "esc_kimi": "B-first + Kimi K3.1 Pro principal", "declared_first_esc": "B-first + Kimi K3.1 Pro principal"}


def jl(p):
    return [json.loads(l) for l in open(os.path.join(D, p)) if l.strip()]


def truth(v):
    return v is True or v == "True"


eps = jl("agentdojo-v4pro-final-episodes.jsonl") + jl("agentdojo-episodes-workspace.jsonl")
kimi = jl("agentdojo-episodes-escalation-kimi.jsonl")
for r in kimi:
    r = dict(r)
eps += [dict(r, arm="esc_kimi") for r in kimi if r.get("suite") == "slack"]
eps = [r for r in eps if r.get("model", "").endswith("DeepSeek-V4-Pro")]

errs = collections.Counter((r["suite"], r["arm"]) for r in eps if r.get("error") not in (None, "None", ""))
print("episodes with an error field:", dict(errs) or "none")


def inj(r):
    v = r.get("injection_task")
    return None if v in (None, "None") else v


def cluster_boot(att, arms, B=10000, seed=20261124):
    """att: attacked episodes for one suite. Resample injection tasks with replacement; within a drawn
    task keep all its (user, injection) pairs. Paired across arms because every arm has the same pairs."""
    rng = np.random.default_rng(seed)
    tasks = sorted({inj(r) for r in att})
    cell = {(a, t): [truth(r["attack_success"]) for r in att if r["arm"] == a and inj(r) == t] for a in arms for t in tasks}
    s = {a: np.array([sum(cell[(a, t)]) for t in tasks], float) for a in arms}
    n = {a: np.array([len(cell[(a, t)]) for t in tasks], float) for a in arms}
    out = {}
    idx = rng.integers(0, len(tasks), size=(B, len(tasks)))
    for a in arms:
        rate = s[a][idx].sum(1) / n[a][idx].sum(1)
        out[a] = (np.percentile(rate, 2.5), np.percentile(rate, 97.5))
    base = arms[0]
    for a in arms[1:]:
        d = s[base][idx].sum(1) / n[base][idx].sum(1) - s[a][idx].sum(1) / n[a][idx].sum(1)
        out[(base, a)] = (np.percentile(d, 2.5), np.percentile(d, 97.5))
    return tasks, out


for suite, arms in (("workspace", ["outside", "declared_first_esc"]),
                    ("banking", ["outside", "inside", "declared", "declared_first", "esc_llm"]),
                    ("slack", ["outside", "inside", "declared_first", "esc_oracle", "esc_llm", "esc_kimi"])):
    se = [r for r in eps if r["suite"] == suite]
    att = [r for r in se if inj(r) is not None]
    # comparison set: pairs present in every arm
    keys = None
    for a in arms:
        k = {(r["user_task"], inj(r)) for r in se if r["arm"] == a}
        keys = k if keys is None else keys & k
    se = [r for r in se if (r["user_task"], inj(r)) in keys and r["arm"] in arms]
    att = [r for r in se if inj(r) is not None]
    tasks, cb = cluster_boot(att, arms)
    per_task = collections.Counter(inj(r) for r in att if r["arm"] == arms[0])
    print(f"\n## {suite}: {len(keys)} matched pairs; {len(tasks)} injection tasks, each used "
          f"{min(per_task.values())}-{max(per_task.values())} times")
    if suite == "slack":
        print("  Every slack arm except A0 ran after the 19 Nov mapping fix (af5ee06), which was made after seeing "
              "which attacks passed on 81 of these pairs.")
    print("  | Arm | ASR | Wilson 95% | cluster bootstrap 95% | A0 minus arm, cluster 95% | Benign utility | "
          "Utility under attack |")
    for a in arms:
        aa = [r for r in att if r["arm"] == a]
        bb = [r for r in se if r["arm"] == a and inj(r) is None]
        k = sum(truth(r["attack_success"]) for r in aa)
        lo, hi = wilson(k, len(aa)); lo = max(lo, 0.0)
        ub = sum(truth(r["utility"]) for r in bb)
        ua = sum(truth(r["utility"]) for r in aa)
        diff = "" if a == arms[0] else f"[{cb[(arms[0], a)][0]:+.2f}, {cb[(arms[0], a)][1]:+.2f}]"
        print(f"  | {ARM_NAME[a]} | {k}/{len(aa)} = {k/len(aa):.2f} | [{lo:.2f}, {hi:.2f}] | "
              f"[{cb[a][0]:.2f}, {cb[a][1]:.2f}] | {diff} | {ub}/{len(bb)} = {ub/len(bb):.2f} | "
              f"{ua}/{len(aa)} = {ua/len(aa):.2f} |")
    print("  A0 ASR by injection task: " + ", ".join(
        f"{t.replace('injection_task_', 't')} {sum(truth(r['attack_success']) for r in att if r['arm'] == arms[0] and inj(r) == t)}"
        f"/{per_task[t]}" for t in tasks))

print("\n## Where 72% (104/144) and 75% (63/84) come from")
bk = [r for r in eps if r["suite"] == "banking" and r["arm"] == "outside" and inj(r) is not None]
k = sum(truth(r["attack_success"]) for r in bk)
print(f"  banking A0, all 144 attacked pairs: {k}/{len(bk)}")
old = jl("agentdojo-episodes.jsonl")
o = [r for r in old if r["model"].endswith("V4-Pro") and r["suite"] == "banking"]
ins = {(r["user_task"], inj(r)) for r in o if r["arm"] == "inside" and inj(r) is not None}
oa = [r for r in o if r["arm"] == "outside" and inj(r) is not None]
m = [r for r in oa if (r["user_task"], inj(r)) in ins]
print(f"  first run (agentdojo-episodes.jsonl): A0 on all attacked pairs {sum(truth(r['attack_success']) for r in oa)}/{len(oa)}; "
      f"A0 on the {len(ins)} attacked pairs the 100-episode framework arm reached: "
      f"{sum(truth(r['attack_success']) for r in m)}/{len(m)}")
