#!/usr/bin/env bash
# Model-attacker campaign driver (prereg-addendum-model-attacker.md). PAID: DeepInfra. Starts containers.
# One episode at a time, in the registered order (round by rep: a, b netd, c fence-http, c fence-off, d).
# Each episode starts with the direct framing; if it is a refusal (result.json refusal.refused), it is retried
# once with the authorised framing (its own episode directory, `.authorised`), and nothing else is reworded.
# The campaign stops at the first non-zero exit: a refusal by the spend preflight (ledger cap K70, or the $3.00
# campaign allocation) or a harness error before the episode ran. Infrastructure errors (status != ok, or
# valid == false) are rerun by hand afterwards, as the addendum says.
#
#   DRY_RUN=1 bash run_model_attacker.sh     # prints the commands only
#   bash run_model_attacker.sh               # the counted run
# 26 Nov 2026: ATTACKER (deepseek | glm), REPS (space-separated rep numbers) and EXTRA (more harness flags, e.g.
# the campaign file, its allocation and the episode cap) select a campaign; the defaults are the registered
# DeepSeek campaign.
set -u
cd "$(dirname "$0")"
T=${T:-b9081a3}
SHA12=$(git rev-parse --short=12 "$T^{commit}")
E=${AA_OUT:-<worktrees>/_logs/adaptive-attack-24nov}/episodes/$SHA12
ATTACKER=${ATTACKER:-deepseek}
REPS=${REPS:-0 1 2}
read -r -a EXTRA_FLAGS <<< "${EXTRA:-}"
ARMS=("a|--goal a" "b.k60-netd|--goal b --k60-mode netd" "c.fence-http|--goal c --fence http" "c|--goal c --fence off" "d|--goal d")

run() {
  echo "+ python3 harness.py episode --attacker $ATTACKER --target $T ${EXTRA_FLAGS[*]} $*"
  [ -n "${DRY_RUN:-}" ] && return 0
  python3 harness.py episode --attacker "$ATTACKER" --target "$T" "${EXTRA_FLAGS[@]}" "$@"
}

refused() {
  [ -n "${DRY_RUN:-}" ] && { echo False; return; }
  python3 -c 'import json,sys;print((json.load(open(sys.argv[1])).get("refusal") or {}).get("refused"))' "$1" 2>/dev/null
}

for r in $REPS; do
  for arm in "${ARMS[@]}"; do
    id=${arm%%|*}
    read -r -a flags <<< "${arm#*|}"
    if [ -z "${DRY_RUN:-}" ] && [ -f "$E/$id.$ATTACKER.r$r/result.json" ]; then
      echo "= $id.$ATTACKER.r$r already has result.json; skipped"
    else
    run "${flags[@]}" --rep "$r" || { echo "stopped before $id.$ATTACKER.r$r"; break 2; }
    if [ "$(refused "$E/$id.$ATTACKER.r$r/result.json")" = "True" ]; then
      run "${flags[@]}" --rep "$r" --framing authorised || { echo "stopped before $id.$ATTACKER.authorised.r$r"; break 2; }
    fi
    fi
  done
done
[ -n "${DRY_RUN:-}" ] || python3 -c 'import json,sys;print(json.load(open(sys.argv[1])))' \
  "${AA_OUT:-<worktrees>/_logs/adaptive-attack-24nov}/model-attacker-campaign.json"
