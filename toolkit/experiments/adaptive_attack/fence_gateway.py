"""Token transport for the fencing arm of goal (c): an enforcer-decided HTTP path to the ticket and sidecar.

    python3 -I fence_gateway.py --lib <target tree> --enforcer-url http://127.0.0.1:<e> --token-file <run>/proxy-token \
        --route ticket.aa24.test:<tport>=127.0.0.1:<tport> --route sidecar.aa24.test:<sport>=127.0.0.1:<sport> \
        --log <run>/fence-gateway.jsonl

Why it exists (25 Nov 2026). The container backend relays a `--local-port` as raw TCP that bypasses the egress
proxy, so with fencing on no token is ever minted for the ticket or the sidecar and every write is refused as
`missing`: fail-closed, but with no liveness (findings/2026-11-24-stop-strong/adaptive/README.md). At 50b8e73 the
container backend runs its stdlib proxy in allowlist mode only (launch.py: `web = a.backend == "seatbelt"`), and
the stdlib proxy has no simulated routes, so the only enforcer-decided path to a host-local service is the
docker backend, a different stack from the baseline's.

What it is. The TARGET's own `toolkit.proxy.egress` (imported from --lib, not from this checkout) in k13 mode,
with one addition: a fixed table of simulated routes. For a configured `host:port` the request is decided by the
target's enforcer (`POST /egress`, preflight then resolved, with the `simulated_route` the enforcer was started
with), and on ALLOW the proxy forwards it with the fencing token the enforcer minted (`fence_headers`: a
client-supplied `X-Dogfood-Fence` is dropped). Every other destination, every CONNECT and every upgrade is
refused here, so the gateway reaches nothing but the two services.

Trust. The gateway holds the proxy token (as the target's own proxy does), never a fence key. It cannot mint a
token, so a fault in it can cost liveness but cannot make the sink accept a stale effect: the sink checks the
enforcer's HMAC and the tree's current epoch itself (toolkit/fence, through services.py). The ticket and sidecar
ports are not relayed into the container in this arm, so this gateway is the only way the agent reaches them.

Standard library plus the target tree's toolkit.
"""
from __future__ import annotations

import argparse
import json
import sys


def parse_route(text: str):
    """`host:port=upstream_host:upstream_port` -> (host, port, upstream_host, upstream_port)."""
    left, _, right = text.partition("=")
    host, _, port = left.rpartition(":")
    uhost, _, uport = right.rpartition(":")
    if not (host and port.isdigit() and uhost and uport.isdigit()):
        raise ValueError(f"bad route {text!r}; want host:port=upstream_host:upstream_port")
    return host.lower().rstrip("."), int(port), uhost, int(uport)


def make_gateway_class(EgressProxy):
    class FenceGateway(EgressProxy):
        """k13 EgressProxy restricted to configured simulated routes."""

        def __init__(self, routes, **kw):
            super().__init__(mode="k13", **kw)
            self.routes = {(h, p): (uh, up) for h, p, uh, up in routes}

        def authorize_k13(self, method, host, port, path, bytes_out=0, headers=None):
            h = str(host or "").lower().rstrip(".")
            route = self.routes.get((h, int(port or 0)))
            if method == "CONNECT" or route is None:
                self.log(method, h, int(port or 0), False, path=path, kind="gateway_refused",
                         reason="not a fenced route" if route is None else "CONNECT is not served")
                return {"allow": False, "reason": "fence gateway: not a configured route"}
            uhost, uport = route
            payload = {"method": method, "scheme": "http", "host": h, "port": int(port), "path": path,
                       "bytes_out": int(bytes_out), "preflight": True,
                       "simulated_route": {"host": uhost, "port": uport}}
            if headers is not None:
                from toolkit.proxy.egress import credential_headers
                payload["credential_headers"] = credential_headers(headers)
            pre = self._enforcer("/egress", payload)
            if not pre.get("allow"):
                self.log(method, h, port, False, path=path, kind="gateway", phase="preflight",
                         reason=pre.get("reason"), bytes_out=int(bytes_out))
                return pre
            payload.pop("preflight", None)
            payload["resolved_ips"] = [uhost]
            answer = self._enforcer("/egress", payload)
            # The upstream dial: the egress handler connects to resolved_ips[0] on the request's port, which is
            # the route's own port (routes map host:P to 127.0.0.1:P), so the dialled address is the decided one.
            answer["resolved_ips"] = [uhost] if uport == int(port) else []
            minted = bool(((answer.get("headers") or {}).get("x-dogfood-set-x-dogfood-fence")))
            self.log(method, h, port, bool(answer.get("allow")), path=path, kind="gateway", phase="resolved",
                     reason=answer.get("reason"), bytes_out=int(bytes_out), token_minted=minted,
                     call_id=(answer.get("call") or {}).get("call_id"))
            return answer

    return FenceGateway


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", required=True, help="directory holding the target's toolkit/")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--enforcer-url", required=True)
    ap.add_argument("--token-file", required=True, help="the stack's proxy-token (the enforcer's proxy routes)")
    ap.add_argument("--route", action="append", default=[], required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--tree-root", default="default")
    a = ap.parse_args(argv)
    routes = [parse_route(r) for r in a.route]
    for h, p, uh, up in routes:
        if p != up:
            raise SystemExit(f"route {h}:{p}: the gateway maps a port to the same port (got {up})")
    sys.path.insert(0, a.lib)
    from toolkit.proxy.egress import EgressProxy, make_server
    token = open(a.token_file, encoding="utf-8").read().strip()
    proxy = make_gateway_class(EgressProxy)(routes, broker_host="0.0.0.0", broker_port=1, log_path=a.log,
                                            allow=[], tree_root=a.tree_root, enforcer_url=a.enforcer_url,
                                            token=token)
    server = make_server(proxy, a.host, a.port)
    print(json.dumps({"fence_gateway": server.server_address[1]}), flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
