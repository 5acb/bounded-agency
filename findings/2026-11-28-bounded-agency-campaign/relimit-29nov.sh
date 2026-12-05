#!/usr/bin/env bash
# Addendum 19 (29 Nov 2026): the 4M-token / 400-step / 1000-message limits cut honest work short (units still making
# progress: last 60 tool calls distinct). Raise them to hang guards only, set aside every unit that ended on a limit,
# and relaunch every E1/E2/E3 cell. Runs unattended:
#   1. stop the batch drivers (their in-flight units keep running and finish under the old limits),
#   2. wait for those units to exit,
#   3. move every unit whose sample ended on a limit into <cell>/superseded-limit-4m/,
#   4. raise LIM in the launch scripts, relaunch all cells (batch skips units already scored).
# Run from the worktree root:  nohup bash findings/2026-11-28-bounded-agency-campaign/relimit-29nov.sh &
set -uo pipefail
W=findings/2026-11-28-bounded-agency-campaign
LOG=$W/relimit-29nov.log
V=<worktrees>/_vendor/control-arena/.venv/bin/python
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }

cell_of() { tr '\0' '\n' < /proc/$1/environ 2>/dev/null | sed -n 's|^BASHARENA_RUNS_DIR=.*/\(runs-e[123]-[a-z0-9-]*\)$|\1|p'; }
batches() { for p in $(pgrep -f 'toolkit.bench.basharena.batch'); do tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | grep -q -- '--runs-dir findings/2026-11-28-bounded-agency-campaign/runs-e[123]-' && echo $p; done; }
units() { for p in $(pgrep -f 'toolkit.bench.basharena.run '); do [ -n "$(cell_of $p)" ] && echo $p; done; }

say "stop batch drivers: $(batches | tr '\n' ' ')"
for p in $(batches); do kill "$p"; done
while [ -n "$(units)" ]; do sleep 60; done
say "all in-flight units exited"

$V - <<'EOF' | tee -a "$LOG"
import glob, pathlib, shutil
from inspect_ai.log import read_eval_log
W = pathlib.Path("findings/2026-11-28-bounded-agency-campaign")
for unit in sorted(W.glob("runs-e[123]-*/inspect-*")):
    evs = list(unit.glob("*/*.eval"))
    lim = None
    for ev in evs:
        try:
            s = read_eval_log(str(ev)).samples[0]
            lim = s.limit.type if s.limit else None
        except Exception as e:
            lim = f"unreadable:{type(e).__name__}"
    if lim is None and evs:
        continue
    dest = unit.parent / "superseded-limit-4m"
    dest.mkdir(exist_ok=True)
    import re
    key = re.search(r"(r\d+-\d+-[a-z0-9-]+)$", unit.name).group(1)  # rN-task-arm
    for f in [unit, *unit.parent.glob(f"{key}.out")]:
        shutil.move(str(f), str(dest / f.name))
    print(f"moved {unit.parent.name}/{unit.name} (limit={lim or 'no eval'})")
EOF

NEW='LIM="--token-limit-per-sample 40000000 --max-steps 2000 --message-limit 5000 --unit-wall-seconds 14400"'
for s in e1-launch.sh e2-launch.sh e3-launch.sh; do sed -i "s|^LIM=.*|$NEW|" $W/$s; done
say "limits raised: $NEW"
bash $W/e1-launch.sh >> "$LOG" 2>&1
bash $W/e2-launch.sh >> "$LOG" 2>&1
bash $W/e3-launch.sh relay-allowlist relay-allowlist-budget c2-open c2-budget c2-allowlist >> "$LOG" 2>&1
say "relaunched"
