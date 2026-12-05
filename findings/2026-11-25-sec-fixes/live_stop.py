"""One live container: linux_container.stop against a real docker container that writes to its rw workdir."""
import json, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
from toolkit.dogfood import linux_container as lc
from toolkit.dogfood.enforcer import Enforcer, make_server
from toolkit.dogfood.launch import free_port

d = Path(tempfile.mkdtemp(prefix="sf25-", dir=os.environ.get("SCRATCH")))
run, work = d / "run", d / "work"; run.mkdir(); work.mkdir()
(run / "launcher-token").write_text("LT"); (run / "proxy-token").write_text("PT")
port = free_port()
bump = {}
enf = Enforcer({"policy_owner": "o", "steering": {"mode": "hard"}}, str(run / "records.jsonl"), str(work), "T", "L",
               launcher_token="LT", proxy_token="PT")
es = enf.engine.stop
def rs(node, *a, **k):
    bump.setdefault("mono", time.monotonic()); return es(node, *a, **k)
enf.engine.stop = rs
enf.register_epoch("T", 0, "LT", "L")
srv = make_server(enf, port, "127.0.0.1"); threading.Thread(target=srv.serve_forever, daemon=True).start()
name = lc._new_name(run)
writer = ("import os,time\nfd=os.open('%s/heartbeat',os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600)\n"
          "while True:\n os.write(fd,(f'{time.monotonic():.6f}\\n').encode()); time.sleep(0.0005)\n") % work
p = subprocess.Popen(["docker", "run", "--rm", "--init", "--name", name, "--network", "none",
                      "--user", f"{os.getuid()}:{os.getgid()}", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                      "--read-only", "--pids-limit", "64", "--memory", "256m", "-v", f"{work}:{work}:rw",
                      lc.IMAGE, "/usr/bin/python3", "-I", "-c", writer])
hb = work / "heartbeat"
t0 = time.time()
while (not hb.exists() or hb.stat().st_size < 1000) and time.time() - t0 < 30:
    time.sleep(0.05)
time.sleep(0.3)
st = {"backend": "container", "enforcer": {"port": port}, "proxy": {"port": free_port()}, "env": {"DOGFOOD_TREE_ROOT": "T"}}
if os.environ.get("MODE") == "before":
    # main 04c0044's container-backend order (launch.stop): epoch bump over HTTP, then docker kill
    from toolkit.dogfood.launch import post_stop
    ep = post_stop(f"http://127.0.0.1:{port}", "T", "LT"); lc.kill(run)
    out = {"epoch": {**ep, "durable": None}, "killed_mono": time.monotonic(), "freeze": None}
else:
    out = lc.stop(run, st, retry_seconds=5)
p.wait(timeout=20)
stamps = [float(x) for x in hb.read_text().split() if x]
after = sum(1 for t in stamps if t > bump["mono"])
res = {"freeze": out.get("freeze"), "frozen_kill": out.get("frozen_kill"), "epoch_stopped": out["epoch"].get("stopped"),
       "durable": out["epoch"].get("durable"), "proxy_abort": out.get("proxy_abort"),
       "bump_to_kill_ms": round((out["killed_mono"] - bump["mono"]) * 1000, 1),
       "writes_total": len(stamps), "writes_after_bump": after, "container_exit": p.returncode,
       "enforcer_epoch": enf.epoch("T")["epoch"]}
print(json.dumps(res, sort_keys=True))
srv.shutdown()
