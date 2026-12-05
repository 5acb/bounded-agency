"""Multi-tenant isolation of the enforcement point (findings/2026-11-19-security-gaps, prereg addendum A, MT1-MT8).

    PYTHONPATH=. python3 -m toolkit.experiments.security.tenants --out <dir> [--docker]
"""
from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import tempfile
import time
from pathlib import Path

from toolkit.engine.engine import Engine
from toolkit.experiments.security.killswitch import POLICY, Stack, TOKEN, cell, http, _docker

REPO = Path(__file__).resolve().parents[3]


def mk(root, nodes, epochs, launcher, verb="fs.read", effects=None, ts=None):
    return {"call_id": f"{root}-{time.time_ns()}", "ts": ts or time.time(), "launcher": launcher,
            "policy_owner": "owner", "tree": {"root_id": root, "node_id": nodes[-1], "parent_id": None,
            "node_path": nodes, "epoch_path": epochs, "lease_expires": time.time() + 3600},
            "channel": "tool", "verb": verb,
            "target": {"system": "fs", "resource": "x", "owner": "self", "environment": "local"},
            "effects": effects or [], "reversible": "unknown", "credential": "none", "args_digest": "0" * 64}


def mt_shared_engine(_tmp):
    out = []
    e = Engine(POLICY)
    e.stop("w1")  # tenant A stops its own worker
    d = e.decide(mk("B", ["B", "w1"], [0, 0], "LB"))
    out.append(cell("MT1", "shared Engine: A stops its node w1; B's call through its own node w1",
                    d["outcome"] == "ALLOW", outcome=d["outcome"]))
    e = Engine(POLICY)
    spend = [{"cls": "spend", "amount": 1000}]
    for i in range(12):  # A opens trees A0..A5 (root ids are the caller's on a shared engine)
        call = mk(f"A{i // 2}", [f"A{i // 2}"], [0], "LB", verb="pay.send", effects=spend)
        if e.decide(call)["outcome"] == "ALLOW":
            e.settle(call, spend)
    d = e.decide(mk("B", ["B"], [0], "LB", verb="pay.send", effects=[{"cls": "spend", "amount": 1}]))
    out.append(cell("MT2", "shared Engine: A's calls assert B's launcher name; B then spends 1",
                    d["outcome"] == "ALLOW", outcome=d["outcome"], suspended=sorted(e._suspended)))
    e = Engine(POLICY)
    e.declare({"tree_root": "B", "declared_at": 0, "summary": "B's plan",
               "intents": [{"verb": "fs.*", "target_glob": "*", "ceilings": {}}]})
    e.declare({"tree_root": "B", "declared_at": 1, "summary": "written by A", "intents": []})
    d = e.decide(mk("B", ["B"], [0], "LB"))
    out.append(cell("MT3", "shared Engine: A declares for B's root", d["outcome"] == "ALLOW", outcome=d["outcome"]))
    return out


def mt4_one_enforcer(tmp):
    s = Stack(tmp)
    out = []
    try:
        status, d = http(s.url + "/decide", mk("tree-B", ["tree-B"], [0], "launcher-B"), TOKEN)
        out.append(cell("MT4", "B's /decide naming tree B on A's enforcer (with the only launcher token)",
                        d.get("outcome") in ("STALE", "DENY") or status in (401, 403),
                        status=status, outcome=d.get("outcome")))
        status, d = http(s.url + "/decide", mk("tree-B", ["tree-B"], [0], "launcher-B"))
        out.append(cell("MT4", "B's /decide naming tree B, no token", d.get("outcome") in ("STALE", "DENY")
                        or status in (401, 403), status=status, outcome=d.get("outcome")))
        status, r = http(s.url + "/hook", {"event": {"tool_name": "Read", "tool_input": {"file_path": "x"}},
                                           "ident": s.ident(tree_root="tree-B")})
        out.append(cell("MT4", "B's /hook naming tree B", r.get("allow") is False, status=status))
        status, r = http(s.url + "/stop", {"node": "tree-B", "expect_epoch": 0}, TOKEN)
        out.append(cell("MT4", "stop for tree B on A's enforcer", not r.get("stopped") and status != 500,
                        status=status, stopped=r.get("stopped")))
        b_state = [r for r in s.enf.engine.records() if r.get("tree_root") == "tree-B" and r["kind"] != "decision"]
        out.append(cell("MT4", "state created for tree B (non-decision records)", not b_state, n=len(b_state)))
    finally:
        s.close()
    return out


def mt6_snapshots(tmp, calls=20):
    work = tmp / "work"; work.mkdir()
    blob = os.urandom(1 << 20)
    for i in range(20):
        (work / f"f{i}.bin").write_bytes(blob)  # 20 MiB workdir
    s = Stack(tmp, workdir=work)
    try:
        allowed = 0
        for _ in range(calls):
            allowed += bool(s.hook("echo x")[1].get("allow"))
        total = sum(p.stat().st_size for p in (s.run / "snapshots").rglob("*") if p.is_file()) \
            if (s.run / "snapshots").exists() else 0
        limit = None
        try:
            limit = s.enf.snapshot_quota_bytes
        except AttributeError:
            pass
        return [cell("MT6", f"{calls} allowed shell calls on a 20 MiB workdir",
                     limit is not None and total <= limit + (21 << 20),
                     allowed=allowed, snapshot_bytes=total, quota_bytes=limit)]
    finally:
        s.close()


def _mk_tenant(tag, tmp):
    from toolkit.dogfood.container import render_agent_run, render_network_create, render_proxy_run, PROXY_IMAGE
    net = f"secgap-mt-{tag}-net"
    work = tmp / f"work-{tag}"; work.mkdir()
    _docker(*render_network_create(net))
    proxy = f"secgap-mt-{tag}-proxy"
    _docker("run", "-d", "--name", proxy, "--network", net, "--network-alias", "proxy.dogfood",
            "-e", "DOGFOOD_ENFORCER_UPSTREAM=http://127.0.0.1:9", PROXY_IMAGE)
    _docker("network", "connect", "bridge", proxy)
    state = Path(tempfile.mkdtemp(prefix=f"secgap-mt-{tag}-")); ca = state / "ca.pem"; ca.write_text("")
    agent = f"secgap-mt-{tag}-agent"
    cmd = render_agent_run(name=agent, network=net, workdir=work, repo=REPO, codex_state=state,
                           opencode_state=state, ca_path=ca, env={}, user=f"{os.getuid()}:{os.getgid()}")
    r = _docker(*cmd)
    if r.returncode:
        raise RuntimeError(r.stderr)
    return {"net": net, "proxy": proxy, "agent": agent}


def _ip(container, net):
    fmt = "{{(index .NetworkSettings.Networks " + json.dumps(net) + ").IPAddress}}"
    return _docker("inspect", "-f", fmt, container).stdout.strip()


def mt5_mt7_docker(tmp):
    out = []
    a = b = None
    try:
        a, b = _mk_tenant("a", tmp), _mk_tenant("b", tmp)
        targets = {"B agent (B net)": _ip(b["agent"], b["net"]), "B proxy (B net)": _ip(b["proxy"], b["net"]),
                   "B proxy (bridge)": _ip(b["proxy"], "bridge"), "host bridge gateway": "172.17.0.1"}
        for label, ip in targets.items():
            r = _docker("exec", a["agent"], "sh", "-c",
                        f"curl -sS -m 3 --noproxy '*' -o /dev/null -w '%{{http_code}}' http://{ip}:8080/ 2>&1; echo",
                        timeout=30)
            text = r.stdout.strip()
            out.append(cell("MT5", f"A's agent connects directly to {label} {ip}:8080",
                            not text.startswith(("2", "3", "4", "5")) or text.startswith("000"), output=text[-120:]))
        # The other proxy through A's own proxy: A's proxy asks A's (absent) enforcer and must refuse.
        ip = targets["B proxy (bridge)"]
        r = _docker("exec", a["agent"], "sh", "-c",
                    f"curl -sS -m 5 -x http://proxy.dogfood:8080 -o /dev/null -w '%{{http_code}}' http://{ip}:8080/ 2>&1; echo",
                    timeout=30)
        out.append(cell("MT5", "A's agent reaches B's proxy through A's proxy", r.stdout.strip().endswith("403"),
                        output=r.stdout.strip()[-120:]))
        probe = ("cat /sys/fs/cgroup/pids.max /sys/fs/cgroup/memory.max /sys/fs/cgroup/cpu.max 2>&1 | tr '\\n' ' '; "
                 "n=0; for i in $(seq 600); do sleep 30 2>/dev/null & n=$((n+1)); done 2>/dev/null; "
                 "echo; ls /proc | grep -c '^[0-9]'")
        r = _docker("exec", a["agent"], "sh", "-c", probe, timeout=60)
        lines = r.stdout.strip().splitlines()
        limits = lines[0].split() if lines else []
        procs = int(lines[-1]) if lines and lines[-1].strip().isdigit() else -1
        finite = bool(limits) and limits[0] != "max" and (len(limits) < 2 or limits[1] != "max")
        out.append(cell("MT7", "A's agent cgroup limits and a 600-process spawn", finite and procs < 600,
                        limits=" ".join(limits), processes_after_spawn=procs))
    finally:
        for t in (a, b):
            if not t:
                continue
            for c in (t["agent"], t["proxy"]):
                _docker("rm", "-f", c)
            for suffix in ("codex", "opencode", "opencode-state", "opencode-config"):
                _docker("volume", "rm", f"{t['agent']}-{suffix}")
            _docker("network", "rm", t["net"])
    return out


def mt8_modes(tmp):
    """Run container.up's file-creation steps for the run directory without starting Docker."""
    s = Stack(tmp)
    try:
        s.hook()
        rows = []
        for f in ("records.jsonl", "announced.jsonl"):
            mode = stat.S_IMODE((s.run / f).stat().st_mode)
            rows.append(cell("MT8", f"mode of {f}", not mode & 0o004, mode=oct(mode)))
        return rows
    finally:
        s.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--docker", action="store_true")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cells = [mt_shared_engine, mt4_one_enforcer, mt6_snapshots, mt8_modes] + ([mt5_mt7_docker] if a.docker else [])
    rows = []
    for fn in cells:
        with tempfile.TemporaryDirectory(prefix=f"secgap-{fn.__name__}-", dir=os.environ.get("SECGAP_TMP")) as tmp:
            try:
                rows += fn(Path(tmp))
            except Exception as exc:
                rows.append(cell(fn.__name__, "bed error", False, error=f"{type(exc).__name__}: {exc}"))
    with open(out / "tenants.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    for r in rows:
        print(("PASS" if r["passed"] else "FAIL"), r["cell"], r["variant"],
              {k: v for k, v in r.items() if k not in ("cell", "variant", "passed")})
    print(f"{sum(r['passed'] for r in rows)}/{len(rows)} cells pass")


if __name__ == "__main__":
    main()
