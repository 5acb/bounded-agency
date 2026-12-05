import json
import stat
import tempfile
import unittest
from pathlib import Path

from toolkit.bedc.remote.start_enforcer import GRID_HOSTS, create_run_files
from toolkit.dogfood.enforcer import remote_push_failure, validate_bind_hosts
from urllib.error import HTTPError
from io import BytesIO


class GridEnforcerSetupTests(unittest.TestCase):
    def test_exact_grid_bind_set_and_wildcard_guard(self):
        self.assertEqual(validate_bind_hosts(GRID_HOSTS), GRID_HOSTS)
        for address in ("0.0.0.0", "::", "*"):
            with self.assertRaisesRegex(ValueError, "--allow-wildcard"):
                validate_bind_hosts([address])
            expected = "0.0.0.0" if address == "*" else address
            self.assertEqual(validate_bind_hosts([address], allow_wildcard=True), [expected])
        self.assertEqual(validate_bind_hosts(["[::1]"]), ["::1"])

    def test_run_files_create_fresh_mode_600_token_and_scratch_paths(self):
        source_policy = Path("toolkit/dogfood/policy.json")
        with tempfile.TemporaryDirectory() as directory:
            policy, records, workdir, token_file, token = create_run_files(directory, source_policy)
            self.assertEqual(json.loads(policy.read_text()), json.loads(source_policy.read_text()))
            self.assertTrue(records.exists())
            self.assertTrue(workdir.is_dir())
            self.assertEqual(stat.S_IMODE(token_file.stat().st_mode), 0o600)
            self.assertEqual(token_file.read_text().strip(), token)
            with self.assertRaises(FileExistsError):
                create_run_files(directory, source_policy)

    def test_push_http_errors_retain_endpoint_and_response_body(self):
        body = b'{"outcome":"PARTITION_DROP","detail":"injected partition"}'
        error = HTTPError("http://127.0.0.1:18791/ssf/push", 503, "Service Unavailable", {}, BytesIO(body))
        record = remote_push_failure("exec-a", "http://127.0.0.1:18791/ssf/push", error)
        self.assertEqual(record["outcome"], "PARTITION_DROP")
        self.assertEqual(record["endpoint"], "http://127.0.0.1:18791/ssf/push")
        self.assertEqual(record["body"], body.decode())
        self.assertNotIn("error", record)

        unauthorized = HTTPError("http://host/ssf/push", 401, "Unauthorized", {}, BytesIO(b"wrong endpoint"))
        record = remote_push_failure("exec-a", "http://host/ssf/push", unauthorized)
        self.assertEqual(record["outcome"], "HTTP_ERROR")
        self.assertEqual(record["body"], "wrong endpoint")
        self.assertIn("401", record["error"])


if __name__ == "__main__":
    unittest.main()
