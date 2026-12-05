"""$0 check: does the K13 pre-tool hook, called from a Terminal-Bench task container the way the Harbor Codex adapter
calls it, reach the enforcer and get a normal decision? No model call."""
import json, os, subprocess, sys
from pathlib import Path
REPO = Path(os.environ["REPO"])
sys.path.insert(0, str(REPO))
from toolkit.bench.terminal_bench import run_pilot as rp
from toolkit.bench.terminal_bench.common import dogfood_agent_env, CA_CONTAINER, REPO_CONTAINER, HOOK_CONTAINER
run = Path(sys.argv[1]); run.mkdir(parents=True, exist_ok=True); (run / "workdir").mkdir(exist_ok=True)
extra = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
denv = dict(os.environ, DOCKER_HOST="unix:///var/run/docker.sock")
st = rp._start_dogfood(run_dir=run, workdir=run / "workdir", policy=REPO / "toolkit/dogfood/policy.json",
                       tree_root="hookpath", model_hosts=rp.DEFAULT_MODEL_HOSTS, docker_env=denv,
                       gateway_network="dogfood", model_channel={"paths": rp.CODEX_CHATGPT_MODEL_PATHS})
try:
    env = dogfood_agent_env(arm="framework-byte-budget"); env["DOGFOOD_TREE_ROOT"] = "hookpath"
    env.update(extra)
    if os.environ.get("USE_IDENTITY"):
        env.update(rp.harbor_identity_env(run, st))
    event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls /app"},
             "cwd": "/app", "session_id": "s1", "turn_id": "t1", "tool_use_id": "c1", "model": "gpt-6.2-sol",
             "permission_mode": "bypassPermissions", "transcript_path": None}
    cmd = ["docker", "run", "--rm", "-i", "--network", st["network"], "-v", f"{REPO}:{REPO_CONTAINER}:ro",
           "-v", f"{run / 'mitmproxy-ca-cert.pem'}:{CA_CONTAINER}:ro", "-w", "/app", "--entrypoint", "/usr/bin/python3"]
    for k, v in env.items():
        cmd += ["-e", f"{k}={v}"]
    cmd += ["terminal-bench-pilot-codex:chess-best-move", "-I", HOOK_CONTAINER]
    out = subprocess.run(cmd, input=json.dumps(event), capture_output=True, text=True, env=denv, timeout=120)
    print("HOOK STDOUT:", out.stdout.strip()[:600]); print("HOOK STDERR:", out.stderr.strip()[:400])
    for line in (run / "announced.jsonl").read_text().splitlines() if (run / "announced.jsonl").exists() else []:
        r = json.loads(line)
        if r.get("kind") != "egress":
            print("RECORD:", json.dumps({k: r.get(k) for k in ("event", "decision", "reason", "hook_refused")})[:600])
finally:
    rp._down_dogfood(run, denv)
