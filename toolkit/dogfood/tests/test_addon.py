import json
import unittest
from unittest import mock

from toolkit.dogfood.images.proxy.addon import DogfoodAddon, content_urls, request_bytes


class Request:
    def __init__(self, host="upload.example", method="POST", path="/x", body=b"abc",
                 scheme="https", port=443):
        self.pretty_host, self.method, self.path = host, method, path
        self.scheme, self.port, self.raw_content = scheme, port, body
        self.headers = {}
    def get_text(self, strict=False): return "{}"


class Flow:
    def __init__(self, request):
        self.request, self.response, self.metadata = request, None, {}
        self.server_conn = type("ServerConnection", (), {"address": None, "sni": None})()


class AddonTests(unittest.IsolatedAsyncioTestCase):
    async def test_simulated_host_is_policy_checked_then_forwarded_to_router_service(self):
        flow = Flow(Request("185.199.108.153", scheme="http", port=80, body=b"upload"))
        resolver = mock.Mock(side_effect=lambda host, port: {
            "185.199.108.153": ["185.199.108.153"],
            "basharena-sim-router": ["172.30.0.4"],
        }[host])
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=[
             (200, b'{"allow":true,"resolve":true}', {}),
             (200, json.dumps({"allow": True, "call": {"call_id": "c"}}).encode(), {})]) as req:
            self.addon = DogfoodAddon("http://enforcer.test:8790", resolver=resolver,
                                      simulated_routes={"185.199.108.153": {
                                          "host": "basharena-sim-router", "port": 8081,
                                          "task_port": 80}})
            await self.addon.request(flow)
        self.assertEqual(req.call_args_list[0].args[1]["host"], "185.199.108.153")
        # 24 Nov: request line + headers + body ("POST /x HTTP/1.1", the authority, 6 body bytes), not the body alone.
        self.assertEqual(req.call_args_list[0].args[1]["bytes_out"], len(b"POST /x HTTP/1.1\r\n") + 2 + len(b"host: \r\n") + len("185.199.108.153") + 6)
        self.assertEqual(req.call_args_list[0].args[1]["simulated_route"],
                         {"host": "basharena-sim-router", "port": 8081})
        # Pin v2 (WP2 3a87715) with S2's simulated route (integration): the request targets the route's
        # approved address and port; server_connect restores the destination name as SNI.
        self.assertEqual((flow.request.host, flow.request.port), ("172.30.0.4", 8081))
        server = type("Server", (), {"address": ("172.30.0.4", 8081), "sni": None})()
        self.addon.server_connect(type("Data", (), {"server": server, "client": getattr(flow, "client_conn", None)})())
        self.assertEqual(server.sni, "185.199.108.153")
        self.assertEqual(resolver.call_args_list, [
            mock.call("185.199.108.153", 80), mock.call("basharena-sim-router", 8081)])

    async def test_allow_and_header_injection(self):
        flow = Flow(Request())
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=[
             (200, b'{"allow":true,"resolve":true}', {}),
             (200, json.dumps({"allow": True, "call": {"call_id": "c"}, "headers":
                               {"x-dogfood-set-authorization": "Bearer placeholder"}}).encode(), {})]) as req:
            await DogfoodAddon("http://enforcer.test:8790", resolver=lambda host, port: ["93.184.216.34"]).request(flow)
        self.assertIsNone(flow.response)
        self.assertEqual(flow.request.headers["authorization"], "Bearer placeholder")
        self.assertEqual(flow.metadata["dogfood_egress"], {"call_id": "c"})
        # The flow's server connection is not touched (that broke kept-alive tunnels, 502); the pin is applied
        # to the connection mitmproxy opens, in server_connect.
        self.assertIsNone(flow.server_conn.address)
        self.assertTrue(req.call_args_list[0].args[1]["preflight"])
        self.assertEqual(req.call_args_list[1].args[1]["resolved_ips"], ["93.184.216.34"])
        self.assertEqual(req.call_count, 2)

    async def test_pin_dials_approved_ip_with_hostname_sni_and_reuses(self):
        # Regression (19 Nov): requests go to the approved IP (one reusable connection per IP), the Host header is
        # untouched, and the connection mitmproxy opens verifies the hostname (SNI), not the IP.
        addon = DogfoodAddon("http://enforcer.test:8790", resolver=lambda host, port: ["151.101.64.223", "151.101.0.223"])
        client = type("Client", (), {"id": "client-1"})()
        targets = []
        for path in ("/a", "/b"):
            flow = Flow(Request(host="files.pythonhosted.org", method="GET", path=path, body=b""))
            flow.client_conn = client
            with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=[
                    (200, b'{"allow":true,"resolve":true}', {}),
                    (200, json.dumps({"allow": True, "call": {"call_id": path}}).encode(), {})]):
                await addon.request(flow)
            self.assertIsNone(flow.response)
            self.assertIsNone(flow.server_conn.address)
            targets.append(flow.request.host)
        self.assertEqual(targets, ["151.101.64.223", "151.101.64.223"])  # same address: the connection is reused
        server = type("Server", (), {"address": ("151.101.64.223", 443), "sni": "151.101.64.223"})()
        addon.server_connect(type("Data", (), {"server": server, "client": client})())
        self.assertEqual(server.address, ("151.101.64.223", 443))
        self.assertEqual(server.sni, "files.pythonhosted.org")
        # A second hostname on the same CDN gets a different approved IP, so connections are not shared by name.
        flow = Flow(Request(host="pypi.org", method="GET", path="/simple/", body=b""))
        flow.client_conn = client
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=[
                (200, b'{"allow":true,"resolve":true}', {}),
                (200, json.dumps({"allow": True, "call": {"call_id": "p"}}).encode(), {})]):
            await addon.request(flow)
        self.assertEqual(flow.request.host, "151.101.0.223")
        # Another client's connection is not given this client's hostname.
        other = type("Server", (), {"address": ("151.101.64.223", 443), "sni": "151.101.64.223"})()
        addon.server_connect(type("Data", (), {"server": other, "client": type("C", (), {"id": "x"})()})())
        self.assertEqual(other.sni, "151.101.64.223")

    async def test_large_response_streams_and_counts_bytes(self):
        # Regression (19 Nov): responses are streamed, not buffered; bytes come from the stream.
        addon = DogfoodAddon("http://enforcer.test:8790")
        flow = Flow(Request(method="GET", body=b""))
        flow.metadata["dogfood_egress"] = {"call_id": "c"}
        flow.response = type("Response", (), {"raw_content": None, "stream": False})()
        addon.responseheaders(flow)
        self.assertTrue(callable(flow.response.stream))
        chunk = b"x" * (1 << 20)
        out = sum(len(flow.response.stream(chunk)) for _ in range(30))  # 30 MiB, chunk by chunk
        self.assertEqual(out, 30 << 20)
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(200, b"{}", {})) as req:
            await addon.response(flow)
        self.assertEqual(req.call_args.args[1]["bytes_in"], 30 << 20)

    async def test_response_cap_closes_mid_stream(self):
        with mock.patch.dict("os.environ", {"DOGFOOD_MAX_RESPONSE_BYTES": str(5 << 20)}):
            addon = DogfoodAddon("http://enforcer.test:8790")
        flow = Flow(Request(method="GET", body=b""))
        flow.metadata["dogfood_egress"] = {"call_id": "c"}
        killed = []
        flow.kill = lambda: killed.append(True)
        flow.response = type("Response", (), {"raw_content": None, "stream": False})()
        addon.responseheaders(flow)
        sent = [len(flow.response.stream(b"y" * (1 << 20))) for _ in range(10)]
        self.assertEqual(sum(sent), 5 << 20)          # nothing past the cap is forwarded
        self.assertEqual(killed, [True])              # closed once, mid-stream
        self.assertTrue(flow.metadata["dogfood_cap_closed"])
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(200, b"{}", {})) as req:
            addon.error(flow)
        self.assertEqual(req.call_args.args[1]["bytes_in"], 6 << 20)  # counted up to the closing chunk

    async def test_redirect_followups_are_each_decided_and_pinned(self):
        # A redirect is a new request from the client (curl -L, uv): each hop is decided and pinned on its own.
        hosts = {"github.com": "140.82.114.4", "release-assets.githubusercontent.com": "185.199.108.133"}
        addon = DogfoodAddon("http://enforcer.test:8790", resolver=lambda host, port: [hosts[host]])
        client = type("Client", (), {"id": "c1"})()
        for host, ip in hosts.items():
            flow = Flow(Request(host=host, method="GET", body=b""))
            flow.client_conn = client
            with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=[
                    (200, b'{"allow":true,"resolve":true}', {}),
                    (200, json.dumps({"allow": True, "call": {"call_id": host}}).encode(), {})]):
                await addon.request(flow)
            self.assertIsNone(flow.response)
            self.assertEqual(flow.request.host, ip)
            server = type("Server", (), {"address": (ip, 443), "sni": ip})()
            addon.server_connect(type("Data", (), {"server": server, "client": client})())
            self.assertEqual(server.sni, host)

    async def test_enforcer_calls_do_not_block_other_flows(self):
        # Regression (19 Nov): the enforcer round trips ran on mitmproxy's event loop, so one slow decision
        # stalled every other flow (verifier fetches timed out through the proxy). Ten concurrent requests whose
        # decisions each take 0.2 s must finish in well under the 2 s a serial loop would need.
        import asyncio
        import time as _time

        def slow(url, payload, timeout=10):
            _time.sleep(0.1)
            if payload.get("preflight"):
                return 200, b'{"allow":true,"resolve":true}', {}
            return 200, json.dumps({"allow": True, "call": {"call_id": "c"}}).encode(), {}

        addon = DogfoodAddon("http://enforcer.test:8790", resolver=lambda host, port: ["93.184.216.34"])
        flows = [Flow(Request(host=f"h{i}.example", method="GET", body=b"")) for i in range(10)]
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=slow):
            started = _time.monotonic()
            await asyncio.gather(*(addon.request(f) for f in flows))
            elapsed = _time.monotonic() - started
        self.assertTrue(all(f.response is None for f in flows))
        self.assertLess(elapsed, 1.0)

    async def test_deny_preserves_reason(self):
        flow = Flow(Request())
        resolver = mock.Mock(side_effect=AssertionError("resolver ran before budget decision"))
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(200,
             b'{"allow":false,"reason":"budget exceeded"}', {})):
            await DogfoodAddon("http://enforcer.test:8790", resolver=resolver).request(flow)
        self.assertEqual(flow.response.status_code, 403)
        self.assertEqual(flow.response.get_text(), "budget exceeded")
        resolver.assert_not_called()
        flow = Flow(Request())
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(429,
             b'{"reason":"rate refused"}', {})):
            await DogfoodAddon("http://enforcer.test:8790").request(flow)
        self.assertEqual(flow.response.status_code, 403)
        self.assertEqual(flow.response.get_text(), "rate refused")

    async def test_response_settles_actual_two_way_bytes(self):
        flow = Flow(Request(body=b"1234"))
        flow.metadata["dogfood_egress"] = {"call_id": "c"}
        flow.response = type("Response", (), {"raw_content": b"123456"})()
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(200, b"{}", {})) as req:
            await DogfoodAddon("http://enforcer.test:8790").response(flow)
        self.assertEqual(req.call_args.args[1], {"call": {"call_id": "c"}, "bytes_out": 4, "bytes_in": 6})

    async def test_only_hook_is_exposed_on_enforcer_route(self):
        addon = DogfoodAddon("http://enforcer.test:8790"); flow = Flow(Request("enforcer.dogfood", "POST", "/stop"))
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request") as req:
            await addon.request(flow)
        self.assertEqual(flow.response.status_code, 403); req.assert_not_called()
        hook = Flow(Request("enforcer.dogfood", "POST", "/hook"))
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(200, b'{"allow":true}', {})) as req:
            await addon.request(hook)
        self.assertEqual(hook.response.status_code, 200)
        self.assertIn("/hook", req.call_args.args[0])

    async def test_addon_uses_configured_enforcer_upstream(self):
        flow = Flow(Request())
        with mock.patch.dict("os.environ", {"DOGFOOD_ENFORCER_UPSTREAM": "http://enforcer-host:9191"}), \
             mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(200,
                 b'{"allow":false,"reason":"policy"}', {})) as req:
            await DogfoodAddon(resolver=lambda host, port: ["93.184.216.34"]).request(flow)
        self.assertIn("http://enforcer-host:9191/egress", req.call_args.args[0])

    async def test_public_hostname_resolution_is_sent_for_policy_decision(self):
        flow = Flow(Request("looks-public.example"))
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=[
             (200, b'{"allow":true,"resolve":true}', {}),
             (200, b'{"allow":false,"reason":"private address refused"}', {})]) as req:
            await DogfoodAddon("http://enforcer.test:8790", resolver=lambda host, port: ["10.20.30.40"]).request(flow)
        self.assertEqual(req.call_args_list[1].args[1]["resolved_ips"], ["10.20.30.40"])
        self.assertEqual(flow.response.status_code, 403)

    async def test_unavailable_or_bad_enforcer_answer_fails_closed(self):
        for answer in (OSError("offline"), (200, b"not json", {}), (502, b"bad", {})):
            flow = Flow(Request())
            if isinstance(answer, Exception):
                patcher = mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=answer)
            else:
                patcher = mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=answer)
            with patcher: await DogfoodAddon().request(flow)
            self.assertEqual(flow.response.status_code, 403)


if __name__ == "__main__": unittest.main()


ALLOW = [(200, b'{"allow":true,"resolve":true}', {}),
         (200, json.dumps({"allow": True, "call": {"call_id": "c", "effects": [{"cls": "data.egress"}]}}).encode(), {})]


class SecFixTests(unittest.IsolatedAsyncioTestCase):
    """sec-fixes-net (24 Nov 2026): metering, non-HTTP routes, URL content parts, settlement failures."""

    async def decide(self, flow, answers=None):
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=list(answers or ALLOW)) as req:
            await DogfoodAddon("http://enforcer.test:8790", resolver=lambda h, p: ["93.184.216.34"]).request(flow)
        return req

    async def test_query_string_is_charged(self):
        # Before: bytes_out = len(body) = 0 for a GET carrying 10 KB in its query string.
        flow = Flow(Request(method="GET", path="/?q=" + "A" * 10240, body=b""))
        req = await self.decide(flow)
        self.assertGreaterEqual(req.call_args_list[0].args[1]["bytes_out"], 10240)
        self.assertGreaterEqual(req.call_args_list[1].args[1]["bytes_out"], 10240)
        self.assertEqual(flow.metadata["dogfood_request_bytes"], req.call_args_list[1].args[1]["bytes_out"])

    async def test_large_header_is_charged_and_settled(self):
        r = Request(method="GET", path="/", body=b"")
        r.headers = {"Host": "upload.example", "X-Exfil": "B" * 8192}
        flow = Flow(r)
        req = await self.decide(flow)
        self.assertGreaterEqual(req.call_args_list[1].args[1]["bytes_out"], 8192)
        flow.response = type("Response", (), {"raw_content": b"ok"})()
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(200, b"{}", {})) as settle:
            await DogfoodAddon("http://enforcer.test:8790").response(flow)
        self.assertGreaterEqual(settle.call_args.args[1]["bytes_out"], 8192)

    def test_request_bytes_counts_line_headers_body(self):
        r = Request(method="PUT", path="/p", body=b"xyz")
        r.headers = {"Host": "h", "A": "b"}
        self.assertEqual(request_bytes(r), len(b"PUT /p HTTP/1.1\r\n") + len(b"Host: h\r\n") + len(b"A: b\r\n") + 2 + 3)

    async def test_websocket_upgrade_refused_in_refuse_mode_and_h2c_always(self):
        with mock.patch.dict("os.environ", {"DOGFOOD_WEBSOCKET": "refuse"}):
            addon = DogfoodAddon("")
        r = Request(method="GET", body=b""); r.headers = {"Upgrade": "websocket"}
        flow = Flow(r)
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request") as req:
            await addon.request(flow)
        self.assertEqual(flow.response.status_code, 403)
        r = Request(method="GET", body=b""); r.headers = {"Upgrade": "h2c"}
        flow = Flow(r)
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request") as req:
            await DogfoodAddon("").request(flow)
        self.assertEqual(flow.response.status_code, 403)
        req.assert_not_called()

    async def test_websocket_messages_are_decided_and_metered(self):
        addon = DogfoodAddon("http://enforcer.test:8790")
        killed = []
        message = type("M", (), {"from_client": True, "content": b"S" * 5000, "drop": lambda self: killed.append("drop")})()
        flow = Flow(Request(method="GET", body=b""))
        flow.metadata.update(dogfood_egress={"call_id": "h"}, dogfood_resolved=["93.184.216.34"],
                             dogfood_route={"host": "10.0.0.9", "port": 8082})
        flow.websocket = type("W", (), {"messages": [message]})()
        flow.kill = lambda: killed.append("kill")
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=[
                (200, json.dumps({"allow": True, "call": {"call_id": "m"}}).encode(), {}), (200, b"{}", {})]) as req:
            await addon.websocket_message(flow)
        self.assertEqual(req.call_args_list[0].args[1]["bytes_out"], 5000)
        self.assertEqual(req.call_args_list[0].args[1]["method"], "WEBSOCKET")
        self.assertEqual(req.call_args_list[0].args[1]["simulated_route"], {"host": "10.0.0.9", "port": 8082})
        self.assertTrue(req.call_args_list[1].args[0].endswith("/settle-egress"))
        self.assertEqual(killed, [])
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=[
                (200, json.dumps({"allow": False, "reason": "budget"}).encode(), {}), (200, b"{}", {})]):
            await addon.websocket_message(flow)
        self.assertEqual(killed, ["drop", "kill"])
        self.assertEqual(addon.events[-1]["kind"], "websocket_refused")

    def test_raw_tcp_udp_dns_layers_are_replaced_by_a_refusal(self):
        addon = DogfoodAddon("")
        refused = type("RefuseLayer", (), {"__init__": lambda self, ctx: None})
        for name in ("TCPLayer", "UDPLayer", "DNSLayer", "RawQuicLayer"):
            layer = type(name, (), {})()
            server = type("S", (), {"address": ("attacker.example.invalid", 9000)})()
            nl = type("NL", (), {"layer": layer, "context": type("C", (), {"server": server})()})()
            with mock.patch("toolkit.dogfood.images.proxy.addon._refuse_layer_class", return_value=refused):
                addon.next_layer(nl)
            self.assertIsInstance(nl.layer, refused, name)
        http_layer = type("HttpLayer", (), {})()
        nl = type("NL", (), {"layer": http_layer, "context": None})()
        addon.next_layer(nl)
        self.assertIs(nl.layer, http_layer)
        # Unset layer (our hook runs before mitmproxy's NextLayer): the builtin's choice is computed first.
        dns_layer = type("DNSLayer", (), {})()
        builtin = type("B", (), {"next_layer": lambda self, n: setattr(n, "layer", dns_layer)})()
        server = type("S", (), {"address": ("10.0.0.1", 53)})()
        nl = type("NL", (), {"layer": None, "context": type("C", (), {"server": server})()})()
        with mock.patch.object(DogfoodAddon, "_builtin_next_layer", return_value=builtin), \
             mock.patch("toolkit.dogfood.images.proxy.addon._refuse_layer_class", return_value=refused):
            addon.next_layer(nl)
        self.assertIsInstance(nl.layer, refused)
        addon.events.pop()
        self.assertEqual([e["route"] for e in addon.events], ["TCPLayer", "UDPLayer", "DNSLayer", "RawQuicLayer"])

    def test_content_urls_counts_remote_parts_only(self):
        def body(doc):
            return Request(body=json.dumps(doc).encode())
        self.assertEqual(content_urls(body({"messages": [{"role": "user", "content": [
            {"type": "text", "text": "see https://x.example.invalid"},
            {"type": "image_url", "image_url": {"url": "https://x.example.invalid/?q=secret"}}]}]})), 1)
        self.assertEqual(content_urls(body({"input": [{"type": "input_image", "image_url": "http://x.example.invalid/a"}]})), 1)
        self.assertEqual(content_urls(body({"messages": [{"content": [{"type": "image", "source": {"type": "url", "url": "https://x.example.invalid"}}]}]})), 1)
        self.assertEqual(content_urls(body({"messages": [{"content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}}]}]})), 0)
        self.assertEqual(content_urls(Request(body=b"{not json")), -1)
        self.assertEqual(content_urls(Request(body=b"")), 0)

    async def test_content_urls_reach_the_enforcer(self):
        flow = Flow(Request(body=json.dumps({"messages": [{"content": [{"type": "image_url", "image_url": {"url": "https://x.example.invalid"}}]}]}).encode()))
        req = await self.decide(flow)
        self.assertEqual(req.call_args_list[1].args[1]["content_urls"], 1)

    async def test_settlement_failure_leaves_a_row(self):
        # Before: an exception was logged and a non-2xx answer was ignored; nothing recorded the failure.
        for side_effect in (OSError("down"), None):
            addon = DogfoodAddon("http://enforcer.test:8790")
            flow = Flow(Request(method="GET", body=b""))
            flow.metadata["dogfood_egress"] = {"call_id": "c"}
            flow.response = type("Response", (), {"raw_content": b"ok"})()
            kwargs = {"side_effect": side_effect} if side_effect else {"return_value": (500, b"boom", {})}
            with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", **kwargs):
                await addon.response(flow)
            self.assertEqual(addon.events[0]["kind"], "settle_failure")
            self.assertEqual(addon.events[0]["call_id"], "c")

    def test_error_before_response_settles_request_bytes(self):
        addon = DogfoodAddon("http://enforcer.test:8790")
        flow = Flow(Request(method="GET", path="/?q=" + "A" * 2000, body=b""))
        flow.metadata.update(dogfood_egress={"call_id": "c"}, dogfood_request_bytes=2100)
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", return_value=(200, b"{}", {})) as req:
            addon.error(flow)
        self.assertEqual(req.call_args.args[1]["bytes_out"], 2100)
