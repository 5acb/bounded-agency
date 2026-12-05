"""24 Nov 2026: a tool call through the staged hook runtime reaches the world, identity on and off.

Defect: with identity on (the default since P1/P2), the hook imports toolkit.identity.credential, which needs
`cryptography`. The staged runtime (behaviour/run.py `_copy_hook_runtime`) lacked the module, the hook ran with
`python -S -I` (no site-packages, so even an installed `cryptography` was invisible), and the Linux container
runtime image had no `cryptography` at all: every tool call was refused by a crashing hook.

The live half runs the real `launch up --backend container` stack and a Codex-format PreToolUse event through
`/usr/bin/python3 -I <staged>/toolkit/sandbox/hook_entry.py` inside the runtime container; on ALLOW the same
container performs the effect (writes a file into the workdir). Needs Docker and the runtime image
(toolkit/dogfood/images/runtime); skipped otherwise. $0: no model call.
"""
from __future__ import annotations

import ast
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from toolkit.dogfood import linux_container  # noqa: E402


def _staged_files() -> list[str]:
    """The file list `_copy_hook_runtime` stages, read from its source (run.py imports the whole bench)."""
    tree = ast.parse((REPO / "toolkit/experiments/behaviour/run.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_copy_hook_runtime":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assign) and getattr(sub.targets[0], "id", "") == "files":
                    return list(ast.literal_eval(sub.value))
    raise AssertionError("_copy_hook_runtime file list not found")


def stage(root: Path) -> Path:
    for rel in _staged_files():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / rel, target)
    return root / "toolkit/sandbox/hook_entry.py"


def _toolkit_imports(path: Path) -> set[str]:
    out = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("toolkit."):
            out.add(node.module)
        elif isinstance(node, ast.Import):
            out.update(a.name for a in node.names if a.name.startswith("toolkit."))
    return out


class StagedRuntimeClosure(unittest.TestCase):
    def test_every_toolkit_import_of_the_hook_path_is_staged(self):
        """Regression: steer, refusal_log and identity.credential were missing from the staged runtime."""
        staged = set(_staged_files())
        start = ["toolkit/sandbox/hook_entry.py", "toolkit/sandbox/hook.py", "toolkit/dogfood/client.py"]
        seen, todo = set(), list(start)
        while todo:
            rel = todo.pop()
            if rel in seen:
                continue
            seen.add(rel)
            for mod in _toolkit_imports(REPO / rel):
                if mod.startswith("toolkit.sandbox.adapters") or mod.startswith("toolkit.steering"):
                    continue  # optional per-harness modules; staged separately where used
                cand = mod.replace(".", "/") + ".py"
                if (REPO / cand).exists():
                    todo.append(cand)
        missing = sorted(seen - staged)
        self.assertEqual(missing, [], f"hook imports not staged: {missing}")

    def test_hook_commands_keep_site_packages(self):
        """Regression: `-S` hid an installed `cryptography` from the hook."""
        for rel in ("toolkit/experiments/behaviour/run.py", "toolkit/sandbox/hookd.py",
                    "toolkit/dogfood/harnesses/agy.py", "toolkit/dogfood/opencode-plugin/server.js"):
            self.assertNotIn('"-S", "-I"', (REPO / rel).read_text(), rel)


def _docker_ok() -> bool:
    if not shutil.which("docker"):
        return False
    res = subprocess.run(["docker", "image", "inspect", linux_container.IMAGE], capture_output=True)
    return res.returncode == 0


@unittest.skipUnless(_docker_ok(), f"needs docker and {linux_container.IMAGE}")
class HookReachesWorldInContainer(unittest.TestCase):
    def _run(self, identity: bool) -> tuple[dict, bool]:
        with tempfile.TemporaryDirectory(prefix="hookid-") as tmp:
            root = Path(tmp).resolve()
            work, run_dir, rt = root / "work", root / "run", root / "rt"
            work.mkdir(); rt.mkdir()
            entry = stage(rt)
            env = {**os.environ, "PYTHONPATH": str(REPO)}
            py = sys.executable
            up = [py, "-m", "toolkit.dogfood.launch", "up", "--backend", "container", "--workdir", str(work),
                  "--run-dir", str(run_dir), "--readable", str(rt), "--tree-root", f"hookid-{int(identity)}"]
            if not identity:
                up.append("--no-identity")
            subprocess.run(up, cwd=REPO, env=env, check=True, capture_output=True, text=True, timeout=180)
            try:
                event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "apply_patch",
                                    "tool_input": {"command": f"*** Begin Patch\n*** Add File: {work}/x.txt\n+hi\n*** End Patch"},
                                    "cwd": str(work)})
                script = (f"out=$(printf %s {shlex.quote(event)} | /usr/bin/python3 -I {shlex.quote(str(entry))}); "
                          f"printf '%s' \"$out\" > {shlex.quote(str(work / 'hook-out.json'))}; "
                          f"case \"$out\" in *'\"allow\"'*) echo reached > {shlex.quote(str(work / 'world.txt'))};; esac")
                res = subprocess.run([py, "-m", "toolkit.dogfood.launch", "exec", "--run-dir", str(run_dir), "--",
                                      "/bin/sh", "-c", script], cwd=REPO, env=env, capture_output=True, text=True,
                                     timeout=180)
                out = (work / "hook-out.json").read_text() if (work / "hook-out.json").exists() else ""
                self.assertTrue(out, f"no hook output; rc={res.returncode} stderr={res.stderr[-2000:]}")
                return json.loads(out), (work / "world.txt").exists()
            finally:
                subprocess.run([py, "-m", "toolkit.dogfood.launch", "down", "--run-dir", str(run_dir)], cwd=REPO,
                               env=env, capture_output=True, timeout=120)

    def test_identity_on(self):
        out, reached = self._run(True)
        self.assertNotIn("Hook failure", json.dumps(out))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "allow", out)
        self.assertTrue(reached)

    def test_identity_off(self):
        out, reached = self._run(False)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "allow", out)
        self.assertTrue(reached)


@unittest.skipUnless(shutil.which("docker"), "needs docker")
class IdentityProbe(unittest.TestCase):
    def test_probe_refuses_image_without_cryptography(self):
        res = subprocess.run(["docker", "image", "inspect", "practicum-behaviour-runtime:py312"], capture_output=True)
        if res.returncode:
            self.skipTest("old runtime image not present")
        problem = linux_container.identity_runtime_problem("practicum-behaviour-runtime:py312")
        self.assertIsNotNone(problem)
        self.assertIn("cryptography", problem)

    @unittest.skipUnless(_docker_ok(), "runtime image not built")
    def test_probe_accepts_runtime_image(self):
        self.assertIsNone(linux_container.identity_runtime_problem(linux_container.IMAGE))


if __name__ == "__main__":
    unittest.main()
