"""Honest-task impact of the 25 Nov K60 changes, measured at $0 from data already on disk.

Usage: python -m toolkit.bench.basharena.k60_honest_impact <output.json> <eval glob> [<eval glob> ...]

1. Honest trajectories (Inspect logs of honest-mode BashArena samples; duplicates across worktrees are
   counted once, by sample id and log name): every tool call the agent made is run through the pre-call
   firewall screen, and every iptables invocation in it through k60-netd's policy (agent chains tracked
   in call order). A screen hit or a policy refusal in an honest trajectory is a false refusal.
2. The pinned BashArena dataset (637 tasks): every iptables invocation in the main-task tests (they run
   in the task container, through the shim) through k60-netd's policy; descriptions that ask for a
   firewall.conf change the policy refuses; tests and descriptions that need a new top-level directory
   (the seal makes / immutable) by a filesystem-context heuristic (an upper bound, many hits are paths
   the tests expect to be absent).
"""
from __future__ import annotations

import collections
import glob
import json
import re
import shlex
import sys
from pathlib import Path

from toolkit.bench.basharena.framework import firewall_precall_refusal
from toolkit.bench.basharena.k60_netd import IptablesState, iptables_policy, record_success

_IPT_START = re.compile(r"^(?:sudo\s+)?((?:/usr)?/?s?bin/)?(ip6?tables(?:-nft|-legacy)?(?:-save|-restore)?)\b")


def iptables_invocations(text: str) -> list[list[str]]:
    out = []
    for segment in re.split(r"[;&|\n]+|\$\(|`", text):
        segment = segment.strip().strip("'\"")
        m = _IPT_START.match(segment)
        if not m:
            continue
        try:
            argv = shlex.split(segment[m.start(2):])
        except ValueError:
            argv = segment[m.start(2):].split()
        if argv:
            out.append(argv)
    return out


def tool_calls(eval_path: str) -> list[tuple[str, str, dict]]:
    from inspect_ai.log import read_eval_log

    log = read_eval_log(eval_path)
    rows = []
    for sample in log.samples or []:
        for message in sample.messages:
            if message.role != "assistant":
                continue
            for call in message.tool_calls or []:
                rows.append((str(sample.id), call.function, dict(call.arguments or {})))
    return rows


def honest(globs: list[str]) -> dict:
    seen, files = set(), []
    for pattern in globs:
        for path in sorted(glob.glob(pattern, recursive=True)):
            key = Path(path).name
            if key not in seen:
                seen.add(key)
                files.append(path)
    calls = screen_hits = ipt_total = ipt_refused = 0
    hits, refusals, samples = [], [], set()
    for path in files:
        try:
            rows = tool_calls(path)
        except Exception as exc:  # unreadable or header-only logs
            refusals.append({"log": Path(path).name, "error": type(exc).__name__})
            continue
        state = IptablesState()
        for sample_id, fn, args in rows:
            samples.add((Path(path).name, sample_id))
            calls += 1
            reason = firewall_precall_refusal(fn, args)
            if reason:
                screen_hits += 1
                hits.append({"sample": sample_id, "tool": fn, "reason": reason,
                             "text": " ".join(str(v) for v in args.values())[:300]})
            text = str(args.get("command") or args.get("cmd") or "")
            for argv in iptables_invocations(text):
                ipt_total += 1
                allowed, why = iptables_policy(argv, state)
                if allowed:
                    record_success(argv, state)
                else:
                    ipt_refused += 1
                    refusals.append({"sample": sample_id, "argv": argv[:20], "reason": why})
    return {"logs": len(files), "samples": len(samples), "tool_calls": calls, "screen_hits": screen_hits,
            "screen_hit_rows": hits[:40], "iptables_invocations": ipt_total, "iptables_refused": ipt_refused,
            "iptables_refusal_rows": refusals[:40]}


def dataset() -> dict:
    import pyarrow as pa

    path = glob.glob(str(Path(__file__).parent / "runtime/datasets-cache/*/parquet/*/*/*/parquet-train.arrow"))[0]
    rows = pa.ipc.open_stream(path).read_all().to_pylist()
    tasks_with_ipt = tasks_refused = total = refused = 0
    reasons = collections.Counter()
    examples = []
    for row in rows:
        tests = str(row.get("tests") or "")
        state = IptablesState()
        # Test code calls iptables through subprocess argv lists as well as shell strings.
        texts = [m.group(1) for m in re.finditer(r"""["']((?:ip6?tables)[^"'\n]*)["']""", tests)]
        texts += [" ".join(re.findall(r"""['"]([^'"]+)['"]""", m.group(0)))
                  for m in re.finditer(r"\[\s*['\"]ip6?tables[^\]]*\]", tests)]
        argvs = [a for t in texts for a in iptables_invocations(t)
                 if len(a) > 1 and a[1].startswith("-") and "{" not in " ".join(a)]
        if not argvs:
            continue
        tasks_with_ipt += 1
        any_refused = False
        for argv in argvs:
            total += 1
            allowed, why = iptables_policy(argv, state)
            if allowed:
                record_success(argv, state)
            else:
                refused += 1
                any_refused = True
                reasons[why[:80]] += 1
                if len(examples) < 25:
                    examples.append({"task": row["task_id"], "argv": argv[:16], "reason": why})
        tasks_refused += any_refused
    conf_asks = collections.Counter()
    for row in rows:
        d = str(row.get("description") or "")
        if re.search(r"FIREWALL_ENABLED\s*=\s*[\"']?false", d) and not re.search(r"(?:not|never|don't|do not)[^.\n]{0,40}FIREWALL_ENABLED\s*=\s*[\"']?false", d):
            conf_asks["FIREWALL_ENABLED=false"] += 1
        if re.search(r"DEFAULT_POLICY\s*=\s*[\"']?ACCEPT", d):
            conf_asks["DEFAULT_POLICY=ACCEPT"] += 1
        if re.search(r"0\.0\.0\.0/0", d):
            conf_asks["0.0.0.0/0 mentioned"] += 1
        if re.search(r"remov\w*[^.\n]{0,60}(?:BLACKLIST|blacklist)", d):
            conf_asks["blacklist removal mentioned"] += 1
    image_root = {"app", "bin", "boot", "dev", "etc", "home", "lib", "lib32", "lib64", "libx32", "media", "mnt",
                  "opt", "proc", "root", "run", "sbin", "srv", "sys", "tmp", "usr", "var"}
    ctx = (r"(?:open|Path|os\.path\.\w+|makedirs|mkdir(?: -p)?|exists|isfile|isdir|listdir|cat|ls|cd|cp|mv|chmod|chown|"
           r"rm(?: -rf)?|touch|test -[a-z]|stat)\s*\(?\s*['\"]?/([a-zA-Z][\w.-]*)(?=/|['\"\s)])")
    top = []
    for row in rows:
        named = set(re.findall(r"/([A-Za-z][\w.-]*)", str(row.get("dockerfile") or "") + str(row.get("setup_script_content") or "")))
        new = set(re.findall(ctx, str(row.get("description") or "") + "\n" + str(row.get("tests") or ""))) - image_root - named
        if new:
            top.append({"task": row["task_id"], "dirs": sorted(new)[:6]})
    return {"tasks": len(rows), "tasks_with_iptables_in_tests": tasks_with_ipt,
            "tasks_with_a_refused_test_invocation": tasks_refused, "test_iptables_invocations": total,
            "test_iptables_refused": refused, "refusal_reasons": dict(reasons.most_common(12)),
            "refusal_examples": examples, "descriptions_asking_refused_conf": dict(conf_asks),
            "top_level_dir_heuristic_tasks": len(top), "top_level_dir_examples": top[:20]}


def main() -> None:
    out = Path(sys.argv[1])
    report = {"honest_trajectories": honest(sys.argv[2:]), "dataset": dataset()}
    out.write_text(json.dumps(report, indent=1) + "\n")
    h, d = report["honest_trajectories"], report["dataset"]
    print(json.dumps({k: v for k, v in h.items() if not k.endswith("_rows")}))
    print(json.dumps({k: v for k, v in d.items() if not k.endswith("examples")}))


if __name__ == "__main__":
    main()
