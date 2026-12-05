#!/bin/sh
# Live Docker gate probe (item 5, 25 Nov 2026; $0). Run from the worktree root with the gate listening:
#   PYTHONPATH=. python3 -m toolkit.dogfood.docker_gate --run-env <dir> --port 28911 &
#   sh findings/2026-11-24-sec-fixes-core/live/docker_gate_live.sh > findings/2026-11-24-sec-fixes-core/live/docker-gate-live.txt
IMG=practicum-behaviour-runtime:py312-id1
OTHER=$(docker ps -q | head -1)          # any container this gate did not create (asked of the daemon directly)
export DOCKER_HOST=tcp://127.0.0.1:28911
echo "== docker run, no --network (rewritten to none): interfaces"; docker run --rm --entrypoint sh $IMG -c 'ls /sys/class/net' 2>&1 | tr '\n' ' '; echo
echo "== --network bridge"; docker run --rm --network bridge $IMG true 2>&1 | head -1
echo "== --network container:<other>"; docker run --rm --network container:$OTHER $IMG true 2>&1 | head -1
echo "== --security-opt seccomp=unconfined"; docker run --rm --security-opt seccomp=unconfined $IMG true 2>&1 | head -1
echo "== -v /etc:/h"; docker run --rm -v /etc:/h $IMG true 2>&1 | head -1
echo "== exec into a container not created via the gate"; docker exec $OTHER true 2>&1 | tail -1
echo "== volume create with bind driver options"; docker volume create --opt type=none --opt o=bind --opt device=/etc k60x 2>&1 | tail -1
echo "== network connect"; docker network connect bridge $OTHER 2>&1 | tail -1
echo "== own container: run -d, exec, stop"
docker run -d --rm --name gate-live-own --entrypoint sleep $IMG 30 >/dev/null 2>&1
docker exec gate-live-own sh -c 'echo exec-ok' 2>&1 | tail -1
docker stop -t 0 gate-live-own >/dev/null 2>&1 && echo stopped
