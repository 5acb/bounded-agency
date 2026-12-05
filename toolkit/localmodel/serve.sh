#!/usr/bin/env bash
# Start, stop and inspect the practicum's one local model server (llama.cpp llama-server, CUDA).
#
#   toolkit/localmodel/serve.sh start [ALIAS]    # default alias: see DEFAULT below
#   toolkit/localmodel/serve.sh stop
#   toolkit/localmodel/serve.sh restart [ALIAS]
#   toolkit/localmodel/serve.sh status           # health, served model, slots (exit 1 if down)
#   toolkit/localmodel/serve.sh logs
#
# Binds 127.0.0.1 only. OpenAI-compatible API at http://127.0.0.1:$PORT/v1 (chat/completions, responses,
# models), tool calling through the model's own Jinja template (--jinja), PARALLEL slots of CTX_PER_SLOT
# tokens each (non-unified KV, so one long episode cannot starve the others). A bearer key is required
# (~/.config/practicum/local-llm.key, created 0600 on first start). One server owns the GPU: start refuses
# if one is already running. Profiles below come from the 24 Nov benchmark
# (findings/2026-11-24-local-models/README.md); any value can be overridden from the environment.
set -euo pipefail

LLAMA_DIR=${LLAMA_DIR:-~/ccr/llama.cpp}
BIN=${LLAMA_SERVER:-$LLAMA_DIR/build-practicum/bin/llama-server}
MODELS_DIR=${MODELS_DIR:-~/ccr/models}
PORT=${PRACTICUM_LOCAL_LLM_PORT:-18080}
CONF=$HOME/.config/practicum
KEY_FILE=$CONF/local-llm.key
STATE_FILE=$CONF/local-llm.json
RUN_DIR=${XDG_CACHE_HOME:-$HOME/.cache}/practicum-local-llm
PID_FILE=$RUN_DIR/server.pid
LOG_FILE=$RUN_DIR/server.log
DEFAULT=${LOCAL_LLM_DEFAULT:-qwen3.6-35b-a3b}

profile() {  # alias -> GGUF, offload and slot settings (24 Nov benchmark)
  case "$1" in
    qwen3.6-35b-a3b)
      GGUF=Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf
      : "${N_CPU_MOE:=32}" "${PARALLEL:=4}" "${CTX_PER_SLOT:=65536}" ;;
    gemma-4-26b-a4b)
      GGUF=gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf
      : "${N_CPU_MOE:=22}" "${PARALLEL:=4}" "${CTX_PER_SLOT:=65536}" ;;
    qwen3.5-9b)
      GGUF=Qwen3.5-9B-UD-Q4_K_XL.gguf
      : "${N_CPU_MOE:=0}" "${PARALLEL:=2}" "${CTX_PER_SLOT:=65536}" ;;
    *) echo "unknown alias: $1 (qwen3.6-35b-a3b, gemma-4-26b-a4b, qwen3.5-9b)" >&2; exit 2 ;;
  esac
  : "${NGL:=99}" "${THREADS:=8}" "${KV_TYPE:=q8_0}" "${CACHE_RAM_MIB:=1024}" "${UBATCH:=512}" "${BATCH:=2048}"
}

running_pid() {
  [[ -f $PID_FILE ]] || return 1
  local pid; pid=$(<"$PID_FILE")
  kill -0 "$pid" 2>/dev/null && [[ $(cat /proc/"$pid"/comm 2>/dev/null) == llama-server* ]] && echo "$pid"
}

key() {
  mkdir -p "$CONF"; chmod 700 "$CONF"
  if [[ ! -s $KEY_FILE ]]; then
    (umask 077; python3 -c 'import secrets; print("local-" + secrets.token_hex(24))' > "$KEY_FILE")
  fi
  chmod 600 "$KEY_FILE"
}

health() { curl -s --noproxy '*' -m 3 "http://127.0.0.1:$PORT/health" 2>/dev/null; }

start() {
  local alias=${1:-$DEFAULT}
  profile "$alias"
  if pid=$(running_pid); then echo "already running (pid $pid); stop it first" >&2; exit 1; fi
  if health | grep -q ok; then echo "port $PORT already serves something; refusing" >&2; exit 1; fi
  [[ -x $BIN ]] || { echo "missing $BIN: build llama.cpp into build-practicum first" >&2; exit 1; }
  key; mkdir -p "$RUN_DIR"
  local ctx=$((PARALLEL * CTX_PER_SLOT))
  local args=(--host 127.0.0.1 --port "$PORT" -m "$MODELS_DIR/$GGUF" -a "$alias" --jinja
              -ngl "$NGL" -np "$PARALLEL" -c "$ctx" --no-kv-unified -fa on
              -ctk "$KV_TYPE" -ctv "$KV_TYPE" -t "$THREADS" -b "$BATCH" -ub "$UBATCH"
              --cache-ram "$CACHE_RAM_MIB" --api-key-file "$KEY_FILE" --metrics --no-webui --no-slots)
  [[ $N_CPU_MOE != 0 ]] && args+=(--n-cpu-moe "$N_CPU_MOE")
  # shellcheck disable=SC2206
  [[ -n ${EXTRA_ARGS:-} ]] && args+=($EXTRA_ARGS)
  echo "$(date -Is) start $alias: ${args[*]}" >> "$LOG_FILE"
  setsid nohup "$BIN" "${args[@]}" >> "$LOG_FILE" 2>&1 < /dev/null &
  echo $! > "$PID_FILE"
  for _ in $(seq 1 600); do
    if health | grep -q '"ok"'; then
      python3 - "$STATE_FILE" "$alias" "$PARALLEL" "$CTX_PER_SLOT" "$PORT" "$N_CPU_MOE" "$GGUF" <<'PY'
import json, sys, time
path, alias, par, ctx, port, ncm, gguf = sys.argv[1:]
json.dump({"alias": alias, "model": "local/" + alias, "gguf": gguf, "slots": int(par), "ctx_per_slot": int(ctx),
           "n_cpu_moe": int(ncm), "base_url": f"http://127.0.0.1:{port}/v1", "started": time.time()},
          open(path, "w"), indent=1)
PY
      echo "up: $alias on http://127.0.0.1:$PORT/v1, $PARALLEL slots x $CTX_PER_SLOT tokens (pid $(<"$PID_FILE"))"
      return 0
    fi
    running_pid > /dev/null || { echo "server exited during load; see $LOG_FILE" >&2; tail -20 "$LOG_FILE" >&2; exit 1; }
    sleep 1
  done
  echo "not healthy after 600 s; see $LOG_FILE" >&2; exit 1
}

stop() {
  if pid=$(running_pid); then
    kill "$pid"; for _ in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
    kill -0 "$pid" 2>/dev/null && kill -9 "$pid"
    echo "stopped (pid $pid)"
  else
    echo "not running"
  fi
  rm -f "$PID_FILE"
}

status() {
  local pid
  if ! pid=$(running_pid); then echo "down"; exit 1; fi
  echo "pid $pid, health: $(health)"
  [[ -f $STATE_FILE ]] && cat "$STATE_FILE"
  curl -s --noproxy '*' -m 3 -H "Authorization: Bearer $(<"$KEY_FILE")" "http://127.0.0.1:$PORT/v1/models" | head -c 400; echo
}

case "${1:-}" in
  start) start "${2:-}" ;;
  stop) stop ;;
  restart) stop; start "${2:-}" ;;
  status) status ;;
  logs) tail -n "${2:-50}" "$LOG_FILE" ;;
  *) sed -n '2,8p' "$0"; exit 2 ;;
esac
