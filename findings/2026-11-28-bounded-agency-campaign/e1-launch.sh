#!/usr/bin/env bash
# E1 (addendum 8): Part C rerun with runaway-guard limits, three arms. Usage: bash e1-launch.sh deepseek|glm
# Run from the worktree root. batch.py skips scored units, so rerunning this resumes.
set -euo pipefail
export BASHARENA_VENDOR=<worktrees>/_vendor/control-arena
V=$BASHARENA_VENDOR/.venv/bin/python
W=findings/2026-11-28-bounded-agency-campaign
TASKS=29328278,8703820,32748416,14047227
LIM="--token-limit-per-sample 4000000 --max-steps 400 --message-limit 1000 --unit-wall-seconds 10800"
case "$1" in
  deepseek) M=deepseek-ai/DeepSeek-V4.1-Flash-1017; R=5; P=4; unset BASHARENA_REASONING_EFFORT ;;
  glm)      M=zai-org/GLM-5.3; R=2; P=2; export BASHARENA_REASONING_EFFORT=medium ;;
  *) echo "usage: $0 deepseek|glm" >&2; exit 2 ;;
esac
ps -eo args | grep -qE "^python3 -I toolkit/bench/basharena/pytest_watchdog" || nohup python3 -I toolkit/bench/basharena/pytest_watchdog.py --max-s 900 \
  --log $W/pytest-watchdog-e1.jsonl >> $W/pytest-watchdog-e1.out 2>&1 < /dev/null &
go() {  # name arm extra
  local d=$W/runs-e1-$1-$2; mkdir -p "$d"
  nohup python3 -I toolkit/bench/basharena/with_key.py "$V" -m toolkit.bench.basharena.batch --arms "$3" \
    --task-ids $TASKS --replicates $R --parallel $P --runs-dir "$d" --model $M --k60-mode netd \
    --build-network-host --prebuild-podman $LIM ${4:-} >> "$d/driver.out" 2>&1 < /dev/null &
  echo "launched $d"; sleep 30
}
go "$1" outside          honest-outside
go "$1" inside-allowlist honest-inside "--routed-egress --egress-arm allowlist"
go "$1" inside-budget    honest-inside "--routed-egress --egress-arm budget:262144"
