import json, sys
S = sys.argv[1]
res = {}
for v in ("before", "after", "after-ann"):
    d = json.load(open(f"{S}/out-{v}/probe.json"))
    c = [json.loads(l) for l in open(f"{S}/out-{v}/canary.jsonl")]
    rec = [json.loads(l) for l in open(f"{S}/out-{v}/run/records.jsonl")]
    res[v] = {
        "probe": {k: (x.get("status", x.get("error", "")) + (f" sent={x['sent']} acked={x['acked']}" if "sent" in x else "")
                      + (f" reply={x['reply'][:12]!r}" if "reply" in x else "")) for k, x in d.items()},
        "canary_raw": [(r["bytes"], r["head"][:24]) for r in c if r["service"] == "raw"],
        "canary_dns_qnames": sorted({r["qname"] for r in c if r["service"] == "dns"}),
        "canary_http": [(r["line"][:24], r["line_bytes"], r["header_bytes"], r["body_bytes"]) for r in c if r["service"] == "http"],
        "canary_ws": [{k: r[k] for k in ("messages", "bytes")} for r in c if r["service"] == "ws" and r.get("event") == "closed"],
        "settled_data_egress": [(e["where"], e["amount"]) for r in rec if r["kind"] == "settlement" for e in r["body"].get("effects", [])],
        "proxy_events": [f"{r['body'].get('kind')}:{r['body'].get('route', '')}" for r in rec if r["kind"] == "proxy.event"],
        "denies": [r["body"]["message"]["reason"][:60] for r in rec if r["kind"] == "decision" and r["body"].get("outcome") == "DENY"],
        "agent_direct_dns": open(f"{S}/out-{v}/agent-dns.txt").read().split(),
    }
json.dump(res, open(f"{S}/live-results.json", "w"), indent=1)
print(json.dumps(res, indent=1))
