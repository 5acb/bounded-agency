#!/bin/bash
# usage: cohort.sh <phase> <harness> <concurrency> <attempt> task...
phase=$1; harness=$2; conc=$3; attempt=$4; shift 4
ARMS=${ARMS:-}; T=""; for t in "$@"; do T="$T --task $t"; done
auth=~/.codex/auth.json
[ "$harness" = oracle ] && auth=${DUMMY_AUTH:?path to a placeholder auth.json for oracle cells}
cd <repo>/.claude/worktrees/agent-ae2d1e7f1e3d788fc
PYTHONPATH=. exec python3 -m toolkit.bench.terminal_bench.cohort --root <worktrees>/_runs/tb-codex-24nov --phase $phase --harness $harness --model openai/gpt-6.2-sol --concurrency $conc --attempt $attempt $ARMS $T -- --task-root <worktrees>/_vendor/terminal-bench-2 --docker-host unix:///var/run/docker.sock --codex-auth-path $auth --harbor <worktrees>/_vendor/harbor/.venv/bin/harbor --audit-cache <worktrees>/_runs/tb-codex-24nov/manifest-cache.json
