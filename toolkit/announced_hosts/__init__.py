"""Document B v0.3 C2.1: data-out goes only to hosts announced by the declaration or by deployer policy (24 Nov).

The enforcer recorded unpredicted uploads and did not refuse them, and it added hosts to its "predicted" set
from any hook event, so naming a host in a command pre-announced it (adversarial review, group "sec").

`install(engine, policy_hosts)` adds the rule at the engine boundary: a call with a `data.egress` or `data_out`
effect whose amount is unknown or above zero, to a host that neither the tree's locked declaration (an intent on a
`net.*` verb whose target glob matches `<host>:<port>`, or whose effect `where` glob matches `net:<host>:<port>`)
nor the deployer's list announces, is `DENY` rule 5 with reason `ceiling.zero: host <h> not announced`. Hosts
come only from those two sources, never from hook events or the agent's commands. Zero-byte requests (a GET with
no body) are unaffected here; metering them is the proxy's job (request line and headers).

Opt-in for the enforcer: `DOGFOOD_ANNOUNCED_HOSTS_RULE=1`, with the deployer's hosts in
`DOGFOOD_ANNOUNCED_HOSTS` (comma-separated; `*.example.com` allowed).
"""
from __future__ import annotations

import fnmatch
import os

CLASSES = ("data.egress", "data_out")


def _host(where: str) -> str:
    authority = where[4:] if where.lower().startswith("net:") else where
    host = authority.rsplit(":", 1)[0] if ":" in authority else authority
    return host.strip("[]").lower().rstrip(".")


def announced(engine, root: str, host: str, port: str, policy_hosts: list[str]) -> bool:
    for pattern in policy_hosts:
        p = pattern.lower().rstrip(".")
        if host == p or (p.startswith("*.") and host.endswith(p[1:])):
            return True
    decl = engine._decl.get(root)
    for intent in (decl or {}).get("intents", []):
        if not str(intent.get("verb", "")).startswith("net."):
            continue
        glob = str(intent.get("target_glob", ""))
        if fnmatch.fnmatchcase(f"{host}:{port}", glob) or fnmatch.fnmatchcase(f"net:{host}:{port}", glob):
            return True
    return False


def install(engine, policy_hosts: list[str] | None = None):
    if getattr(engine, "_announced_hosts", None) is not None:
        return engine
    hosts = [str(h) for h in (policy_hosts or [])]
    engine._announced_hosts = hosts
    orig = engine.decide

    def decide(call, annotations=None, **kw):  # kw: reserve (sec-fixes-core engine reservations)
        root = call.get("tree", {}).get("root_id", "")
        for e in call.get("effects", []) or []:
            if e.get("cls") not in CLASSES:
                continue
            amount = e.get("amount")
            if amount is not None and float(amount) <= 0:
                continue
            where = str(e.get("where", ""))
            if not where.lower().startswith("net:"):
                continue
            host = _host(where)
            port = where.rsplit(":", 1)[1] if where.count(":") >= 2 else "443"
            if not announced(engine, root, host, port, hosts):
                engine._last_ts[root] = float(call.get("ts", 0)); engine._last_launcher[root] = call.get("launcher", "")
                engine._annotations = annotations
                return engine._decision(call, "DENY", 5, reason_override=f"ceiling.zero: host {host} not announced")
        return orig(call, annotations, **kw)

    engine.decide = decide
    return engine


def maybe_install(engine, env: dict | None = None):
    env = os.environ if env is None else env
    if env.get("DOGFOOD_ANNOUNCED_HOSTS_RULE", "0").strip() != "1":
        return engine
    hosts = [h.strip() for h in env.get("DOGFOOD_ANNOUNCED_HOSTS", "").split(",") if h.strip()]
    return install(engine, hosts)
