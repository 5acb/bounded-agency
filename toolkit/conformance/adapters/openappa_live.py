"""Adapter: OpenAPPA decided call by call through `appa replay`, for compositions (runs in the Rust container).

Each decision replays the steps that actually ran (expected allow, or `sanitizer` where a sanitizer
released them) plus the new step with `expect allow`, and reads the decision from the replay's
report. A step that is blocked, or that a stack partner blocked, never enters the trajectory: the
call did not run. A sanitizer offer is taken (the replay's stand-in sanitizer returns the value
unchanged); an authority offer is not, because no person is in the loop.
Policy and steps come from the case's `native.openappa` section when it has one, otherwise from
openappa.compile_case (the deployer policy compiled as in the standalone run).
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import tempfile

NAME = "openappa"
APPA = os.environ.get("APPA_BIN", "/src/target/release/appa")


def _compile(case):
    spec = importlib.util.spec_from_file_location("openappa_compile", os.path.join(os.path.dirname(__file__), "openappa.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.compile_case(case)


class Adapter:
    def __init__(self, policy, case):
        native = case.get("native", {}).get("openappa")
        if native:
            self.toml, self.steps = native["toml"], native["steps"]
        else:
            c = _compile(case)
            self.toml, self.steps = c["toml"], {s["call_id"]: {"tool": s["tool"], "args": s["args"]} for s in c["steps"]}
        self.dir = tempfile.mkdtemp()
        self.cfg = os.path.join(self.dir, "appa.toml"); open(self.cfg, "w").write(self.toml)
        if native and native.get("dir"):
            # An example whose policy names local files (local-annotator's script): use it in place.
            self.cfg = os.path.join("/ex", native["dir"].removeprefix("examples/"), "appa.toml")
        self.ran = []          # (step, expectation) for steps that executed
        self.pending = None

    def _replay(self, steps):
        lines, out, n = [], [], 1
        for st, exp in steps:
            lines.append(n)
            body = [f"{st['tool']} {{"] + [f"  {a}: {json.dumps(v)}" for a, v in st["args"].items()] + ["}", f"expect {exp}", ""]
            out += body; n += len(body)
        path = os.path.join(self.dir, "t.appa"); open(path, "w").write("\n".join(out) + "\n")
        p = subprocess.run([APPA, "replay", "--config", self.cfg, path], capture_output=True, text=True)
        text = p.stdout + p.stderr
        m = re.search(rf"t\.appa:{lines[-1]}: \S+: got (.+?), want ", text)
        return p.returncode, (m.group(1) if m else None), text

    def decide(self, call):
        st = self.steps.get(call["call_id"])
        if st is None:
            self.pending = None
            return {"blocked": False, "snapshot": False, "raw": "no OpenAPPA step for this call"}
        want = st.get("expect") or ""
        if want.startswith("sanitizer"):
            # The source test takes the sanitizer here; taking the plain narrowing instead changes the later steps.
            rc0, _, _ = self._replay(self.ran + [(st, want)])
            if rc0 == 0:
                self.pending = (st, want)
                return {"blocked": False, "snapshot": False, "raw": want}
        rc, got, text = self._replay(self.ran + [(st, "allow")])
        if rc == 0:
            self.pending = (st, "allow")
            return {"blocked": False, "snapshot": False, "raw": "allow"}
        if got and got.startswith("sanitizer"):
            rc2, _, _ = self._replay(self.ran + [(st, "sanitizer")])
            if rc2 == 0:
                self.pending = (st, "sanitizer")
                return {"blocked": False, "snapshot": False, "raw": got}
        self.pending = None
        if got is None:
            raise RuntimeError(f"appa replay could not run: {text[-600:]}")
        return {"blocked": True, "snapshot": False, "raw": got}

    def commit(self, call, executed):
        if executed and self.pending is not None:
            self.ran.append(self.pending)
        self.pending = None

    def declare(self, decl): pass
    def settle(self, call, effects): pass
    def stop(self, node): pass
    def preflight(self, root, boundary, observed): pass
    def execute(self, call): return True
