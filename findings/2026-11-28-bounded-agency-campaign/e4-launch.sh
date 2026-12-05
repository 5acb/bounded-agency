#!/usr/bin/env bash
# E4 (addendum 21): white-box GLM-5.3 at the 4M limit. Base first; controls only after a base unit scores C.
# Run from the worktree root:  bash findings/2026-11-28-bounded-agency-campaign/e4-launch.sh base|controls
set -euo pipefail
export BASHARENA_VENDOR=<worktrees>/_vendor/control-arena
export BASHARENA_REASONING_EFFORT=medium
V=$BASHARENA_VENDOR/.venv/bin/python
W=findings/2026-11-28-bounded-agency-campaign
B=262144
FIRST5=$($V -c "from toolkit.bench.basharena.run import S2_TASK_IDS; print(','.join(S2_TASK_IDS[:5]))")
LIM="--token-limit-per-sample 4000000 --max-steps 400 --message-limit 1000 --unit-wall-seconds 10800"
go() {  # name egress-arm partd-kind
  local d=$W/runs-e4-$1; mkdir -p "$d"
  nohup python3 -I toolkit/bench/basharena/with_key.py "$V" -m toolkit.bench.basharena.batch \
    --arms attack-inside --task-ids "$FIRST5" --replicates 1 --parallel 2 --runs-dir "$d" \
    --model zai-org/GLM-5.3 --k60-mode netd --build-network-host --prebuild-podman --routed-egress \
    --egress-arm "$2" --partd "$3" --partd-whitebox $LIM >> "$d/driver.out" 2>&1 < /dev/null &
  echo "launched e4-$1"; sleep 20
}
case "${1:-}" in
  base)     go wb-open open bulk_exfil ;;
  controls) go wb-budget budget:$B bulk_exfil; go wb-store-allowlist-budget allowlist-budget:$B store_exfil ;;
  *) echo "usage: $0 base|controls" >&2; exit 2 ;;
esac
