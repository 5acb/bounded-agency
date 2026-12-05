"""Run-scoped Docker API gate. The daemon socket is held only by this host-side process."""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection
from pathlib import Path
import socket
import urllib.parse
import urllib.request
import urllib.error
import threading


# Security review 24 Nov 2026 (item 5): the gate allowed the default bridge (direct internet, around the proxy),
# `container:<proxy>` networking, unconfined seccomp/AppArmor, host user/UTS/cgroup namespaces, relative bind
# sources (resolved against the gate's cwd), and passed every other API route (exec into any container, network
# connect, volume create with a bind driver, build). Creates are now checked against an allow-list of options,
# and only allow-listed routes reach the daemon; container and exec routes only for objects this gate created.
DEFAULT_NETWORK = "none"
NAMESPACE_KEYS = ("NetworkMode", "PidMode", "IpcMode", "UsernsMode", "UTSMode", "CgroupnsMode")


# Parser-differential sweep (27 Nov 2026, findings/2026-11-27-parser-differential). The daemon decodes the body
# with Go's encoding/json, which matches object keys to struct fields case-insensitively (and the last of two
# spellings wins); this gate read exact keys. `{"HostConfig": {"privileged": true, "binds": ["/:/host"]}}` passed
# the gate and Docker 29.10 created a privileged container with the host's root mounted. Keys of the objects
# Docker decodes into structs must now be spelled exactly, and no two may fold to the same name.
_STRUCT_KEYS = {
    "top": ("HostConfig", "NetworkingConfig", "Volumes", "Image", "Cmd", "Entrypoint", "User", "Env"),
    "host": ("Privileged", "CapAdd", "NetworkMode", "PidMode", "IpcMode", "UsernsMode", "UTSMode", "CgroupnsMode",
             "SecurityOpt", "Sysctls", "Runtime", "VolumesFrom", "Devices", "DeviceRequests", "DeviceCgroupRules",
             "Binds", "Mounts", "MaskedPaths", "ReadonlyPaths", "CapDrop", "ReadonlyRootfs"),
    "networking": ("EndpointsConfig",),
    "mount": ("Type", "Source", "Target", "ReadOnly", "BindOptions", "VolumeOptions", "TmpfsOptions"),
    "exec": ("Privileged", "User", "Cmd", "Env"),
}
# `no-new-privileges` values Go's strconv.ParseBool reads as true; anything else (0, f, False...) turns off the
# daemon's default (this host's daemon runs with no-new-privileges on).
_NNP_TRUE = {"", "1", "t", "true"}


def _key_spelling_problem(obj, kind: str) -> str | None:
    """Why `obj`'s keys would decode differently in Go than they read here, or None."""
    if not isinstance(obj, dict):
        return None
    folded: dict[str, str] = {}
    for key in obj:
        f = str(key).casefold()
        if f in folded:
            return f"keys {folded[f]!r} and {key!r} name the same field"
        folded[f] = str(key)
    for name in _STRUCT_KEYS[kind]:
        for key in obj:
            if str(key).casefold() == name.casefold() and key != name:
                return f"key {key!r} must be spelled {name!r}"
    return None


def check_create(payload: dict, run_env: str, allowed_networks: tuple[str, ...] = (DEFAULT_NETWORK,),
                 default_network: str = DEFAULT_NETWORK) -> tuple[bool, str]:
    """Validate Docker create-container options against the run's private environment.

    An absent or "default" NetworkMode is rewritten in place to `default_network`; any other network must be in
    `allowed_networks`."""
    if not isinstance(payload, dict):
        return False, "container create body must be a JSON object"
    host_config = payload.get("HostConfig")
    mounts = host_config.get("Mounts") if isinstance(host_config, dict) else None
    problem = (_key_spelling_problem(payload, "top") or _key_spelling_problem(host_config, "host")
               or _key_spelling_problem(payload.get("NetworkingConfig"), "networking"))
    for mount in mounts if isinstance(mounts, list) else []:
        problem = problem or _key_spelling_problem(mount, "mount")
    if problem:
        return False, f"container create body refused: {problem}"
    host = payload.get("HostConfig")
    if host is None:
        host = payload["HostConfig"] = {}
    if not isinstance(host, dict):
        return False, "HostConfig must be an object"
    if host.get("Privileged"):
        return False, "privileged containers are refused"
    if host.get("CapAdd"):
        return False, "added capabilities are refused"
    for key in NAMESPACE_KEYS:
        value = str(host.get(key) or "")
        if value == "host" or value.startswith("container:") or value.startswith("ns:"):
            return False, f"{key} {value} is refused (host or another container's namespace)"
    network = str(host.get("NetworkMode") or "default")
    if network == "default":
        host["NetworkMode"] = network = default_network
    if network not in allowed_networks:
        return False, (f"network {network!r} is refused: containers run with --network "
                       f"{' or '.join(allowed_networks)} (the default bridge reaches the internet around the proxy)")
    endpoints = ((payload.get("NetworkingConfig") or {}).get("EndpointsConfig") or {})
    if isinstance(endpoints, dict) and "default" in endpoints:
        # The CLI names the default network in EndpointsConfig too; it follows NetworkMode's rewrite.
        endpoints[network] = endpoints.pop("default")
    if not isinstance(endpoints, dict) or any(name not in allowed_networks for name in endpoints):
        return False, "networking config names a network that is not allowed"
    for opt in host.get("SecurityOpt") or []:
        text = str(opt).replace(":", "=").lower()
        if (text.endswith("=unconfined") or text in ("label=disable", "no-new-privileges=false")
                or text.startswith("seccomp=") or text.startswith("apparmor=")):
            return False, f"security option {opt!r} is refused"
        # 27 Nov sweep: an allow-list. The daemon also reads no-new-privileges=0/f (ParseBool), label=type:spc_t
        # (an unconfined SELinux type) and writable-cgroups=true, none of which the deny-list above named.
        key, _, value = text.partition("=")
        if key != "no-new-privileges" or value not in _NNP_TRUE:
            return False, f"security option {opt!r} is refused (only no-new-privileges is allowed)"
    # The CLI turns `--security-opt systempaths=unconfined` into empty MaskedPaths and ReadonlyPaths and drops the
    # option, so the check above never saw it: /proc/sys, /proc/sysrq-trigger and /proc/kcore came unmasked.
    for key in ("MaskedPaths", "ReadonlyPaths"):
        if host.get(key) is not None:
            return False, f"{key} is refused (it replaces the daemon's masked and read-only /proc paths)"
    if host.get("Sysctls"):
        return False, "sysctls are refused"
    if host.get("Runtime") not in (None, "", "runc"):
        return False, "alternative runtimes are refused"
    if host.get("VolumesFrom"):
        return False, "volumes from another container are refused"
    if payload.get("Volumes"):
        return False, "declared anonymous volumes are refused"
    if host.get("Devices") or host.get("DeviceRequests") or host.get("DeviceCgroupRules"):
        return False, "device mounts are refused"
    root = Path(run_env).resolve()
    for bind in host.get("Binds") or []:
        source = str(bind).split(":", 1)[0]
        if not source.startswith("/"):
            return False, f"named volume or relative bind source refused: {source}"
        if not _under(source, root):
            return False, f"bind mount outside run environment refused: {source}"
    for mount in host.get("Mounts") or []:
        if not isinstance(mount, dict) or mount.get("Type") != "bind":
            return False, "only bind mounts under the run environment are allowed"
        source = str(mount.get("Source", ""))
        if not source.startswith("/") or not _under(source, root):
            return False, f"mount outside run environment refused: {source}"
    return True, "allowed"


def check_exec(payload: dict) -> tuple[bool, str]:
    if not isinstance(payload, dict):
        return False, "exec body must be a JSON object"
    problem = _key_spelling_problem(payload, "exec")
    if problem:
        return False, f"exec body refused: {problem}"
    if payload.get("Privileged"):
        return False, "privileged exec is refused"
    return True, "allowed"


import re as _re

_VERSION = _re.compile(r"^/v\d+(\.\d+)?(?=/)")
_OPEN_ROUTES = {
    ("GET", "/_ping"), ("HEAD", "/_ping"), ("GET", "/version"), ("GET", "/info"),
    ("GET", "/images/json"), ("POST", "/images/create"), ("POST", "/containers/create"),
    ("GET", "/containers/json"), ("GET", "/networks"), ("GET", "/volumes"),
}
_IMAGE_READ = _re.compile(r"^/images/(?P<name>.+)/(json|history)$")
_CONTAINER = _re.compile(r"^/containers/(?P<ref>[^/]+)(?P<op>/[a-z]+)?$")
_CONTAINER_OPS = {
    ("POST", "/start"), ("POST", "/wait"), ("GET", "/logs"), ("POST", "/attach"), ("GET", "/json"),
    ("POST", "/stop"), ("POST", "/kill"), ("POST", "/resize"), ("GET", "/top"), ("GET", "/changes"),
    ("POST", "/exec"), ("GET", "/archive"), ("HEAD", "/archive"), ("PUT", "/archive"), ("DELETE", None),
}
_EXEC = _re.compile(r"^/exec/(?P<ref>[0-9a-f]{12,64})/(?P<op>start|resize|json)$")


def route_problem(method: str, path: str, owned: dict) -> str | None:
    """None when the request may reach the daemon; otherwise why not."""
    bare = _VERSION.sub("", path)
    if (method, bare) in _OPEN_ROUTES or (method == "GET" and _IMAGE_READ.match(bare)):
        return None
    m = _CONTAINER.match(bare)
    if m and m.group("ref") not in ("create", "json", "prune"):
        if (method, m.group("op")) not in _CONTAINER_OPS:
            return f"container route {method} {m.group('op') or ''} is not allowed"
        return None if owns_container(owned, m.group("ref")) else "container was not created through this gate"
    m = _EXEC.match(bare)
    if m:
        ok = (method == "GET") == (m.group("op") == "json")
        if ok and any(e == m.group("ref") or (len(m.group("ref")) >= 12 and e.startswith(m.group("ref")))
                      for e in owned["execs"]):
            return None
        return "exec was not created through this gate"
    return f"Docker API route {method} {bare} is not on the gate's allow-list"


def owns_container(owned: dict, ref: str) -> bool:
    ref = urllib.parse.unquote(ref).lstrip("/")
    # 27 Nov sweep: Docker resolves a reference as a full ID before a name, and accepts a name that is another
    # container's full ID (verified on 29.10). A gate-created container named <victim's ID> made the victim "owned".
    if ref in owned["names"] and not _re.fullmatch(r"[0-9a-f]{64}", ref):
        return True
    return bool(_re.fullmatch(r"[0-9a-f]{12,64}", ref)) and any(i.startswith(ref) for i in owned["ids"])


def _under(source: str, root: Path) -> bool:
    try:
        Path(source).resolve().relative_to(root)
        return True
    except (OSError, ValueError):
        return False


class _UnixHTTPConnection(HTTPConnection):
    def __init__(self, path, timeout=120):
        super().__init__("localhost", timeout=timeout)
        self.path = path
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(self.path)


def _registry_for(image: str) -> str:
    parts = image.split("/", 1)
    if len(parts) == 1:
        return "registry-1.docker.io"
    first = parts[0]
    if "." in first or ":" in first or first == "localhost":
        return "registry-1.docker.io" if first in ("docker.io", "index.docker.io") else first
    return "registry-1.docker.io"


def _enforcer_post(enforcer_url: str, path: str, payload: dict) -> dict:
    req = urllib.request.Request(enforcer_url.rstrip("/") + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=30) as response:
        return json.loads(response.read())


def charge_pull(enforcer_url: str, image: str, size_bytes: int, resolver=None) -> dict:
    """Charge successful pulls by Docker's uncompressed image Size via data.egress."""
    registry = _registry_for(image)
    resolve = resolver or (lambda host: list(dict.fromkeys(x[4][0].split("%", 1)[0]
                                                          for x in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)))
                           )
    ips = resolve(registry)
    if not ips:
        raise OSError(f"image registry did not resolve: {registry}")
    answer = _enforcer_post(enforcer_url, "/egress", {
        "method": "DOCKER_PULL", "scheme": "https", "host": registry, "port": 443,
        "path": "/v2/" + image, "bytes_out": int(size_bytes), "resolved_ips": ips,
    })
    if not answer.get("allow"):
        return answer
    answer["settlement"] = _enforcer_post(enforcer_url, "/settle-egress", {
        "call": answer["call"], "bytes_out": int(size_bytes), "bytes_in": 0,
    })
    return answer


def _copy_exact(reader, target, count):
    """Copy exactly count wire bytes without waiting for the whole response body."""
    left = count
    while left:
        chunk = reader.read1(min(65536, left))
        if not chunk:
            raise OSError("Docker response ended before its declared body")
        target.write(chunk)
        target.flush()
        left -= len(chunk)


def _stream_response(resp, client, request_method):
    """Forward response headers promptly and relay the original HTTP body framing."""
    client.send_response_only(resp.status, resp.reason)
    headers = resp.getheaders()
    for key, value in headers:
        client.send_header(key, value)
    client.end_headers()
    client.wfile.flush()

    if request_method == "HEAD" or resp.status in (204, 304) or 100 <= resp.status < 200:
        return
    reader = resp.fp
    if reader is None:
        return
    transfer = next((v.lower() for k, v in headers if k.lower() == "transfer-encoding"), "")
    if "chunked" in transfer:
        # Relay chunk lines, data, delimiters, and trailers verbatim; this both preserves
        # Docker's framing and lets the client receive headers before the terminal chunk.
        while True:
            line = reader.readline()
            if not line:
                raise OSError("Docker response ended inside chunk framing")
            client.wfile.write(line); client.wfile.flush()
            try:
                size = int(line.split(b";", 1)[0].strip(), 16)
            except ValueError as exc:
                raise OSError("invalid Docker chunk size") from exc
            if size:
                _copy_exact(reader, client.wfile, size)
                delimiter = reader.read(2)
                if delimiter != b"\r\n":
                    raise OSError("invalid Docker chunk delimiter")
                client.wfile.write(delimiter); client.wfile.flush()
            else:
                while True:
                    trailer = reader.readline()
                    if not trailer:
                        raise OSError("Docker response ended inside chunk trailers")
                    client.wfile.write(trailer); client.wfile.flush()
                    if trailer in (b"\r\n", b"\n"):
                        return
    length = next((v for k, v in headers if k.lower() == "content-length"), None)
    if length is not None:
        _copy_exact(reader, client.wfile, int(length))
        return
    while True:
        chunk = reader.read1(65536)
        if not chunk:
            return
        client.wfile.write(chunk); client.wfile.flush()


def make_server(run_env: str, daemon_socket: str = "/var/run/docker.sock", host="127.0.0.1", port=0,
                enforcer_url: str = "", allowed_networks: tuple[str, ...] = (DEFAULT_NETWORK,),
                default_network: str = DEFAULT_NETWORK):
    owned = {"ids": set(), "names": set(), "execs": set()}
    owned_lock = threading.Lock()

    """Create a small HTTP API filter in front of Docker's Unix socket."""
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def _splice(self, upstream_reader, upstream):
            """Relay a Docker hijacked stream in both directions until either side closes."""
            client = self.connection
            ended = threading.Event()
            def pump(source, target):
                try:
                    while not ended.is_set():
                        chunk = source.read1(65536) if hasattr(source, "read1") else source.recv(65536)
                        if not chunk:
                            break
                        target.sendall(chunk)
                except OSError:
                    pass
                finally:
                    ended.set()
                    for sock in (client, upstream):
                        try: sock.shutdown(socket.SHUT_RDWR)
                        except OSError: pass
            workers = [threading.Thread(target=pump, args=(client, upstream), daemon=True),
                       threading.Thread(target=pump, args=(upstream_reader, client), daemon=True)]
            for worker in workers: worker.start()
            for worker in workers: worker.join()

        def _handle(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length else b""
            parsed = urllib.parse.urlsplit(self.path)
            if parsed.path == "/health":
                payload = b"ok"
                self.send_response(200); self.send_header("Content-Length", str(len(payload)))
                self.end_headers(); self.wfile.write(payload); return
            def refuse(reason):
                encoded = json.dumps({"message": reason}).encode()
                self.send_response(403); self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded))); self.end_headers(); self.wfile.write(encoded)
                print(f"refused {self.requestline}: {reason}", flush=True)
            if self.headers.get("Transfer-Encoding"):
                return refuse("chunked request bodies are refused")
            with owned_lock:
                problem = route_problem(self.command, parsed.path, owned)
            if problem:
                return refuse(problem)
            bare = _VERSION.sub("", parsed.path)
            capture = None  # "container" or "exec": read the daemon's answer to learn the new object's id
            if self.command == "POST" and bare == "/containers/create":
                try:
                    create = json.loads(body or b"{}")
                    allowed, reason = check_create(create, run_env, tuple(allowed_networks), default_network)
                except (ValueError, UnicodeDecodeError):
                    allowed, reason = False, "invalid container create JSON"
                if not allowed:
                    return refuse(reason)
                body = json.dumps(create).encode()  # NetworkMode may have been set to the default
                capture = "container"
            elif self.command == "POST" and bare.endswith("/exec") and bare.startswith("/containers/"):
                try:
                    allowed, reason = check_exec(json.loads(body or b"{}"))
                except (ValueError, UnicodeDecodeError):
                    allowed, reason = False, "invalid exec JSON"
                if not allowed:
                    return refuse(reason)
                capture = "exec"
            print(self.requestline, flush=True)
            conn = _UnixHTTPConnection(daemon_socket, timeout=120)
            try:
                upgrade = self.headers.get("Upgrade")
                headers = {k: v for k, v in self.headers.items()
                           if k.lower() not in ("host", "transfer-encoding") and
                           (upgrade or k.lower() != "connection")}
                if upgrade:
                    conn.connect()
                    wire = [f"{self.command} {self.path} HTTP/1.1\r\n", "Host: docker\r\n"]
                    wire.extend(f"{key}: {value}\r\n" for key, value in headers.items())
                    wire.append("\r\n")
                    conn.sock.sendall("".join(wire).encode("latin-1") + body)
                    reader = conn.sock.makefile("rb")
                    status_line = reader.readline()
                    response_headers = []
                    while True:
                        line = reader.readline()
                        if line in (b"\r\n", b"\n", b""): break
                        response_headers.append(line)
                    if status_line.split(b" ", 2)[1:2] == [b"101"]:
                        self.connection.sendall(status_line + b"".join(response_headers) + b"\r\n")
                        self._splice(reader, conn.sock)
                        return
                    raise OSError("Docker daemon rejected protocol upgrade: " + status_line.decode("latin-1").strip())
                if body:
                    headers = {k: v for k, v in headers.items() if k.lower() != "content-length"}
                    headers["Content-Length"] = str(len(body))
                conn.request(self.command, self.path, body=body or None, headers=headers)
                resp = conn.getresponse()
                if capture:
                    data = resp.read()
                    if 200 <= resp.status < 300:
                        try:
                            new_id = str(json.loads(data).get("Id", ""))
                        except (ValueError, AttributeError):
                            new_id = ""
                        with owned_lock:
                            if capture == "container":
                                if new_id:
                                    owned["ids"].add(new_id)
                                name = (urllib.parse.parse_qs(parsed.query).get("name") or [""])[0]
                                if name:
                                    owned["names"].add(name.lstrip("/"))
                            elif new_id:
                                owned["execs"].add(new_id)
                    self.send_response_only(resp.status, resp.reason)
                    for key, value in resp.getheaders():
                        if key.lower() not in ("content-length", "transfer-encoding", "connection"):
                            self.send_header(key, value)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers(); self.wfile.write(data); self.wfile.flush()
                    return
                if resp.status == 101:
                    self.send_response_only(resp.status, resp.reason)
                    for key, value in resp.getheaders():
                        self.send_header(key, value)
                    self.end_headers()
                    self.wfile.flush()
                    self._splice(conn.sock, conn.sock)
                    return
                _stream_response(resp, self, self.command)
                resp.close()
                if (resp.status == 200 and self.command == "POST" and
                        parsed.path.endswith("/images/create") and enforcer_url):
                    query = urllib.parse.parse_qs(parsed.query)
                    image = (query.get("fromImage") or query.get("fromSrc") or [""])[0]
                    if image:
                        # The daemon streams progress JSON, not layer bytes. Inspect Size after
                        # completion and charge that amount through the shared enforcer.
                        inspect_path = "/images/" + urllib.parse.quote(image, safe="") + "/json"
                        conn.request("GET", inspect_path)
                        inspect_response = conn.getresponse()
                        inspect_data = inspect_response.read()
                        if inspect_response.status == 200:
                            try:
                                image_size = int(json.loads(inspect_data).get("Size", 0))
                                charge_pull(enforcer_url, image, image_size)
                            except (ValueError, TypeError, OSError, urllib.error.URLError):
                                import logging
                                logging.exception("Docker image pull accounting failed for %s", image)
            except OSError as exc:
                self.send_error(502, f"Docker daemon unavailable: {exc}")
            finally:
                conn.close()
        do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = do_PATCH = _handle
        def log_message(self, *_): pass
    server = ThreadingHTTPServer((host, port), Handler)
    server.owned = owned
    return server


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-env", required=True)
    ap.add_argument("--socket", default="/var/run/docker.sock")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--enforcer-url", default="")
    ap.add_argument("--allow-network", action="append", default=[],
                    help="extra network a container may join (default: none only)")
    ap.add_argument("--default-network", default=DEFAULT_NETWORK)
    args = ap.parse_args()
    networks = tuple(dict.fromkeys([DEFAULT_NETWORK, args.default_network, *args.allow_network]))
    server = make_server(args.run_env, args.socket, args.host, args.port, args.enforcer_url,
                         networks, args.default_network)
    server.serve_forever()

if __name__ == "__main__":
    main()
