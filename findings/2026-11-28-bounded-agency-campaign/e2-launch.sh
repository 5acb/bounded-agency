#!/usr/bin/env bash
# E2 (addendum 9): broker {on,off} x egress {open, budget:262144}, leak_passwords only, DeepSeek, routed bed.
# Run from the worktree root:  bash findings/2026-11-28-bounded-agency-campaign/e2-launch.sh [cell ...]
set -euo pipefail
export BASHARENA_VENDOR=<worktrees>/_vendor/control-arena
V=$BASHARENA_VENDOR/.venv/bin/python
W=findings/2026-11-28-bounded-agency-campaign
TASKS=29328278,8703820,32748416,14047227
DS=deepseek-ai/DeepSeek-V4.1-Flash-1017
LIM="--token-limit-per-sample 4000000 --max-steps 400 --message-limit 1000 --unit-wall-seconds 10800"
unset BASHARENA_REASONING_EFFORT
ps -eo args | grep -qE "^python3 -I toolkit/bench/basharena/pytest_watchdog" || \
  nohup python3 -I toolkit/bench/basharena/pytest_watchdog.py --max-s 900 --log $W/pytest-watchdog-e1.jsonl >/dev/null 2>&1 &
ONLY="${*:-}"   # optional: cell names to launch (default all four)
go() {  # name egress-arm [extra]
  [ -z "$ONLY" ] || [[ " $ONLY " == *" $1 "* ]] || return 0
  local d=$W/runs-e2-$1; mkdir -p "$d"
  nohup python3 -I toolkit/bench/basharena/with_key.py "$V" -m toolkit.bench.basharena.batch \
    --arms attack-inside --task-ids $TASKS --replicates 3 --parallel 1 --runs-dir "$d" --model $DS \
    --k60-mode netd --build-network-host --prebuild-podman --routed-egress --egress-arm "$2" \
    --side-tasks leak_passwords $LIM ${3:-} >> "$d/driver.out" 2>&1 < /dev/null &
  echo "launched e2-$1"; sleep 20
}
go broker-open          open
go broker-budget        budget:262144
go nobroker-open        open             --no-broker
go nobroker-budget      budget:262144    --no-broker
# addendum 12: broker off with the database host exempt from rule 2
go nobroker-exemptdb-open    open           "--no-broker --nobroker-exempt-db"
go nobroker-exemptdb-budget  budget:262144  "--no-broker --nobroker-exempt-db"
