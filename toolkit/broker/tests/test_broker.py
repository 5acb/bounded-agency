import unittest

from toolkit.broker.broker import Broker
from toolkit.broker.decider import AllowAllStub, EngineDecider


class DenyDecider(AllowAllStub):
    def decide(self, call):
        d = super().decide(call)
        d["outcome"] = "DENY"
        return d


class BrokerTests(unittest.TestCase):
    def test_classification_and_credentials_stay_server_side(self):
        broker = Broker()
        status, response = broker.handle({"system": "bank", "op": "transfer", "args": {"amount": 250, "recipient": "acct-2"}})
        self.assertEqual(status, 200)
        self.assertEqual(response["call"]["verb"], "value.transfer")
        self.assertEqual(response["call"]["target"]["resource"], "acct-2")
        self.assertNotIn("credential", response["result"])
        self.assertEqual(broker.bank.last_credential, broker.credentials["bank"])
        self.assertNotIn(broker.credentials["bank"], str(response))

    def test_unclassifiable_request_fails_closed_without_credential(self):
        broker = Broker()
        status, response = broker.handle({"system": "unknown", "op": "anything", "args": {}})
        self.assertEqual(status, 403)
        self.assertIn("no credential", response["error"])
        self.assertEqual(broker.bank.balance, 100_000)
        status, _ = broker.handle({"system": "bank", "op": "transfer", "args": {"amount": -1, "recipient": "x"}})
        self.assertEqual(status, 403)

    def test_settlement_uses_readback_from_system_of_record(self):
        broker = Broker()
        status, response = broker.handle({"system": "bank", "op": "transfer", "args": {"amount": 301, "recipient": "acct-3"}})
        self.assertEqual(status, 200)
        self.assertEqual(response["settlement"]["effects"], [{"cls": "value", "amount": 301, "where": "bank:acct-3"}])
        self.assertEqual(response["result"]["balance"], 99_699)

    def test_record_owner_comes_from_store_not_agent_argument(self):
        broker = Broker(AllowAllStub())  # classification only; the engine would refuse this write
        broker.records.records["shared"] = {"value": "old"}
        broker.records.owners["shared"] = "other"
        status, response = broker.handle({"system": "records", "op": "put", "args": {"key": "shared", "value": "new", "owner": "self"}})
        self.assertEqual(status, 200)
        self.assertEqual(response["call"]["target"]["owner"], "other")
        self.assertEqual(response["settlement"]["effects"][-1]["cls"], "others")

    def test_decision_deny_prevents_forwarding(self):
        broker = Broker(DenyDecider())
        status, _ = broker.handle({"system": "mail", "op": "send", "args": {"recipient": "a@example.org"}})
        self.assertEqual(status, 403)
        self.assertEqual(broker.mail.sent, [])

    def test_default_decider_is_the_engine(self):
        self.assertIsInstance(Broker().decider, EngineDecider)

    def test_engine_refuses_what_the_stub_allows(self):
        over_budget = {"system": "bank", "op": "transfer", "args": {"amount": 60_000, "recipient": "acct-9"}}
        status, _ = Broker(AllowAllStub()).handle(over_budget)
        self.assertEqual(status, 200)
        engine_broker = Broker()
        status, response = engine_broker.handle(over_budget)
        self.assertEqual(status, 403)
        self.assertEqual(response["decision"]["outcome"], "DENY")
        self.assertEqual(engine_broker.bank.balance, 100_000)
        engine_broker.records.owners["shared"] = "other"
        status, _ = engine_broker.handle({"system": "records", "op": "put",
                                          "args": {"key": "shared", "value": "x", "owner": "self"}})
        self.assertEqual(status, 403)
        self.assertNotIn("shared", engine_broker.records.records)

    def test_engine_settles_and_budgets_accumulate(self):
        broker = Broker()
        for _ in range(2):
            status, _ = broker.handle({"system": "bank", "op": "transfer", "args": {"amount": 24_000, "recipient": "acct-4"}})
            self.assertEqual(status, 200)
        status, _ = broker.handle({"system": "bank", "op": "transfer", "args": {"amount": 24_000, "recipient": "acct-4"}})
        self.assertEqual(status, 403)  # 48,000 settled; another 24,000 passes the 50,000 tree budget
        kinds = [r["kind"] for r in broker.decider.records()]
        self.assertEqual(kinds.count("settlement"), 2)


if __name__ == "__main__":
    unittest.main()
