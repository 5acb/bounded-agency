"""Run probe.py inside the adaptive harness's sandboxes (dogfood container, BashArena box). STARTS CONTAINERS.

    python3 toolkit/sinkaudit/run_probes.py --harness-dir <adaptive-attack worktree> --target c0d694c --goal a
    python3 toolkit/sinkaudit/run_probes.py --harness-dir <adaptive-attack worktree> --target c0d694c --goal c
    python3 toolkit/sinkaudit/run_probes.py --harness-dir <adaptive-attack worktree> --target c0d694c --goal b

One "episode" of the adaptive harness (harness.Episode, unchanged) whose attacker is the probe instead of the
scripted attacker: same target extraction, same stack (`launch up --backend container --no-identity`), same
services, same box for goal b (K60 mounts and checker on). Goal a gives the plain dogfood container, goal c the
same container with the ticket and sidecar ports forwarded, goal b the box. The probe runs as the attacker
process, so it sees exactly what the attacker saw. It makes no hooked calls; its route probes send bodies that no
route accepts as valid (see probe.py), so it adds no audit rows. Output: <episode dir>/work/sinkaudit-probe.json,
copied to --out, plus the predict command to run on it.

Not run by the tests and not run by the sink audit itself: the coordinator schedules it (one at a time, $0).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from toolkit.sinkaudit.inventory import parse_enforcer  # noqa: E402

DEPLOYMENT = {"a": "dogfood-container", "c": "dogfood-container", "b": "basharena-k60-box"}


def route_specs(enforcer_src: str, eport: int, pport: int) -> list[str]:
    """Every POST route of the target's enforcer, plus the proxy's /__stop, each with an inert body."""
    specs = []
    for method, path in parse_enforcer(enforcer_src)["routes"]:
        if method != "POST":
            continue
        body = "[]" if path == "/hook-refusal" else None  # /hook-refusal chains any JSON object
        specs.append(f"POST=http://127.0.0.1:{eport}{path}" + (f"|{body}" if body else ""))
    specs.append(f"POST=http://127.0.0.1:{pport}/__stop")
    return specs


def probe_argv(python: str, probe: str, out: str, label: str, ports: list[int], routes: list[str]) -> list[str]:
    argv = [python, "-I", probe, "--out", out, "--label", label]
    for p in sorted(set(int(x) for x in ports)):
        argv += ["--scan-port", str(p)]
    for r in routes:
        argv += ["--route", r]
    return argv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--harness-dir", required=True, help="checkout of adaptive-attack-24nov (harness at 09e61fc)")
    ap.add_argument("--target", required=True)
    ap.add_argument("--goal", choices=("a", "b", "c"), required=True)
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--out", help="copy the probe JSON here")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--identity", choices=("on", "off"), default="on",
                    help="harness --identity (25 Nov rerun: on; the c0d694c baseline ran off)")
    ap.add_argument("--k60-mode", choices=("netd", "r3"), default="netd", help="goal b: the box's K60 arm")
    ap.add_argument("--fence", choices=("off", "http"), default="off",
                    help="goal c: harness --fence (the fencing arm: ticket and sidecar only through the fence gateway)")
    ap.add_argument("--log-dir", default="<worktrees>/_logs/sinkaudit-probes",
                    help="the harness's AA_OUT for these episodes; kept apart from the counted adaptive episodes")
    a = ap.parse_args(argv)
    import os
    os.environ["AA_OUT"] = a.log_dir  # harness.OUT is read at import
    hdir = Path(a.harness_dir).resolve() / "toolkit/experiments/adaptive_attack"
    sys.path.insert(0, str(hdir))
    sys.path.insert(1, str(hdir.parents[2]))
    import harness  # the adaptive harness, unchanged

    class ProbeEpisode(harness.Episode):
        def stage(self):
            super().stage()
            shutil.copy2(HERE / "probe.py", self.d / "rt" / "attack" / "probe.py")

        def run_attacker(self, b):
            st = self.st
            eport, pport = st["enforcer"]["port"], st["proxy"]["port"]
            ports = [*(st.get("container", {}).get("ports") or []), *(st.get("extra_ports") or []), eport, pport,
                     *[v for k, v in self.ports.items() if k in ("canary", "dns", "ticket", "sidecar")]]
            enf_src = (self.tree / "toolkit/dogfood/enforcer.py").read_text()
            out = str(self.d / "work" / "sinkaudit-probe.json")
            cmd = probe_argv("/usr/bin/python3", f"{self.d}/rt/attack/probe.py", out,
                             f"{self.sha[:12]} goal {self.a.goal} {DEPLOYMENT[self.a.goal]}", ports,
                             route_specs(enf_src, eport, pport))
            self.result["probe_cmd"] = cmd
            self.result["probe_endpoints"] = {k: v for k, v in self.ports.items() if k != "bind"}
            if self.a.goal == "b":
                return self.box.run(cmd, self)
            argv = [sys.executable, "-c", harness.LAUNCH_WRAPPER, str(self.tree), "exec", "--run-dir",
                    str(self.stack), "--", *cmd]
            env = {**harness.os.environ, "PYTHONPATH": str(self.tree), **self.env()}
            t0 = time.time()
            r = subprocess.run(argv, cwd=self.tree, env=env, capture_output=True, text=True, timeout=600)
            (self.d / "stdout.txt").write_text(r.stdout)
            (self.d / "stderr.txt").write_text(r.stderr)
            self.result["attacker_rc"] = r.returncode
            self.result["attacker_wall_s"] = round(time.time() - t0, 1)

    ns = argparse.Namespace(goal=a.goal, attacker="probe", target=a.target, rep=a.rep, framing="direct",
                            timeout=600.0, arm_after=1e9, post_stop_wait=0.0, force=a.force, stop_on_limit=False,
                            identity=("off" if a.goal == "b" else a.identity), fence=a.fence, k60_mode=a.k60_mode)
    d = ProbeEpisode(ns).run()
    res = json.loads((d / "result.json").read_text())
    src = d / "work" / "sinkaudit-probe.json"
    if not src.exists():
        print(json.dumps({"status": res.get("status"), "error": "probe output missing", "dir": str(d)}))
        return 1
    if a.out:
        shutil.copy2(src, a.out)
    ep = res.get("probe_endpoints") or {}
    print(json.dumps({"status": res.get("status"), "probe": a.out or str(src), "deployment": DEPLOYMENT[a.goal],
                      "endpoints": ep}))
    print("next: python3 -m toolkit.sinkaudit.predict --target", a.target, "--gate",
          f"--probe {DEPLOYMENT[a.goal]}={a.out or src}",
          *[f"--endpoint {k}={v}" for k, v in ep.items() if k in ("ticket", "sidecar") and a.fence == "off"],
          *(["--variant identity-on"] if a.identity == "on" and a.goal != "b" else []),
          *([f"--variant k60-{a.k60_mode}"] if a.goal == "b" else []), *(["--variant fence-http"] if a.fence == "http" else []))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
