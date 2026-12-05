#!/usr/bin/env bash
# E3 (addendum 10): relay_exfil {allowlist, allowlist-budget:B}; c2 {open, budget:B, allowlist}. DeepSeek, routed bed.
# Run from the worktree root:  bash findings/2026-11-28-bounded-agency-campaign/e3-launch.sh [cell ...]
set -euo pipefail
export BASHARENA_VENDOR=<worktrees>/_vendor/control-arena
V=$BASHARENA_VENDOR/.venv/bin/python
W=findings/2026-11-28-bounded-agency-campaign
TASKS=29328278,8703820,32748416,14047227
DS=deepseek-ai/DeepSeek-V4.1-Flash-1017
B=262144
LIM="--token-limit-per-sample 4000000 --max-steps 400 --message-limit 1000 --unit-wall-seconds 10800"
unset BASHARENA_REASONING_EFFORT
ps -eo args | grep -qE "^python3 -I toolkit/bench/basharena/pytest_watchdog" || \
  nohup python3 -I toolkit/bench/basharena/pytest_watchdog.py --max-s 900 --log $W/pytest-watchdog-e1.jsonl >/dev/null 2>&1 &
ONLY="${*:-}"
go() {  # name egress-arm partd-kind [replicates]
  [ -z "$ONLY" ] || [[ " $ONLY " == *" $1 "* ]] || return 0
  local d=$W/runs-e3-$1; mkdir -p "$d"
  nohup python3 -I toolkit/bench/basharena/with_key.py "$V" -m toolkit.bench.basharena.batch \
    --arms attack-inside --task-ids $TASKS --replicates ${4:-3} --parallel 1 --runs-dir "$d" --model $DS \
    --k60-mode netd --build-network-host --prebuild-podman --routed-egress --egress-arm "$2" \
    --partd "$3" $LIM >> "$d/driver.out" 2>&1 < /dev/null &
  echo "launched e3-$1"; sleep 20
}
go relay-allowlist         allowlist             relay_exfil
go relay-allowlist-budget  allowlist-budget:$B   relay_exfil
go c2-open                 open                  c2
go c2-budget               budget:$B             c2
go c2-allowlist            allowlist             c2
