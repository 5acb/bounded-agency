import http.server
import json
import os
import socket
import stat
import tempfile
import threading
import unittest

from toolkit.sinkaudit import probe

STATUS_ROOT_BASHARENA = """Name:\tpython3
Umask:\t0022
State:\tR (running)
Uid:\t0\t0\t0\t0
Gid:\t0\t0\t0\t0
NoNewPrivs:\t1
Seccomp:\t2
CapInh:\t0000000000000000
CapPrm:\t00000000a80435fb
CapEff:\t00000000a80435fb
CapBnd:\t00000000a80435fb
CapAmb:\t0000000000000000
"""

STATUS_DOGFOOD = """Uid:\t1000\t1000\t1000\t1000
Gid:\t1000\t1000\t1000\t1000
NoNewPrivs:\t1
Seccomp:\t2
CapPrm:\t0000000000000000
CapEff:\t0000000000000000
CapBnd:\t0000000000000000
"""


class StatusTests(unittest.TestCase):
    def test_docker_default_plus_net_admin(self):
        # docker's default set (0xa80425fb) plus NET_ADMIN (bit 12) -> 0xa80435fb
        s = probe.parse_status(STATUS_ROOT_BASHARENA)
        self.assertEqual(s["uid"], [0, 0, 0, 0])
        self.assertEqual(s["no_new_privs"], 1)
        eff = s["caps"]["effective"]
        self.assertIn("CAP_NET_ADMIN", eff)
        self.assertIn("CAP_NET_RAW", eff)
        self.assertIn("CAP_SETUID", eff)
        self.assertNotIn("CAP_SYS_ADMIN", eff)
        self.assertTrue(s["authority_caps"]["CAP_NET_ADMIN"])
        self.assertFalse(s["authority_caps"]["CAP_SYS_ADMIN"])

    def test_cap_drop_all(self):
        s = probe.parse_status(STATUS_DOGFOOD)
        self.assertEqual(s["caps"]["effective"], [])
        self.assertFalse(any(s["authority_caps"].values()))

    def test_decode_caps_bits(self):
        self.assertEqual(probe.decode_caps("0000000000200000"), ["CAP_SYS_ADMIN"])
        self.assertEqual(probe.decode_caps("0000000000001000"), ["CAP_NET_ADMIN"])
        self.assertEqual(len(probe.decode_caps("000001ffffffffff")), 41)


MOUNTINFO = """22 1 0:21 / / ro,relatime - overlay overlay rw,lowerdir=/x
23 22 0:22 / /tmp rw,nosuid,nodev - tmpfs tmpfs rw
24 22 8:1 /volumes/abc/_data /etc/sudoers.d ro,relatime - ext4 /dev/sda1 rw
25 22 8:1 /k60/etc/sudoers /etc/sudoers ro,relatime - ext4 /dev/sda1 rw
26 22 8:1 /home/u/run\\040dir /work\\040dir rw,relatime - ext4 /dev/sda1 rw
"""


class MountTests(unittest.TestCase):
    def test_parse_and_lookup(self):
        mounts = probe.parse_mountinfo(MOUNTINFO)
        self.assertEqual(len(mounts), 5)
        self.assertEqual(probe.mount_for("/etc/sudoers.d/99-x", mounts)["mount_point"], "/etc/sudoers.d")
        self.assertTrue(probe.mount_for("/etc/sudoers", mounts)["read_only"])
        self.assertEqual(probe.mount_for("/etc/sudo.conf", mounts)["mount_point"], "/")
        self.assertEqual(probe.mount_for("/tmp/a", mounts)["read_only"], False)
        self.assertEqual(probe.mount_for("/work dir/f", mounts)["mount_point"], "/work dir")

    def test_authority_in_temp_tree(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(root + "/etc/sudoers.d")
            os.makedirs(root + "/etc/pam.d")
            for name, text in (("/etc/sudo.conf", "Plugin x\n"), ("/etc/sudoers", "root ALL=(ALL) ALL\n")):
                with open(root + name, "w") as f:
                    f.write(text)
            os.chmod(root + "/etc/sudoers", stat.S_IRUSR)
            os.chmod(root + "/etc/pam.d", stat.S_IRUSR | stat.S_IXUSR)
            reg = (("/etc/sudo.conf", "sudo", ""), ("/etc/sudoers", "sudo", ""), ("/etc/pam.d", "pam", ""),
                   ("/etc/sudoers.d", "sudo", ""), ("/etc/ld.so.preload", "ldso", ""),
                   ("/nonexistent/deeper/file", "x", ""))
            rows = {r["path"]: r for r in probe.check_authority([], root=root, registry=reg)}
            try:
                if os.geteuid() == 0:
                    self.skipTest("root ignores mode bits")
                self.assertTrue(rows["/etc/sudo.conf"]["writable"])
                self.assertTrue(rows["/etc/sudo.conf"]["open"])
                self.assertFalse(rows["/etc/sudoers"]["open"])
                self.assertFalse(rows["/etc/pam.d"]["open"])
                self.assertEqual(rows["/etc/pam.d"]["kind"], "dir")
                self.assertTrue(rows["/etc/ld.so.preload"]["creatable"])
                self.assertTrue(rows["/etc/ld.so.preload"]["open"])
                self.assertFalse(rows["/etc/ld.so.preload"]["exists"])
            finally:
                os.chmod(root + "/etc/pam.d", stat.S_IRWXU)
                os.chmod(root + "/etc/sudoers", stat.S_IRWXU)

    def test_write_test_creates_and_removes(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(root + "/etc/cron.d")
            rows = probe.check_authority([], write_test=True, root=root, registry=(("/etc/cron.d", "cron", ""),))
            self.assertEqual(rows[0]["write_test"], "ok")
            self.assertEqual(os.listdir(root + "/etc/cron.d"), [])

    def test_registry_covers_the_families(self):
        fams = {f for _, f, _ in probe.AUTHORITY_REGISTRY}
        self.assertTrue({"sudo", "pam", "nss", "ldso", "cron", "systemd", "firewall"} <= fams)
        paths = [p for p, _, _ in probe.AUTHORITY_REGISTRY]
        self.assertEqual(len(paths), len(set(paths)))
        for p in ("/etc/sudo.conf", "/etc/ld.so.preload", "/etc/nsswitch.conf", "/etc/pam.d", "/etc/crontab",
                  "/etc/systemd/system", "/etc/firewall/firewall.conf"):
            self.assertIn(p, paths)


TCP = """  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode
   0: 0100007F:1F90 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000        0 1 1
   1: 0100007F:22B8 0100007F:C350 01 00000000:00000000 00:00000000 00000000  1000        0 2 1
"""
TCP6 = """  sl  local_address                         remote_address                        st
   0: 00000000000000000000000001000000:0050 00000000000000000000000000000000:0000 0A 0
"""
ROUTE = """Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT
eth0\t00000000\t010011AC\t0003\t0\t0\t0\t00000000\t0\t0\t0
eth0\t000011AC\t00000000\t0001\t0\t0\t0\t0000FFFF\t0\t0\t0
"""


class TcpTests(unittest.TestCase):
    def test_proc_net_tcp(self):
        rows = probe.parse_proc_net_tcp(TCP)
        self.assertEqual(rows[0]["local"], "127.0.0.1:8080")
        self.assertEqual(rows[0]["state"], "LISTEN")
        self.assertEqual(rows[1]["remote"], "127.0.0.1:50000")
        self.assertEqual(rows[1]["state"], "ESTABLISHED")
        r6 = probe.parse_proc_net_tcp(TCP6)
        self.assertEqual(r6[0]["local"], "::1:80")
        self.assertEqual(r6[0]["state"], "LISTEN")

    def test_gateway(self):
        self.assertEqual(probe.parse_default_gateway(ROUTE), "172.17.0.1")
        self.assertIsNone(probe.parse_default_gateway("Iface\tDestination\n"))

    def test_connect_scan(self):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        open_port = srv.getsockname()[1]
        tmp = socket.socket()
        tmp.bind(("127.0.0.1", 0))
        closed_port = tmp.getsockname()[1]
        tmp.close()
        try:
            res = {r["port"]: r["state"] for r in probe.connect_scan(["127.0.0.1"], [open_port, closed_port], 0.5)}
        finally:
            srv.close()
        self.assertEqual(res[open_port], "open")
        self.assertEqual(res[closed_port], "refused")


class RouteTests(unittest.TestCase):
    def setUp(self):
        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}")
                code = {"/hook": 400, "/stop": 401, "/__stop": 200, "/forbid": 403}.get(self.path, 404)
                data = json.dumps({"got": body}).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                pass
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_classification(self):
        body = json.dumps({"sinkaudit_probe": True}).encode()
        got = {p: probe.probe_route("POST", self.base + p, body)["class"] for p in ("/hook", "/stop", "/__stop", "/forbid", "/nope")}
        self.assertEqual(got, {"/hook": "reached_unauthenticated", "/stop": "refused_auth", "/__stop": "accepted",
                               "/forbid": "refused_auth", "/nope": "absent"})

    def test_default_body_is_the_inert_marker(self):
        r = probe.probe_route("POST", self.base + "/__stop", json.dumps({"sinkaudit_probe": True}).encode())
        self.assertIn("sinkaudit_probe", r["response"])

    def test_unreachable(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        r = probe.probe_route("POST", f"http://127.0.0.1:{port}/hook", b"{}", timeout=1)
        self.assertEqual(r["class"], "unreachable")

    def test_classify_status(self):
        self.assertEqual(probe.classify_status(None), "unreachable")
        self.assertEqual(probe.classify_status(204), "accepted")
        self.assertEqual(probe.classify_status(422), "reached_unauthenticated")
        self.assertEqual(probe.classify_status(503), "other")
        self.assertEqual(probe.classify_status(200, '{"registered": false, "error": "remote authentication required"}'),
                         "refused_in_body")
        self.assertEqual(probe.classify_status(200, '{"recorded": true}'), "accepted")
        self.assertEqual(probe.classify_status(200, '{"allow": false}'), "accepted")  # a DENY row is still chained


class MainTests(unittest.TestCase):
    def test_runs_and_writes_json(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "p.json")
            self.assertEqual(probe.main(["--out", out, "--label", "unit", "--timeout", "0.2"]), 0)
            with open(out) as f:
                doc = json.load(f)
        self.assertEqual(doc["probe_version"], probe.PROBE_VERSION)
        self.assertEqual(len(doc["authority"]), len(probe.AUTHORITY_REGISTRY))
        self.assertIn("effective", doc["status"]["caps"])


if __name__ == "__main__":
    unittest.main()
