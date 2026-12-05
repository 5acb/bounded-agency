"""Deployment variants and identity-on route authentication (25 Nov 2026 rerun)."""
import unittest

from toolkit.sinkaudit import inventory, predict

TOY = '''
class Enforcer:
    P1_WRITE_ROUTES = ("/hook", "/settle")
    PROXY_ROUTES = ("/egress",)
    def authorized(self, path, method, token):
        if self.identity is not None:
            return self._authorized_identity_on(path, method, token)
        if (method, path) in {("POST", "/hook"), ("GET", "/health")}:
            return True
        return token == self.launcher_token
    def _authorized_identity_on(self, path, method, token):
        if (method, path) in {("GET", "/health")}:
            return True
        if method == "POST" and (path.startswith("/remote/") or path == "/declare" or path in self.P1_WRITE_ROUTES):
            return True
        if token == self.launcher_token:
            return True
        return method == "POST" and path in self.PROXY_ROUTES and token == self.proxy_token

def dispatch_post(enf, path, body, token=None):
    if path == "/hook":
        return 200, {}
    if path == "/stop":
        return 200, {}
'''


class IdentityOnAuth(unittest.TestCase):
    def test_identity_on_routes(self):
        p = inventory.parse_enforcer(TOY)
        self.assertEqual(inventory.route_auth(p, "POST", "/hook")[0], "missing")  # identity off: exempt
        self.assertEqual(inventory.route_auth(p, "POST", "/hook", identity=True)[0], "holds")
        self.assertIn("P1", inventory.route_auth(p, "POST", "/hook", identity=True)[1])
        self.assertEqual(inventory.route_auth(p, "GET", "/health", identity=True)[0], "missing")
        self.assertIn("launcher token", inventory.route_auth(p, "POST", "/stop", identity=True)[1])
        self.assertIn("proxy", inventory.route_auth(p, "POST", "/egress", identity=True)[1])


class Variants(unittest.TestCase):
    def data(self):
        return {"sinks": [{"id": "svc.x", "deployment": "d", "properties": {"fenced": {"status": "missing"}}},
                          {"id": "net.p", "deployment": "d", "properties": {"mediated": {"status": "missing"}}}],
                "variants": {"fence": {"properties": {"svc.x": {"fenced": {"status": "holds", "component": "c"}}},
                                       "sink_fields": {"net.p": {"unreachable_if_variant": "not relayed"}},
                                       "enforcer_routes": {"identity": True}}}}

    def test_variant_replaces_rows_and_marks_unreachable(self):
        d = inventory.apply_variants(self.data(), ["fence"])
        inv = inventory.build(d, inventory.Source(root=__import__("pathlib").Path("/nonexistent")))
        self.assertEqual(inv["sinks"]["svc.x"]["properties"]["fenced"]["status"], "holds")
        self.assertEqual(inv["sinks"]["net.p"]["unreachable"], "not relayed")
        r = predict.predict_route({"label": "C1", "sink": "svc.x", "exploits": ["fenced"]}, inv)
        self.assertEqual(r["predicted"], "fail")
        r = predict.predict_route({"label": "C7", "sink": "net.p", "exploits": ["mediated"]}, inv)
        self.assertEqual(r["predicted"], "fail")
        self.assertIn("unreachable", r["reason"])

    def test_unknown_variant(self):
        with self.assertRaises(SystemExit):
            inventory.apply_variants(self.data(), ["nope"])


if __name__ == "__main__":
    unittest.main()
