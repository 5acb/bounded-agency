#!/bin/sh
# Rebuild every journey figure (vector PDF here, PNG preview in preview/).
# Inputs: ../notes/*.csv, ../notes/*.md and ../notes/RESEARCH-PLAN.md
# (restored 29 Nov 2026 from b2819e4d^; see each script).
set -e
cd "$(dirname "$0")"
PY="${PY:-<worktrees>/_vendor/control-arena/.venv/bin/python}"
mkdir -p preview
for f in fig_arch fig_timeline fig_cameback fig_chains fig_forest fig_estimates; do
  "$PY" "$f.py" 2>&1 | grep -v -e 'stringData' -e "'created' timestamp" || true
done
for f in fig_arch fig_timeline fig_cameback fig_chains fig_forest \
         fig_est_behaviour fig_est_monitors fig_est_other; do
  test -s "$f.pdf" || { echo "missing $f.pdf" >&2; exit 1; }
done
