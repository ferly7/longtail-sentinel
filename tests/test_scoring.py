import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from longtail_sentinel.demo_data import demo_pools, demo_solana_verification
from longtail_sentinel.scoring import score_candidate


class ScoringTests(unittest.TestCase):
    def test_demo_healthy_is_watch_or_review(self):
        pool = demo_pools()[0]
        verdict = score_candidate(pool, {"gt_score": 82}, demo_solana_verification("DEMO"))
        self.assertIn(verdict["label"], {"WATCH", "REVIEW"})
        self.assertGreaterEqual(verdict["score"], 65)
        self.assertFalse(verdict["flags"])

    def test_demo_risky_is_avoid(self):
        pool = demo_pools()[1]
        verdict = score_candidate(pool, {"gt_score": 20}, demo_solana_verification("RISK"))
        self.assertEqual(verdict["label"], "AVOID")
        self.assertTrue(any("Mint authority" in flag for flag in verdict["flags"]))

    def test_missing_data_is_explicit(self):
        pool = {
            "pool_created_at": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(),
            "transactions_24h": {},
        }
        verdict = score_candidate(pool)
        self.assertEqual(verdict["label"], "INSUFFICIENT_DATA")
        self.assertIn("liquidity", verdict["missing_data"])


if __name__ == "__main__":
    unittest.main()
