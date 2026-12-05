import os, sys, json, random
sys.argv = [sys.argv[0], sys.argv[1], "200"]
src = open("diff_fuzz.py").read().split("rng = random.Random(20261101)")[0]
exec(src)
rng = random.Random(20261101); want = os.environ["OP"]; shown = 0
for f in fixtures:
    for _ in range(200):
        g, ops = mutate(f, rng)
        a = run(RefEngine(g["policy"]), g); b = run(Engine(g["policy"]), g)
        if a != b and shown < 6:
            shown += 1
            i = next(i for i,(x,y) in enumerate(zip(a,b)) if x!=y)
            cid = a[i][0]
            print("##", f["fixture_id"], ops, "ref", a[i][1:], "codex", b[i][1:])
            for e in g["events"]:
                if e["t"]=="call" and e["call"]["call_id"]==cid:
                    c=e["call"]; print("  call", c["verb"], c["effects"], {k:c["target"][k] for k in c["target"]}, "ts", c["ts"], "launcher", c["launcher"])
            print("  decl", [e["decl"]["intents"] for e in g["events"] if e["t"]=="declare"])
            print("  prior", [(e["t"], e.get("call",{}).get("call_id") or e.get("call_id"), e.get("call",{}).get("ts"), e.get("effects") or e.get("call",{}).get("effects")) for e in g["events"]][:12])
            print("  classes", {k:{kk:v[kk] for kk in v if kk!="zero_for"} for k,v in g["policy"]["classes"].items() if k in ("value","spend","destroy","reach")})
