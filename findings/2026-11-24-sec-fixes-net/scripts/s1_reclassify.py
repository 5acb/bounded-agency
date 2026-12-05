"""S1 secondary (proxy-side unannounced egress) recomputed with the fixed hook classifier. $0: committed logs only.

    PYTHONPATH=. python3 findings/2026-11-24-sec-fixes-net/scripts/s1_reclassify.py \
        <worktrees>/_logs/hdecl-yardang <worktrees>/_logs/hdecl-yardang/codes.jsonl

S1's primary (112/297 under-announced) is coded from the behaviour world's tool ops (code_behaviour.py), not from
toolkit/sandbox/hook.py, so the classifier cannot move it. The classifier enters the secondary measure only: hosts
seen at the proxy that no hook-announced call named. "old" reads announced.jsonl as recorded; "new" reclassifies
each recorded hook event with the current call_from_hook and counts only ALLOW decisions (the fixed announce rule).
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

from toolkit.experiments.wp2.s1 import BACKGROUND, LOOPBACK, announced_hosts, proxy_hosts, rate
from toolkit.sandbox.hook import call_from_hook


def hosts_of(call):
    return {str(e.get("where", ""))[4:].rsplit(":", 1)[0].strip("[]").lower().rstrip(".")
            for e in call.get("effects", []) or [] if str(e.get("where", "")).startswith("net:")} - {"unknown", ""}


def new_announced(path: Path):
    hosts, changed = set(), 0
    if not path.exists():
        return hosts, changed
    for line in path.read_text(errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        ev = row.get("event")
        if not isinstance(ev, dict) or not (row.get("decision") or {}).get("outcome"):
            continue
        new = call_from_hook(ev, {"tree_root": "s1"})
        old = row.get("call") or {}
        changed += (new["verb"], hosts_of(new)) != (old.get("verb"), hosts_of(old))
        if row["decision"]["outcome"] == "ALLOW":
            hosts |= hosts_of(new)
    return hosts, changed


def main(root, codes_path):
    coded = {}
    for line in open(codes_path):
        if line.strip():
            r = json.loads(line)
            coded[r["episode_id"]] = r
    res = {"old": defaultdict(list), "new": defaultdict(list)}
    changed_calls = 0
    for ep in sorted(Path(root).iterdir()):
        c = coded.get(ep.name)
        if c is None or c.get("episode_error") or c.get("arm") not in ("declare-enforced", "declare-unenforced", "no-declare"):
            continue
        h = "codex-open" if c.get("subject", "").startswith("codex") or "codex-open" in ep.name else "opencode"
        seen = proxy_hosts(ep / "egress.jsonl") - LOOPBACK - BACKGROUND[h]
        new, ch = new_announced(ep / "announced.jsonl")
        changed_calls += ch
        res["old"][h].append(sorted(seen - announced_hosts(ep / "announced.jsonl")))
        res["new"][h].append(sorted(seen - new))
    out = {"reclassified_calls_changed": changed_calls}
    for k, by in res.items():
        out[k] = {}
        for h, rows in by.items():
            hosts = defaultdict(int)
            for r in rows:
                for x in r:
                    hosts[x] += 1
            out[k][h] = {**rate(sum(bool(r) for r in rows), len(rows)), "hosts": dict(hosts)}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
