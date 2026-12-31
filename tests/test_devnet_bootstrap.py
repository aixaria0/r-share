import unittest
from unittest.mock import patch

from harness import preflight
from tools.check_faucet_receipts import EXPECTED, missing_receipts


class BootstrapTests(unittest.TestCase):
    healthy = {"latestBlockNumber": 3, "acceptsDeploys": True}

    def test_health_is_not_finality(self):
        with patch.object(preflight.node, "http_json", side_effect=[self.healthy, {}]):
            self.assertEqual(preflight.devnet_ready(require_finalized=True),
                             (False, "finalized block has no blockHash"))

    def test_finality_refusal(self):
        with patch.object(preflight.node, "http_json", side_effect=[self.healthy, RuntimeError("no fringe")]):
            self.assertFalse(preflight.devnet_ready(require_finalized=True)[0])

    def test_finality_ready(self):
        with patch.object(preflight.node, "http_json", side_effect=[self.healthy, {"blockHash": "test"}]) as request:
            self.assertTrue(preflight.devnet_ready(require_finalized=True)[0])
            self.assertTrue(request.call_args.args[1].endswith("/api/last-finalized-block"))

    def test_existing_health_gate(self):
        with patch.object(preflight.node, "http_json", return_value=self.healthy) as request:
            self.assertTrue(preflight.devnet_ready()[0])
            self.assertEqual(request.call_count, 1)

    def test_funding_is_fail_closed(self):
        self.assertEqual(set(missing_receipts({})), EXPECTED)
        keys = {name: {"funded": True} for name in EXPECTED}
        keys["deployer"] = {}
        self.assertEqual(missing_receipts(keys), [])
        keys["admin1"]["funded"] = 1
        self.assertEqual(missing_receipts(keys), ["admin1"])
        del keys["admin1"]
        self.assertEqual(missing_receipts(keys), ["admin1"])


if __name__ == "__main__":
    unittest.main()
