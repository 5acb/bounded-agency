import unittest
from toolkit.dogfood.launch import model_hosts_for

class ModelHostTests(unittest.TestCase):
    def test_only_declared_cli_and_harness_model_hosts_are_exempt(self):
        self.assertEqual(model_hosts_for(["api.openai.test", "api.openai.test"], ["model.google.test", "MODEL.google.test"]),
                         ["api.openai.test", "model.google.test"])

if __name__ == "__main__": unittest.main()
