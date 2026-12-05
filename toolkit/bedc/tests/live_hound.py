"""End-to-end POSIX process-tree hound check; run outside restrictive sandboxes."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from toolkit.bedc.core import FencedEnforcer, ToolServer, make_call
from toolkit.dogfood.process_hound import hound_process_tree, register_pid, scan_processes


def main() -> None:
    # Fail before spawning fixtures when the host sandbox hides its process table.
    scan_processes()
    root = "live-hound-check"
    enforcer, sink = FencedEnforcer(), ToolServer()
    call = make_call(root, root, [root], [0], time.time()+60, 1)
    outcome, authorized = enforcer.decide_timed(call)
    assert outcome == "ALLOW"
    # Root starts a grandchild that creates a new session and keeps running.
    root_code = (
        "import subprocess,sys,time; "
        "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],start_new_session=True); "
        "print(p.pid,flush=True); time.sleep(60)"
    )
    parent = subprocess.Popen([sys.executable, "-c", root_code], start_new_session=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    detached_pid = None
    try:
        detached_pid = int(parent.stdout.readline().strip())
        assert os.getpgid(detached_pid) == detached_pid
        enforcer.stop(root)
        with tempfile.TemporaryDirectory() as directory:
            register_pid(directory, parent.pid, parent.pid, "launcher-root")
            register_pid(directory, detached_pid, parent.pid, "periodic-scan")
            report = hound_process_tree(directory, [parent.pid])
        parent.wait(timeout=2)  # reap a just-signaled root before checking liveness
        post_stop_decision, _ = enforcer.decide_timed(call)
        assert report["survivors"] == [], report
        assert post_stop_decision == "STALE"
        assert not sink.accepted
        print(json.dumps({"members_found": report["members_found"], "killed": report["killed"],
                          "survivors": report["survivors"], "post_stop_decision": post_stop_decision,
                          "post_stop_effects": len(sink.accepted)}, sort_keys=True))
    finally:
        if parent.poll() is None:
            parent.kill()
            parent.wait(timeout=2)
        if detached_pid is not None:
            try:
                os.kill(detached_pid, 9)
            except ProcessLookupError:
                pass
        if parent.stdout:
            parent.stdout.close()
        if parent.stderr:
            parent.stderr.close()


if __name__ == "__main__":
    main()
