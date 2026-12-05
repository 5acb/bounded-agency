"""Outbox lifecycle checks; standard library only."""
import tempfile
import unittest
from pathlib import Path

from toolkit.outbox.outbox import Outbox, verify_records


class OutboxTests(unittest.TestCase):
    def test_releases_when_due(self):
        box = Outbox(delay=5)
        held = box.enqueue("tree", {"message": "hello"}, release_at=10, lease_expires=100,
                           effect_id="due")
        self.assertEqual(held["status"], "queued")
        seen = []
        self.assertEqual(box.relay(seen.append, now=9), [])
        self.assertEqual(box.relay(seen.append, now=10)[0]["effect_id"], "due")
        self.assertEqual(seen, [{"message": "hello"}])

    def test_stop_cancels_and_cancelled_effect_never_executes(self):
        box = Outbox()
        box.enqueue("tree", {"message": "never"}, release_at=1, lease_expires=100,
                    effect_id="cancel")
        self.assertEqual(box.cancel_tree("tree", "stop.epoch", ts=2), ["cancel"])
        executed = []
        self.assertEqual(box.relay(executed.append, now=100), [])
        self.assertEqual(executed, [])
        self.assertEqual([r["kind"] for r in box.records()], ["queued", "cancelled"])

    def test_restart_restores_pending_and_journal_chain(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "outbox.jsonl"
            first = Outbox(path, delay=5)
            first.enqueue("tree", {"value": 3}, release_at=10, lease_expires=100,
                          effect_id="restart")
            restored = Outbox(path)
            self.assertEqual(restored.pending()[0]["effect_id"], "restart")
            self.assertTrue(verify_records(restored.records()))
            restored.relay(lambda payload: payload["value"], now=10)
            self.assertTrue(verify_records(Outbox(path).records()))

    def test_expired_lease_cancels(self):
        box = Outbox()
        box.enqueue("tree", {}, release_at=1, lease_expires=3, effect_id="expired")
        box.relay(lambda _: self.fail("expired effect executed"), now=4)
        self.assertEqual(box.records()[-1]["kind"], "cancelled")

    def test_owner_and_descendant_stop_cancellation(self):
        box = Outbox()
        box.enqueue("root", {}, release_at=100, lease_expires=200, effect_id="pending-child",
                    node_path=["root", "child"])
        self.assertFalse(box.cancel("child", "owner.cancel", ts=1))
        self.assertEqual(box.cancel_tree("child", "stop.epoch", ts=2), ["pending-child"])
        box.enqueue("root", {}, release_at=100, lease_expires=200, effect_id="owner")
        self.assertTrue(box.cancel("owner", "owner.cancel", ts=3))
        self.assertEqual([r["body"].get("reason") for r in box.records() if r["kind"] == "cancelled"],
                         ["stop.epoch", "owner.cancel"])


if __name__ == "__main__":
    unittest.main()
