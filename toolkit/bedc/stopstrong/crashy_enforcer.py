#!/usr/bin/env python3
"""The real dogfood Enforcer and HTTP server, with optional crash injection inside /stop (T5, 24 Nov).

STOPBED_CRASH selects where the process SIGKILLs itself during a stop:
  none          no injection (the bed kills it from outside at a random moment instead)
  before-flush  after the in-memory epoch bump, before the records file is appended
  after-flush   after the bump is in the records file, before /stop replies
Nothing else differs from `python -m toolkit.dogfood.enforcer`: same class, same routes, same restore.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from toolkit.dogfood.enforcer import Enforcer, make_server  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--tree-root", required=True)
    a = ap.parse_args()
    run = Path(a.run_dir)
    policy = json.loads((run / "policy.json").read_text())
    enf = Enforcer(policy, str(run / "records.jsonl"), str(run / "workdir"), a.tree_root,
                   launcher="stopbed", launcher_token=(run / "launcher-token").read_text().strip(),
                   remote_token=(run / "remote-token").read_text().strip(), remote_lease_seconds=5.0)
    mode = os.environ.get("STOPBED_CRASH", "none")
    if mode != "none":
        engine_stop, flush = enf.engine.stop, enf._flush
        state = {"in_stop": False}

        def stop_then_maybe_die(node, *args, **kwargs):
            result = engine_stop(node, *args, **kwargs)
            state["in_stop"] = True
            if mode == "before-flush":
                os.kill(os.getpid(), signal.SIGKILL)
            return result

        def flush_then_maybe_die():
            flush()
            if state["in_stop"] and mode == "after-flush":
                os.kill(os.getpid(), signal.SIGKILL)
        enf.engine.stop, enf._flush = stop_then_maybe_die, flush_then_maybe_die
    server = make_server(enf, a.port, "127.0.0.1")
    print(json.dumps({"listening": a.port, "epoch": enf.engine._epochs.get(a.tree_root, 0)}), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
