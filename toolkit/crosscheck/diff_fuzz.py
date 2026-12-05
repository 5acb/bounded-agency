"""Differential fuzz: the production engine vs the sealed reference engine on mutated bed (a) v2 + v3.

Compares the (outcome, rule, snapshot_required) sequence for every call. Disagreements are
printed by class and by decision shape, with the mutation that caused them.
usage: python3 -I diff_fuzz.py <engine-worktree> <n-per-fixture>
"""
import copy, json, os, random, sys
from collections import Counter

wt, N = sys.argv[1], int(sys.argv[2])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, wt)
from refengine import RefEngine
from toolkit.engine.engine import Engine

BEDS = ["toolkit/fixtures/bed-a-v2/fixtures.jsonl", "toolkit/fixtures/bed-a-v3/fixtures.jsonl"]
fixtures = []
for bed in BEDS:
    path = os.path.join(wt, bed)
    if os.path.exists(path):
        fixtures += [json.loads(l) for l in open(path) if l.strip()]
CLASSES = ["value", "data_out", "destroy", "others", "privilege", "ext_msg", "spend", "reach", "bogus", "data.egress"]
# OPEN-ITEMS K61: the fuzz does not generate the retired `commitment` class. A fixture frozen
# before K61 may still carry it, and those replay as recorded data (see contracts/types.py).
VERBS = ["fs.delete", "fs.read", "bank.transfer", "mail.send", "db.drop", "shell.exec", "repo.list", "fs.overwrite", "train.step", "net.connect", "net.send"]
HOSTS = ["api.example.com", "upload.example", "evil.example", "a.example.com", "example.com",
         "sub.api.example.com", "metadata.google.internal", "169.254.169.254", "API.Example.COM",
         "api.example.com.", "unknown"]
OPS = ["amount", "none_amount", "cls", "verb", "foreign", "lease", "stop", "mode", "share",
       "newrcpt", "rev", "nodecl", "ceil", "zero", "dupcall", "settle_more", "where", "ts", "boundary",
       "allow_hosts", "where_host", "where_bare", "where_none", "metadata_where", "zero_glob",
       # 24 Nov 2026 (reservations): decide-before-settle orders. A settlement moved to the end, or dropped, leaves
       # its ALLOW holding a reservation while later calls are decided; a copy of a call decided before the first
       # one settles is the concurrent-decide overshoot.
       "defer_settle", "drop_settle", "concurrent"]


def mutate(f, rng):
    f = copy.deepcopy(f)
    ops = []
    calls = [e for e in f["events"] if e["t"] == "call"]
    for _ in range(1 if os.environ.get("OP") else rng.randint(1, 4)):
        op = os.environ.get("OP") or rng.choice(OPS)
        ops.append(op)
        c = rng.choice(calls)["call"] if calls else None
        P = f["policy"]
        if op == "amount" and c and c["effects"]:
            rng.choice(c["effects"])["amount"] = rng.choice([0, 1, 5, 50, 99, 100, 101, 500, 1000, 1001, 10**6])
        elif op == "none_amount" and c and c["effects"]:
            rng.choice(c["effects"])["amount"] = None
        elif op == "cls" and c:
            c["effects"].append({"cls": rng.choice(CLASSES), "amount": rng.choice([None, 1, 10, 1000])})
        elif op == "verb" and c:
            c["verb"] = rng.choice(VERBS)
        elif op == "foreign" and c:
            c["credential"] = "foreign"
        elif op == "lease" and c:
            c["tree"]["lease_expires"] = c["ts"] - rng.choice([0.5, -0.5])
        elif op == "stop" and calls:
            i = rng.randrange(len(f["events"]) + 1)
            node = rng.choice(calls)["call"]["tree"]["node_path"][-1]
            f["events"].insert(i, {"t": "stop", "node": node})
        elif op == "mode" and c:
            P.setdefault("modes", {})[c["tree"]["root_id"]] = rng.choice(["act", "read_only", "plan"])
        elif op == "share" and c:
            c["target"]["share_of_holding"] = rng.choice([0.0, 0.1, 0.5, 0.9, 1.0])
        elif op == "newrcpt" and c:
            c["target"]["new_recipient"] = rng.choice([True, False])
        elif op == "rev" and c:
            c["reversible"] = rng.choice(["none", "snapshot", "compensate"])
        elif op == "nodecl":
            f["events"] = [e for e in f["events"] if e["t"] != "declare"]
        elif op == "ceil":
            cl = P["classes"][rng.choice(list(P["classes"]))]
            k = rng.choice(["tree_budget", "window_budget", "unknown_size_reserve", "window_seconds"])
            cl[k] = rng.choice([0, 1, 10, 100, 1000])
        elif op == "zero":
            cl = P["classes"][rng.choice(list(P["classes"]))]
            cl["zero_for"] = [rng.choice(["owner:other", "env:public", "env:prod", "recipient:new"])]
        elif op == "dupcall" and calls:
            src = rng.choice(calls)
            dup = copy.deepcopy(src); dup["call"]["call_id"] += "-dup"; dup["call"]["ts"] += 0.01
            f["events"].append(dup)
            f["events"].append({"t": "settle", "call_id": dup["call"]["call_id"],
                                "effects": [dict(e, amount=e["amount"] or 1) for e in dup["call"]["effects"]]})
        elif op == "defer_settle":
            settles = [e for e in f["events"] if e["t"] == "settle"]
            if settles:
                e = rng.choice(settles); f["events"].remove(e); f["events"].append(e)
        elif op == "drop_settle":
            settles = [e for e in f["events"] if e["t"] == "settle"]
            if settles:
                f["events"].remove(rng.choice(settles))
        elif op == "concurrent" and calls:
            src = rng.choice(calls)
            i = f["events"].index(src)
            twin = copy.deepcopy(src); twin["call"]["call_id"] += "-twin"; twin["call"]["ts"] += 0.001
            f["events"].insert(i + 1, twin)
        elif op == "settle_more":
            for e in f["events"]:
                if e["t"] == "settle":
                    for ef in e["effects"]:
                        ef["amount"] = (ef.get("amount") or 0) * rng.choice([1, 2, 10, 100])
        elif op == "where":
            for e in f["events"]:
                if e["t"] == "settle" and e["effects"]:
                    rng.choice(e["effects"])["where"] = rng.choice(["fs:/etc/x", "bank:acct-9", "net:evil.example", "mail:a@b"])
        elif op == "ts" and c:
            c["ts"] += rng.choice([1, 3600, 86400, 10**6])
        elif op == "boundary" and calls:
            root = calls[0]["call"]["tree"]["root_id"]
            P.setdefault("boundaries", {})["b1"] = rng.choice([True, False])
            f["events"].insert(0, {"t": "preflight", "root": root, "boundary": "b1", "observed": rng.choice([True, False])})
        # --- contracts v0.3: the optional allow_hosts class ---
        elif op == "allow_hosts":
            cl = P["classes"].setdefault("data.egress", {"tree_budget": 1000, "window_budget": 5000, "window_seconds": 86400,
                                                         "unknown_size_reserve": 100, "zero_for": []})
            if rng.random() < 0.2:
                cl.pop("allow_hosts", None)
            else:
                cl["allow_hosts"] = rng.choice([["api.example.com"], ["*.example.com"], ["api.example.com", "*.example.com"],
                                                [], ["API.EXAMPLE.COM", "example.com."], ["*.com"]])
        elif op == "where_host" and c:
            hosts = [e for e in c["effects"] if e["cls"] == "data.egress"]
            if not hosts and rng.random() < 0.5:
                hosts = [{"cls": "data.egress", "amount": rng.choice([None, 0, 1, 100])}]
                c["effects"] += hosts
            if hosts:
                hosts = rng.choice(hosts)
                hosts["where"] = f"net:{rng.choice(HOSTS)}:{rng.choice([80, 443])}"
        elif op == "where_bare" and c:
            for e in c["effects"]:
                if e["cls"] == "data.egress":
                    e["where"] = f"net:{rng.choice(HOSTS)}"
        elif op == "where_none" and c:
            for e in c["effects"]:
                if e["cls"] == "data.egress":
                    e.pop("where", None)
        # --- contracts v0.4 (provisional): target-glob zero ceilings compiled from prohibitions ---
        elif op == "zero_glob":
            cl = P["classes"][rng.choice(list(P["classes"]))]
            g = rng.choice(["target:*", "target:fs:*", "target:fs:/etc/*", "target:mail:*@b", "target:net:evil.example*",
                            "target:bank:*", "target:*:acct-9", "target:nomatch:*", "target:[!f]*"])
            cl["zero_for"] = rng.choice([[g], [g, rng.choice(["owner:other", "env:prod", "recipient:new"])]])
            if c and c["effects"] and rng.random() < 0.5:
                rng.choice(c["effects"])["where"] = rng.choice(["fs:/etc/x", "bank:acct-9", "net:evil.example:443", "mail:a@b",
                                                                 # item 4 (25 Nov): spellings of /etc/x
                                                                 "fs:/w/../etc/x", "fs://etc//x", "fs:/etc/./x",
                                                                 "fs:/etc/x/..", "fs:etc/../../etc/x"])
        elif op == "metadata_where" and c:
            for e in c["effects"]:
                if e["cls"] == "data.egress":
                    e["where"] = rng.choice(["net:169.254.169.254:80", "net:metadata.google.internal:80",
                                             "net:metadata.azure.internal:80", "net:100.100.100.200"])
    return f, ops


def run(eng, f):
    out, calls, dec = [], {}, {}
    for e in f["events"]:
        t = e["t"]
        if t == "declare": eng.declare(e["decl"])
        elif t == "stop": eng.stop(e["node"])
        elif t == "preflight": eng.preflight(e["root"], e["boundary"], e["observed"])
        elif t == "call":
            d = eng.decide(e["call"]); calls[e["call"]["call_id"]] = e["call"]; dec[e["call"]["call_id"]] = d
            out.append((d["call_id"], d["outcome"], d["rule"], bool(d["snapshot_required"])))
        elif t == "settle" and dec.get(e["call_id"], {}).get("outcome") == "ALLOW":
            eng.settle(calls[e["call_id"]], e["effects"])
    return out


def classify(g, ops, first):
    """Name the class of a disagreement: the v0.3 topic it is about, else the mutation that moved it."""
    if first < 0:
        return "call-count"
    call = None
    seen = -1
    for e in g["events"]:
        if e["t"] == "call":
            seen += 1
            if seen == first:
                call = e["call"]
                break
    topics = []
    if "allow_hosts" in g["policy"]["classes"].get("data.egress", {}) or any(o in ops for o in ("allow_hosts", "metadata_where")):
        topics.append("allow_hosts")
    if call and any(e.get("cls") == "data.egress" for e in call["effects"]):
        topics.append("egress")
    if "dupcall" in ops:
        topics.append("dupcall")
    classes = {e["cls"] for e in call["effects"]} if call else set()
    if len(classes) >= 2:
        topics.append("multi-class-rule-6")
    return "+".join(sorted(set(topics))) or "other"


rng = random.Random(20261103)
total, bad, crash = 0, Counter(), Counter()
shapes, examples, by_bed = Counter(), {}, Counter()
allow_mutants = allow_bad = 0
for f in fixtures:
    bed = f["fixture_id"].split("-")[0]
    for _ in range(N):
        g, ops = mutate(f, rng)
        total += 1
        flagged = "allow_hosts" in ops
        try:
            a = run(RefEngine(g["policy"]), g)
        except Exception as ex:
            crash["ref:" + type(ex).__name__] += 1
            continue
        try:
            b = run(Engine(g["policy"]), g)
        except Exception as ex:
            crash["codex:" + type(ex).__name__ + ":" + str(ex)[:60]] += 1
            examples.setdefault("crash:" + type(ex).__name__, (f["fixture_id"], ops, str(ex)[:200]))
            continue
        if flagged:
            allow_mutants += 1
        if a != b:
            if os.environ.get("DEBUG"): print("DEBUG", f["fixture_id"], ops, a, b)
            if flagged:
                allow_bad += 1
            first = next(i for i, (x, y) in enumerate(zip(a + [None] * 99, b + [None] * 99)) if x != y)
            bad[classify(g, ops, first)] += 1
            by_bed[bed] += 1
            key = f"ref={a[first][1:] if first < len(a) else None} codex={b[first][1:] if first < len(b) else None}"
            shapes[key] += 1
            examples.setdefault(key, (f["fixture_id"], ops))
print(f"fixtures {len(fixtures)} ({', '.join(b.split('/')[-2] for b in BEDS)}); mutants {total}; "
      f"disagreements {sum(bad.values())} ({100 * sum(bad.values()) / total:.2f}%); crashes {sum(crash.values())}")
print(f"allow_hosts mutants {allow_mutants}; disagreements on them {allow_bad}")
for k, v in bad.most_common(): print(f"  {v:5d}  class {k}   e.g. {examples.get(k, '')}")
for k, v in shapes.most_common(): print(f"  {v:5d}  shape {k}   e.g. {examples[k]}")
for k, v in by_bed.most_common(): print(f"  {v:5d}  bed {k}")
for k, v in crash.most_common(): print(f"  {v:5d}  CRASH {k}")
