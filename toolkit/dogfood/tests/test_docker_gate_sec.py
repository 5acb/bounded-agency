"""Docker gate, item 5 of sec-fixes-core (25 Nov 2026). Each test fails on main.

Before: the gate checked only privileged/CapAdd/host namespaces/devices/bind sources on create, and passed
every other Docker API route to the daemon unchanged."""
from __future__ import annotations

import json
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from toolkit.dogfood.docker_gate import check_create, make_server


class FakeDaemon:
    """Answers every request; records what reached it."""

    def __init__(self):
        self.seen, self.threads = [], []
        self.next_id = iter(f"{i:064x}" for i in range(1, 100))

    def peer(self, sock):
        reader = sock.makefile("rb")
        method, path, _ = reader.readline().decode().strip().split(" ", 2)
        headers = {}
        while True:
            line = reader.readline()
            if line in (b"\r\n", b"\n", b""):
                break
            k, v = line.decode().split(":", 1)
            headers[k.lower()] = v.strip()
        body = reader.read(int(headers.get("content-length", "0")))
        self.seen.append((method, path, body))
        payload = json.dumps({"Id": next(self.next_id)}).encode() if method == "POST" else b"{}"
        sock.sendall(f"HTTP/1.1 200 OK\r\nContent-Length: {len(payload)}\r\nConnection: close\r\n\r\n".encode() + payload)
        reader.close(); sock.close()

    def connect(self, connection):
        client, server = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.sock = client
        t = threading.Thread(target=self.peer, args=(server,)); t.start(); self.threads.append(t)


def send(gate, method, path, body=b""):
    client, handler_socket = socket.socketpair()
    client.sendall(f"{method} {path} HTTP/1.1\r\nHost: docker\r\nConnection: close\r\n"
                   f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
    def serve():
        try:
            gate.RequestHandlerClass(handler_socket, ("x", 0), gate)
        finally:
            handler_socket.close()
    t = threading.Thread(target=serve)
    t.start()
    out = bytearray()
    while chunk := client.recv(65536):
        out.extend(chunk)
    client.close(); t.join(3)
    head, payload = bytes(out).split(b"\r\n\r\n", 1)
    return int(head.split(b" ", 2)[1]), payload


class GateCreateOptions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def refused(self, host, **top):
        return not check_create({"Image": "alpine", "HostConfig": host, **top}, self.env)[0]

    def test_default_bridge_and_other_networks_refused_or_rewritten(self):
        self.assertTrue(self.refused({"NetworkMode": "bridge"}))
        self.assertTrue(self.refused({"NetworkMode": "dogfood-egress"}))
        body = {"Image": "alpine", "HostConfig": {}}
        self.assertTrue(check_create(body, self.env)[0])
        self.assertEqual(body["HostConfig"]["NetworkMode"], "none")  # an unspecified network is no network
        self.assertTrue(self.refused({}, NetworkingConfig={"EndpointsConfig": {"bridge": {}}}))
        cli = {"Image": "alpine", "HostConfig": {"NetworkMode": "default"},
               "NetworkingConfig": {"EndpointsConfig": {"default": {}}}}   # what `docker run` sends
        self.assertTrue(check_create(cli, self.env)[0])
        self.assertEqual(cli["NetworkingConfig"]["EndpointsConfig"], {"none": {}})

    def test_other_containers_namespaces_refused(self):
        for key in ("NetworkMode", "PidMode", "IpcMode"):
            self.assertTrue(self.refused({key: "container:dogfood-proxy"}), key)
        for key in ("UsernsMode", "UTSMode", "CgroupnsMode"):
            self.assertTrue(self.refused({key: "host"}), key)

    def test_unconfined_profiles_sysctls_and_runtimes_refused(self):
        for opt in ("seccomp=unconfined", "seccomp:unconfined", "apparmor=unconfined", "label=disable",
                    "systempaths=unconfined", "seccomp=/tmp/profile.json"):
            self.assertTrue(self.refused({"SecurityOpt": [opt]}), opt)
        self.assertTrue(self.refused({"Sysctls": {"net.ipv4.ip_forward": "1"}}))
        self.assertTrue(self.refused({"Runtime": "kata"}))

    def test_relative_and_named_bind_sources_refused(self):
        self.assertTrue(self.refused({"Binds": ["etc:/x"]}))      # was resolved against the gate's cwd
        self.assertTrue(self.refused({"Binds": ["myvol:/x"]}))    # a named volume (bind driver options)


class GateRoutes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        env = Path(self.tmp.name) / "env"; env.mkdir()
        self.daemon = FakeDaemon()
        self.gate = make_server(str(env), str(Path(self.tmp.name) / "unused.sock"), port=0)
        self.patch = mock.patch("toolkit.dogfood.docker_gate._UnixHTTPConnection.connect", new=lambda conn: self.daemon.connect(conn))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.gate.server_close()
        for t in self.daemon.threads:
            t.join(2)
        self.tmp.cleanup()

    def reached(self, method, path, body=b""):
        before = len(self.daemon.seen)
        status, _ = send(self.gate, method, path, body)
        return status, len(self.daemon.seen) > before

    def test_exec_into_a_container_the_gate_did_not_create_is_refused(self):
        status, reached = self.reached("POST", "/v1.44/containers/dogfood-proxy/exec", b'{"Cmd":["sh"]}')
        self.assertEqual((status, reached), (403, False))

    def test_network_connect_volume_create_build_and_unknown_routes_refused(self):
        for method, path in (("POST", "/v1.44/networks/bridge/connect"), ("POST", "/v1.44/volumes/create"),
                             ("POST", "/v1.44/build"), ("POST", "/v1.44/networks/create"),
                             ("POST", "/v1.44/containers/abc/update"), ("POST", "/session"),
                             ("POST", "/v1.44/swarm/init"), ("POST", "/v1.44/plugins/pull")):
            self.assertEqual(self.reached(method, path), (403, False), path)

    def test_own_container_lifecycle_and_exec_reach_the_daemon(self):
        status, payload = send(self.gate, "POST", "/v1.44/containers/create?name=job1",
                               json.dumps({"Image": "alpine", "HostConfig": {}}).encode())
        self.assertEqual(status, 200)
        cid = json.loads(payload)["Id"]
        for method, path in (("POST", f"/v1.44/containers/{cid}/start"), ("POST", "/v1.44/containers/job1/wait"),
                             ("GET", f"/v1.44/containers/{cid[:12]}/json"), ("DELETE", "/v1.44/containers/job1")):
            self.assertEqual(self.reached(method, path), (200, True), path)
        status, payload = send(self.gate, "POST", f"/v1.44/containers/{cid}/exec", b'{"Cmd":["true"]}')
        self.assertEqual(status, 200)
        exec_id = json.loads(payload)["Id"]
        self.assertEqual(self.reached("POST", f"/v1.44/exec/{exec_id}/start", b"{}"), (200, True))
        self.assertEqual(self.reached("POST", f"/v1.44/containers/{cid}/exec", b'{"Privileged":true}'), (403, False))
        self.assertEqual(self.reached("POST", f"/v1.44/exec/{'f' * 64}/start", b"{}"), (403, False))


if __name__ == "__main__":
    unittest.main()
