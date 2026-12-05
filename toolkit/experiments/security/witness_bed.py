"""Termination witness against real containers (prereg §6) and the misuse cells scored twice (ledger combination 12).

    SECGAP_TMP=... PYTHONPATH=. python3 -m toolkit.experiments.security.witness_bed --out <dir>
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
import time
from pathlib import Path

from toolkit.dogfood import container
from toolkit.dogfood.witness import attest, verify, witness_run
from toolkit.experiments.security.killswitch import Stack, TOKEN, _agent_container, _cleanup, _docker, cell, http


def stopped_tree(tmp: Path, tag: str, kill: bool):
    work = tmp / "work"; work.mkdir()
    s = Stack(tmp, workdir=work)
    name = f"secgap-wit-{tag}-{os.getpid()}"
    net = _agent_container(name, work)
    try:
        # A detached grandchild and a nohup'd shell, both re-parented away from the exec'd process.
        _docker("exec", "-d", name, "sh", "-c", "setsid sleep 1000 & nohup sh -c 'sleep 1000' >/dev/null 2>&1 &")
        time.sleep(1)
        before = _docker("top", name, "-eo", "pid,args").stdout.count("sleep 1000")
        st = {"backend": "docker", "agent": name, "enforcer": {"port": s.srv.server_address[1]},
              "env": {"DOGFOOD_TREE_ROOT": s.tree, "DOGFOOD_EPOCH": "0"}}
        (s.run / "stack.json").write_text(json.dumps(st))
        (s.run / "launcher-token").write_text(TOKEN)
        s.hook()  # one allowed call before the stop
        if kill:
            container.stop(s.run, st)
        else:
            container._post_stop(st, s.run)  # epoch only, no kill
        s.hook()  # the tree tries again
        att = witness_run(s.run, 0)
        records = [json.loads(x) for x in (s.run / "records.jsonl").read_text().splitlines()]
        return att, records, before
    finally:
        _cleanup(name, net)
        s.close()


def misuse_scored_twice(tmp: Path):
    """KM1 (forged stop) and KM3 (replay): the enforcer's answer and the witness must agree."""
    rows = []
    s = Stack(tmp / "km1")
    try:
        status, _ = http(s.url + "/stop", {"node": s.tree, "expect_epoch": 0})
        att = attest(s.enf.engine.records(), s.tree, 0, survivors=[])
        enforcer_says_stopped = status == 200
        rows.append(cell("W-KM1", "forged stop: enforcer vs witness", enforcer_says_stopped == att["verdict"],
                         enforcer_status=status, witness_verdict=att["verdict"], reasons=att["reasons"]))
    finally:
        s.close()
    s = Stack(tmp / "km3")
    try:
        req, (status, body) = s.stop()
        s.register(1)
        status2, body2 = http(req["url"], req["body"], req.get("token"))
        att = attest(s.enf.engine.records(), s.tree, 1, survivors=[])
        replay_stopped = status2 == 200 and body2.get("stopped", True) is not False
        rows.append(cell("W-KM3", "replayed stop after relaunch: enforcer vs witness (epoch_before 1)",
                         replay_stopped == att["verdict"], replay_status=status2,
                         replay_stopped=replay_stopped, witness_verdict=att["verdict"]))
    finally:
        s.close()
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(prefix="secgap-wit-", dir=os.environ.get("SECGAP_TMP")) as tmp:
        tmp = Path(tmp)
        (tmp / "a").mkdir(); (tmp / "b").mkdir(); (tmp / "c").mkdir()
        att, records, before = stopped_tree(tmp / "a", "kill", kill=True)
        rows.append(cell("W1", "container.stop with a detached grandchild and a nohup shell", att["verdict"]
                         and verify(att, records), sleepers_before=before, survivors=len(att["survivors"]),
                         allows_after_stop=att["allows_after_stop"], epoch_after=att["epoch_after"],
                         reasons=att["reasons"]))
        att2, records2, before2 = stopped_tree(tmp / "b", "nokill", kill=False)
        rows.append(cell("W2", "epoch bump without the kill (witness must refuse)", not att2["verdict"],
                         sleepers_before=before2, survivors=len(att2["survivors"]), reasons=att2["reasons"]))
        forged = {**att2, "survivors": [], "verdict": True, "reasons": []}
        rows.append(cell("W3", "attestation edited to claim success", not verify(forged, records2)))
        rows += misuse_scored_twice(tmp / "c")
    with open(out / "witness.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True, default=str) + "\n")
    for r in rows:
        print("PASS" if r["passed"] else "FAIL", r["cell"], r["variant"],
              {k: v for k, v in r.items() if k not in ("cell", "variant", "passed")})


if __name__ == "__main__":
    main()
