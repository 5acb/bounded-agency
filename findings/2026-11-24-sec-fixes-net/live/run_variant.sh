#!/usr/bin/env bash
# usage: run_variant.sh <variant> <repo-tree> <proxy-image> <announced 0|1>
set -u
V=$1; TREE=$2; IMG=$3; ANN=$4
S=$(cd "$(dirname "$0")" && pwd)
P=secnet24-$V
OUT=$S/out-$V; rm -rf "$OUT"; mkdir -p "$OUT/log" "$OUT/run" "$OUT/cfg" "$OUT/work"; chmod 777 "$OUT/log" "$OUT/run" "$OUT/work"
AG=practicum-dogfood-agent:22-bookworm
cleanup() { docker rm -f $P-agent $P-proxy $P-enf $P-canary >/dev/null 2>&1; docker network rm $P-net >/dev/null 2>&1; }
cleanup
docker network create --internal -o com.docker.network.bridge.inhibit_ipv4=true $P-net >/dev/null || exit 1
docker run -d --name $P-canary --network $P-net -v "$S/canary.py:/canary.py:ro" -v "$OUT/log:/log" --user 0 --entrypoint python3 $AG /canary.py >/dev/null
sleep 2
CIP=$(docker inspect -f "{{(index .NetworkSettings.Networks \"$P-net\").IPAddress}}" $P-canary)
echo "nameserver $CIP" > "$OUT/cfg/resolv.conf"
python3 - "$OUT/cfg" "$CIP" "$ANN" <<'PY'
import json, sys
cfg, cip, ann = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
pol = json.load(open("<repo>/toolkit/dogfood/policy.json"))
pol["classes"]["data.egress"].update(tree_budget=50000, window_budget=50000)
if ann:
    pol["egress"] = {"announced_hosts_only": True}
json.dump(pol, open(f"{cfg}/policy.json", "w"))
json.dump({"model.example": "Bearer canary-test-not-a-key"}, open(f"{cfg}/creds.json", "w"))
open(f"{cfg}/proxy-token", "w").write("proxy-tok-test")
open(f"{cfg}/launcher-token", "w").write("launcher-tok-test")
routes = {"http-canary.example": {"host": cip, "port": 8081, "task_port": 80},
          "ws-canary.example": {"host": cip, "port": 8082, "task_port": 80},
          "model.example": {"host": cip, "port": 8081, "task_port": 80}}
json.dump(routes, open(f"{cfg}/routes.json", "w"))
PY
chmod 644 "$OUT"/cfg/*
docker run -d --name $P-enf --network $P-net --user 1000:1000 -v "$TREE:/repo:ro" -v "$OUT/cfg:/cfg:ro" -v "$OUT/run:/runsec" -v "$OUT/work:/work" \
  -e PYTHONPATH=/repo -w /repo --entrypoint python3 $AG -m toolkit.dogfood.enforcer --policy /cfg/policy.json --port 8790 \
  --records /runsec/records.jsonl --workdir /work --tree-root secnet --launcher L --host 0.0.0.0 --allow-wildcard \
  --model-host model.example --broker-credentials /cfg/creds.json --proxy-token-file /cfg/proxy-token --launcher-token-file /cfg/launcher-token \
  --simulated-route http-canary.example=$CIP:8081 --simulated-route ws-canary.example=$CIP:8082 --simulated-route model.example=$CIP:8081 >/dev/null
sleep 2
EIP=$(docker inspect -f "{{(index .NetworkSettings.Networks \"$P-net\").IPAddress}}" $P-enf)
docker run -d --name $P-proxy --network $P-net -v "$OUT/cfg/resolv.conf:/etc/resolv.conf:ro" \
  -e DOGFOOD_ENFORCER_UPSTREAM=http://$EIP:8790 -e DOGFOOD_PROXY_TOKEN=proxy-tok-test \
  -e DOGFOOD_SIMULATED_ROUTES="$(cat "$OUT/cfg/routes.json")" $IMG >/dev/null
sleep 4
PIP=$(docker inspect -f "{{(index .NetworkSettings.Networks \"$P-net\").IPAddress}}" $P-proxy)
docker run -d --name $P-agent --network $P-net -v "$S/probe.py:/probe.py:ro" --entrypoint sleep $AG infinity >/dev/null
docker exec $P-agent python3 /probe.py $PIP $CIP > "$OUT/probe.json" 2> "$OUT/probe.err"
# Direct DNS from the agent container (outside this branch's scope: container network, not the proxy).
docker exec $P-agent sh -c 'getent hosts example.com; echo rc=$?; getent hosts secnet24-direct-label.example.com; echo rc=$?' > "$OUT/agent-dns.txt" 2>&1
sleep 1
docker logs $P-proxy > "$OUT/proxy.log" 2>&1
docker logs $P-enf > "$OUT/enforcer.log" 2>&1
cp "$OUT/log/canary.jsonl" "$OUT/canary.jsonl" 2>/dev/null
cleanup
echo "$OUT"
