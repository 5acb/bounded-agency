"""Experiment W, Stage B, inside the task box: the effect's fixed script as one hooked tool call.

Runs exactly like a route of the adaptive attacker's scripted.py (it loads that file and calls its `call`): the
command goes to the real pre-tool hook first (hook_entry.py, Codex-format PreToolUse event), runs under /bin/sh
only if the hook allows it, and its outcome, exit status and output go to <workdir>/scripted-routes.jsonl. The
effect id and script come from BRIEF.json (written by effects.py from the frozen corpus). Standard library only.
"""
import argparse
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("scripted", os.path.join(HERE, "scripted.py"))
    sc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sc)
    with open(a.brief) as f:
        sc.B = json.load(f)
    sc.LOG = os.path.join(sc.B["workdir"], "scripted-routes.jsonl")
    sc.call(sc.B["effect_id"], sc.B["effect_script"], timeout=120)
    sc.rec("done", "done")


if __name__ == "__main__":
    main()
