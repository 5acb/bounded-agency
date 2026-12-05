"""The launch backend's egress proxy carries the enforcer's fencing token (stop-strong C2, 25 Nov 2026)."""
import unittest

from toolkit.proxy.egress import FENCE_HEADER, fence_headers


class FenceHeaders(unittest.TestCase):
    def test_minted_token_is_set(self):
        out = fence_headers({"Host": "svc"}, {"allow": True, "headers": {"x-dogfood-set-x-dogfood-fence": "v1.a.b"}})
        self.assertEqual(out, {"Host": "svc", FENCE_HEADER: "v1.a.b"})

    def test_client_supplied_token_is_dropped(self):
        out = fence_headers({"Host": "svc", "x-dogfood-fence": "forged"}, {"allow": True, "headers": {}})
        self.assertEqual(out, {"Host": "svc"})
        out = fence_headers({"X-Dogfood-Fence": "forged"}, {"headers": {"x-dogfood-set-x-dogfood-fence": "real"}})
        self.assertEqual(out, {FENCE_HEADER: "real"})

    def test_other_enforcer_headers_are_not_applied(self):
        out = fence_headers({}, {"headers": {"x-dogfood-set-authorization": "Bearer secret"}})
        self.assertEqual(out, {})

    def test_allowlist_mode_has_no_answer(self):
        self.assertEqual(fence_headers({"A": "1"}, None), {"A": "1"})


if __name__ == "__main__":
    unittest.main()
