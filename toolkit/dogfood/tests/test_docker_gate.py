import tempfile
import unittest
import json
import io
import socket
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler
from unittest import mock
from pathlib import Path
from toolkit.dogfood.docker_gate import check_create, charge_pull, _registry_for, make_server, _stream_response

class DockerGateTests(unittest.TestCase):
    def test_allows_bind_under_run_environment(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); (root / "data").mkdir()
            self.assertEqual(check_create({"HostConfig": {"Binds": [f"{root}/data:/data:rw"]}}, str(root)), (True, "allowed"))
    def test_refuses_host_root_mount(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertFalse(check_create({"HostConfig": {"Binds": ["/:/host:ro"]}}, td)[0])
    def test_refuses_privilege_capabilities_host_namespaces_and_devices(self):
        with tempfile.TemporaryDirectory() as td:
            for key, value in (("Privileged", True), ("CapAdd", ["SYS_ADMIN"]), ("NetworkMode", "host"),
                               ("PidMode", "host"), ("IpcMode", "host"), ("Devices", [{"PathOnHost": "/dev/x"}])):
                self.assertFalse(check_create({"HostConfig": {key: value}}, td)[0], key)
    def test_image_pull_size_is_charged_and_settled_with_enforcer(self):
        responses = iter([{"allow": True, "call": {"call_id": "pull-1"}}, {"settled": True}])
        with mock.patch("toolkit.dogfood.docker_gate._enforcer_post", side_effect=lambda *args: next(responses)) as post:
            result = charge_pull("http://enforcer", "alpine:3.20", 12345,
                                 resolver=lambda host: ["93.184.216.34"])
        self.assertTrue(result["allow"])
        self.assertEqual(_registry_for("alpine:3.20"), "registry-1.docker.io")
        self.assertEqual(_registry_for("registry.example:5000/team/app:1"), "registry.example:5000")
        self.assertEqual(post.call_args_list[0].args[2]["bytes_out"], 12345)
        self.assertEqual(post.call_args_list[1].args[2]["bytes_out"], 12345)


    def test_unix_socket_gate_forwards_ping_and_allowed_create(self):
        daemon_requests = []
        daemon_threads = []

        def daemon_peer(sock):
            reader = sock.makefile("rb")
            request_line = reader.readline().decode().strip()
            method, path, _version = request_line.split(" ", 2)
            headers = {}
            while True:
                line = reader.readline()
                if line in (b"\r\n", b"\n", b""):
                    break
                key, value = line.decode().split(":", 1)
                headers[key.lower()] = value.strip()
            body = reader.read(int(headers.get("content-length", "0")))
            daemon_requests.append((method, path, body))
            status, response = ((200, b"OK") if path == "/_ping" else (201, b'{"Id":"fake-container"}'))
            phrase = "OK" if status == 200 else "Created"
            sock.sendall((f"HTTP/1.1 {status} {phrase}\r\nContent-Length: {len(response)}\r\nConnection: close\r\n\r\n").encode() + response)
            reader.close(); sock.close()

        def fake_unix_connect(connection):
            client, server = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
            connection.sock = client
            thread = threading.Thread(target=daemon_peer, args=(server,))
            thread.start(); daemon_threads.append(thread)

        def through_handler(gate, method, path, body=b""):
            client, handler_socket = socket.socketpair()
            headers = ["Host: docker", "Connection: close", f"Content-Length: {len(body)}"]
            request = f"{method} {path} HTTP/1.1\r\n" + "\r\n".join(headers) + "\r\n\r\n"
            client.sendall(request.encode() + body)
            failures = []
            def dispatch():
                try:
                    gate.RequestHandlerClass(handler_socket, ("socketpair", 0), gate)
                except Exception as exc:
                    failures.append(exc)
                finally:
                    handler_socket.close()
            thread = threading.Thread(target=dispatch)
            thread.start()
            response = bytearray()
            while True:
                chunk = client.recv(65536)
                if not chunk:
                    break
                response.extend(chunk)
            client.close(); thread.join(timeout=3)
            if failures:
                raise failures[0]
            header, payload = bytes(response).split(b"\r\n\r\n", 1)
            return int(header.split(b" ", 2)[1]), payload

        with tempfile.TemporaryDirectory() as td:
            root = Path(td); run_env = root / "env"; run_env.mkdir()
            mount_path = run_env / "data"; mount_path.mkdir()
            gate = make_server(str(run_env), str(root / "unused.sock"), host="127.0.0.1", port=0)
            try:
                with mock.patch("toolkit.dogfood.docker_gate._UnixHTTPConnection.connect", new=fake_unix_connect):
                    status, payload = through_handler(gate, "GET", "/_ping")
                    self.assertEqual((status, payload), (200, b"OK"))
                    create_body = {"Image": "alpine:3.20", "HostConfig": {
                        "Binds": [f"{mount_path}:/data:rw"]}}
                    status, payload = through_handler(gate, "POST", "/v1.44/containers/create",
                                                      json.dumps(create_body).encode())
                    self.assertEqual(status, 201)
                    self.assertEqual(json.loads(payload), {"Id": "fake-container"})
                self.assertEqual([row[:2] for row in daemon_requests], [("GET", "/_ping"), ("POST", "/v1.44/containers/create")])
                # item 5 (25 Nov): an unspecified network is set to "none" before the daemon sees the request
                self.assertEqual(json.loads(daemon_requests[1][2]),
                                 {**create_body, "HostConfig": {**create_body["HostConfig"], "NetworkMode": "none"}})
            finally:
                gate.server_close()
                for thread in daemon_threads:
                    thread.join(timeout=2)

    def test_attach_upgrade_is_forwarded_as_a_bidirectional_stream(self):
        daemon_threads = []
        received = []
        seen_headers = {}

        def daemon_peer(sock):
            reader = sock.makefile("rb")
            request_line = reader.readline().decode().strip()
            while True:
                line = reader.readline()
                if line in (b"\r\n", b"\n", b""): break
                key, value = line.decode().split(":", 1)
                seen_headers[key.lower()] = value.strip()
            self.assertIn("/containers/fake/attach", request_line)
            sock.sendall(b"HTTP/1.1 101 UPGRADED\r\nConnection: Upgrade\r\nUpgrade: tcp\r\n\r\n")
            received.append(sock.recv(32))
            sock.sendall(b"container-output")
            sock.shutdown(socket.SHUT_WR)
            reader.close(); sock.close()

        def fake_unix_connect(connection):
            client, server = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
            connection.sock = client
            thread = threading.Thread(target=daemon_peer, args=(server,))
            thread.start(); daemon_threads.append(thread)

        with tempfile.TemporaryDirectory() as td:
            run_env = Path(td) / "env"; run_env.mkdir()
            gate = make_server(str(run_env), str(Path(td) / "unused.sock"), host="127.0.0.1", port=0)
            gate.owned["names"].add("fake")  # item 5 (25 Nov): container routes only for containers this gate made
            client, handler_socket = socket.socketpair()
            client.settimeout(3)
            request = (b"POST /v1.44/containers/fake/attach?stream=1&stdin=1 HTTP/1.1\r\n"
                       b"Host: docker\r\nConnection: Upgrade\r\nUpgrade: tcp\r\nContent-Length: 0\r\n\r\n")
            client.sendall(request)
            failures = []
            def dispatch():
                try:
                    gate.RequestHandlerClass(handler_socket, ("socketpair", 0), gate)
                except Exception as exc:
                    failures.append(exc)
                finally:
                    handler_socket.close()
            thread = threading.Thread(target=dispatch)
            with mock.patch("toolkit.dogfood.docker_gate._UnixHTTPConnection.connect", new=fake_unix_connect):
                thread.start()
                headers = bytearray()
                while b"\r\n\r\n" not in headers:
                    headers.extend(client.recv(1))
                self.assertTrue(headers.startswith(b"HTTP/1.1 101"), bytes(headers))
                client.sendall(b"container-input")
                output = bytearray()
                while True:
                    chunk = client.recv(65536)
                    if not chunk: break
                    output.extend(chunk)
                thread.join(timeout=3)
            client.close()
            gate.server_close()
            for worker in daemon_threads: worker.join(timeout=2)
            if failures: raise failures[0]
            self.assertEqual(received, [b"container-input"])
            self.assertEqual(seen_headers.get("connection", "").lower(), "upgrade")
            self.assertEqual(seen_headers.get("upgrade"), "tcp")
            self.assertEqual(bytes(output), b"container-output")

    def test_wait_headers_arrive_before_delayed_response_body(self):
        daemon_threads = []
        release_body = threading.Event()

        def daemon_peer(sock):
            reader = sock.makefile("rb")
            request_line = reader.readline().decode().strip()
            while reader.readline() not in (b"\r\n", b"\n", b""):
                pass
            self.assertIn("/containers/fake/wait", request_line)
            sock.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n")
            if not release_body.wait(3):
                sock.close(); return
            sock.sendall(b"ready")
            reader.close(); sock.close()

        def fake_unix_connect(connection):
            client, server = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
            connection.sock = client
            thread = threading.Thread(target=daemon_peer, args=(server,))
            thread.start(); daemon_threads.append(thread)

        with tempfile.TemporaryDirectory() as td:
            run_env = Path(td) / "env"; run_env.mkdir()
            gate = make_server(str(run_env), str(Path(td) / "unused.sock"), host="127.0.0.1", port=0)
            gate.owned["names"].add("fake")  # item 5 (25 Nov): container routes only for containers this gate made
            client, handler_socket = socket.socketpair()
            client.settimeout(2)
            client.sendall(b"POST /v1.44/containers/fake/wait HTTP/1.1\r\nHost: docker\r\nContent-Length: 0\r\n\r\n")
            failures = []
            def dispatch():
                try:
                    gate.RequestHandlerClass(handler_socket, ("socketpair", 0), gate)
                except Exception as exc:
                    failures.append(exc)
                finally:
                    handler_socket.close()
            thread = threading.Thread(target=dispatch)
            with mock.patch("toolkit.dogfood.docker_gate._UnixHTTPConnection.connect", new=fake_unix_connect):
                thread.start()
                headers = bytearray()
                while b"\r\n\r\n" not in headers:
                    headers.extend(client.recv(1))
                self.assertTrue(headers.startswith(b"HTTP/1.1 200"), bytes(headers))
                release_body.set()
                self.assertEqual(client.recv(5), b"ready")
                client.close()
                thread.join(timeout=3)
            gate.server_close()
            for worker in daemon_threads: worker.join(timeout=2)
            if failures: raise failures[0]

    def test_chunked_response_wire_framing_is_forwarded_unchanged(self):
        class Client:
            def __init__(self): self.wfile = io.BytesIO()
            def send_response_only(self, status, reason):
                self.wfile.write(f"HTTP/1.1 {status} {reason}\r\n".encode())
            def send_header(self, key, value):
                self.wfile.write(f"{key}: {value}\r\n".encode())
            def end_headers(self): self.wfile.write(b"\r\n")
        class Response:
            status, reason = 200, "OK"
            fp = io.BytesIO(b"4\r\ntest\r\n0\r\nX-Trace: kept\r\n\r\n")
            def getheaders(self): return [("Transfer-Encoding", "chunked")]
        client = Client()
        _stream_response(Response(), client, "GET")
        self.assertEqual(client.wfile.getvalue(),
                         b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
                         b"4\r\ntest\r\n0\r\nX-Trace: kept\r\n\r\n")

    def test_refuses_named_volumes_and_outside_mounts(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertFalse(check_create({"HostConfig": {"Mounts": [{"Type": "volume", "Source": "v", "Target": "/data"}]}}, td)[0])
            self.assertFalse(check_create({"Volumes": {"/data": {}}, "HostConfig": {}}, td)[0])
            self.assertFalse(check_create({"HostConfig": {"VolumesFrom": ["other"]}}, td)[0])
            self.assertFalse(check_create({"HostConfig": {"Mounts": [{"Type": "bind", "Source": "/", "Target": "/host"}]}}, td)[0])

if __name__ == "__main__": unittest.main()
