import unittest
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import mock

from toolkit.dogfood import container
from toolkit.dogfood.container import _name, render_agent_run, render_network_create, render_proxy_run


class DockerCommandTests(unittest.TestCase):
    def test_network_and_proxy_commands_isolate_agent_behind_internal_proxy(self):
        # loopback (19 Nov): no host address on the agent network, so host services on 0.0.0.0 are unreachable
        self.assertEqual(render_network_create("run-net"), ["network", "create", "--internal", "-o",
                         "com.docker.network.bridge.inhibit_ipv4=true", "run-net"])
        proxy = " ".join(render_proxy_run(name="proxy", network="run-net",
                                           enforcer_upstream="http://host.docker.internal:1234"))
        self.assertIn("--network run-net", proxy)
        self.assertIn("--network-alias proxy.dogfood", proxy)
        self.assertIn("DOGFOOD_ENFORCER_UPSTREAM=http://host.docker.internal:1234", proxy)
        # Linux Engine does not resolve host.docker.internal without this entry (19 Nov 2026).
        self.assertIn("--add-host host.docker.internal:host-gateway", proxy)

    def test_enforcer_binds_bridge_gateway_on_linux_and_loopback_elsewhere(self):
        self.assertEqual(container.enforcer_bind_host("darwin"), "127.0.0.1")
        self.assertEqual(container.enforcer_bind_host("linux", gateway="172.17.0.1"), "172.17.0.1")
        with self.assertRaises(RuntimeError):
            container.enforcer_bind_host("linux", gateway="")

    def test_run_names_include_tree_and_path_hash(self):
        first = _name(Path("/tmp/run-a"), "proxy", "tree-1")
        second = _name(Path("/tmp/run-b"), "proxy", "tree-1")
        third = _name(Path("/tmp/run-a"), "agent", "tree-2")
        self.assertIn("tree-1", first)
        self.assertNotEqual(first, second)
        self.assertNotEqual(first, third)

    def test_proxy_image_uses_named_nonroot_confdir(self):
        dockerfile = Path(__file__).resolve().parents[1] / "images" / "proxy" / "Dockerfile"
        source = dockerfile.read_text()
        self.assertIn("USER mitmproxy", source)
        self.assertIn("confdir=/home/mitmproxy/.mitmproxy", source)
        self.assertIn("connection_strategy=lazy", source)
        self.assertIn("rawtcp=false", source)  # 24 Nov review: no raw TCP relay inside CONNECT

    def test_mount_sources_and_exec_workdir_resolve_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            real = root / "real"; real.mkdir()
            alias = root / "alias"; alias.symlink_to(real, target_is_directory=True)
            args = render_agent_run(name="agent", network="run-net", workdir=alias,
                                    repo=root, codex_state=alias, opencode_state=alias,
                                    ca_path=root / "ca.pem", env={})
            self.assertIn(f"{real}:{real}:rw", args)
            self.assertIn(f"{root}:{root}:ro", args)
            self.assertIn(f"{real}:/run/dogfood/codex-seed:ro", args)
            with mock.patch.object(container, "_docker", return_value=SimpleNamespace(returncode=0)) as docker:
                class Response:
                    def __init__(self, body): self.body = body
                    def read(self): return self.body
                class Opener:
                    def open(self, request, timeout):
                        if isinstance(request, str): return Response(b'{"epoch":1}')
                        return Response(b'{"registered":true}')
                with mock.patch("urllib.request.build_opener", return_value=Opener()):
                    container.exec_(SimpleNamespace(cmd=["pwd"], epoch=None), root,
                        {"workdir": str(alias), "env": {"DOGFOOD_TREE_ROOT":"tree",
                         "DOGFOOD_LAUNCHER":"trusted", "DOGFOOD_EPOCH":"0"},
                         "enforcer":{"port":1234}, "agent":"agent"}, launcher_token="token")
            self.assertEqual(docker.call_args.args[1:4], ("-w", str(real), "-e"))

    def test_agent_command_contains_hardening_and_required_mounts(self):
        args = render_agent_run(name="agent", network="run-net", workdir="/work/project",
                                repo="/checkout/main", codex_state="/run/codex", opencode_state="/run/open",
                                ca_path="/run/ca.pem", env={"DOGFOOD_ENFORCER": "http://enforcer.dogfood"})
        rendered = " ".join(args)
        for token in ("--network run-net", "--cap-drop ALL", "--security-opt no-new-privileges",
                      "--user 1000:1000", "--read-only", "--tmpfs /tmp:",
                      "/work/project:/work/project:rw", "/checkout/main:/checkout/main:ro",
                      "/run/codex:/run/dogfood/codex-seed:ro", "agent-codex:/home/node/.codex:rw",
                      "agent-opencode:/home/node/.local/share:rw",
                      "agent-opencode-state:/home/node/.local/state:rw",
                      "agent-opencode-config:/home/node/.config:rw",
                      "/run/ca.pem:/run/mitmproxy/mitmproxy-ca-cert.pem:ro", "exec sleep infinity"):
            self.assertIn(token, rendered)
        for forbidden in ("docker.sock", "--network host"):
            self.assertNotIn(forbidden, rendered)


if __name__ == "__main__": unittest.main()
