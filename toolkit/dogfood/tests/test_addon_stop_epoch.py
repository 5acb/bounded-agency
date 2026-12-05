"""The proxy's tree stop marker spares flows decided after the stop (stop-strong, 25 Nov 2026).

Before: `stop_tree` left a permanent marker, so after a stop and a legitimate relaunch at the next epoch every new
flow of the tree was killed on registration (the stack bed's fencing arm saw 257/257 requests disconnected after
the first strong trial). A straggler whose decision began before the stop is still killed.
"""
import json
import time
import unittest
from unittest import mock

from toolkit.dogfood.images.proxy.addon import DogfoodAddon
from toolkit.dogfood.tests.test_addon import Flow, Request


class Killable(Flow):
    def __init__(self, request):
        super().__init__(request)
        self.killed = False

    def kill(self):
        self.killed = True


def answers(tree="tree-a"):
    return [(200, b'{"allow":true,"resolve":true}', {}),
            (200, json.dumps({"allow": True, "call": {"call_id": "c", "tree": {"root_id": tree}}}).encode(), {})]


class StopMarker(unittest.IsolatedAsyncioTestCase):
    async def test_flow_decided_after_the_stop_is_not_killed(self):
        addon = DogfoodAddon("http://enforcer.test", resolver=lambda host, port: ["93.184.216.34"])
        addon.stop_tree("tree-a")
        time.sleep(0.001)
        flow = Killable(Request())
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=answers()):
            await addon.request(flow)
        self.assertFalse(flow.killed, "a flow of the relaunched epoch was killed by the old stop")
        self.assertEqual(len(addon._active), 1)

    async def test_flow_whose_decision_straddles_the_stop_is_killed(self):
        addon = DogfoodAddon("http://enforcer.test", resolver=lambda host, port: ["93.184.216.34"])
        flow = Killable(Request())
        calls = iter(answers())

        def enforcer(*args, **kwargs):
            answer = next(calls)
            if b'"call"' in answer[1]:
                addon.stop_tree("tree-a")  # the stop lands while the flow is being decided
            return answer
        with mock.patch("toolkit.dogfood.images.proxy.addon._json_request", side_effect=enforcer):
            await addon.request(flow)
        self.assertTrue(flow.killed)
        self.assertEqual(addon._active, {})


if __name__ == "__main__":
    unittest.main()
