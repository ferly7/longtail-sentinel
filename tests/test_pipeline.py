import argparse
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from longtail_sentinel.cli import scan, summarize
from longtail_sentinel.coingecko import normalize_pools, normalize_token_info
from longtail_sentinel.demo_data import demo_pools, demo_solana_verification, demo_token_info
from longtail_sentinel.report import render_html, render_text
from longtail_sentinel.scoring import score_candidate
from longtail_sentinel.solana_rpc import concentration_from_amounts


def demo_args(**overrides):
    args = argparse.Namespace(
        demo=True, source="trending", limit=10, no_solana_rpc=False,
        min_liquidity=25_000, label=None,
    )
    for key, value in overrides.items():
        setattr(args, key, value)
    return args


class DemoPipelineTests(unittest.TestCase):
    def test_demo_covers_all_four_labels(self):
        report = scan(demo_args())
        labels = {c["verdict"]["label"] for c in report["candidates"]}
        self.assertEqual(labels, {"WATCH", "REVIEW", "AVOID", "INSUFFICIENT_DATA"})
        self.assertEqual(report["summary"]["candidates_scanned"], 4)
        self.assertEqual(report["summary"]["top_candidate"]["symbol"], "DEMO")

    def test_hard_flag_blocks_watch_even_with_high_score(self):
        pool = [p for p in demo_pools() if p["base_symbol"] == "MID"][0]
        verdict = score_candidate(pool, demo_token_info("MID"), demo_solana_verification("MID"))
        self.assertGreaterEqual(verdict["score"], 72)
        self.assertEqual(verdict["label"], "REVIEW")  # freeze authority flag blocks WATCH

    def test_label_filter_keeps_full_summary(self):
        report = scan(demo_args(label="AVOID"))
        self.assertEqual([c["pool"]["base_symbol"] for c in report["candidates"]], ["RISK"])
        self.assertEqual(report["summary"]["candidates_scanned"], 4)

    def test_missing_solana_verification_is_named(self):
        verdict = score_candidate(demo_pools()[0], {}, {})
        self.assertIn("Solana mint verification", verdict["missing_data"])

    def test_summarize_counts(self):
        report = scan(demo_args())
        summary = summarize(report["candidates"])
        self.assertEqual(sum(summary["by_label"].values()), 4)
        self.assertGreater(summary["total_flags"], 0)

    def test_reports_render_summary_and_escape(self):
        report = scan(demo_args())
        report["candidates"][0]["pool"]["base_symbol"] = "<script>"
        text = render_text(report)
        self.assertIn("Summary: WATCH 1", text)
        html = render_html(report)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn("Method &amp; evidence chain", html)


class NormalizationTests(unittest.TestCase):
    def test_normalize_pools_maps_coingecko_payload(self):
        payload = {
            "data": [{
                "id": "solana_POOL1",
                "attributes": {
                    "address": "POOL1", "name": "ABC / SOL",
                    "base_token_price_usd": "0.5", "reserve_in_usd": "100000",
                    "fdv_usd": "2000000", "market_cap_usd": "1800000",
                    "volume_usd": {"h24": "50000"},
                    "price_change_percentage": {"h1": "1", "h6": "2", "h24": "3"},
                    "transactions": {"h24": {"buys": 10, "sells": 9, "buyers": 8, "sellers": 7}},
                    "pool_created_at": "2026-12-01T00:00:00Z",
                },
                "relationships": {
                    "base_token": {"data": {"id": "solana_MINT1"}},
                    "quote_token": {"data": {"id": "solana_SOL"}},
                    "dex": {"data": {"id": "raydium"}},
                },
            }],
            "included": [
                {"id": "solana_MINT1", "attributes": {"address": "MINT1", "symbol": "ABC", "name": "Abc"}},
                {"id": "solana_SOL", "attributes": {"symbol": "SOL"}},
                {"id": "raydium", "attributes": {"name": "Raydium"}},
            ],
        }
        pools = normalize_pools(payload, "trending_pools", 10)
        self.assertEqual(len(pools), 1)
        self.assertEqual(pools[0]["base_mint"], "MINT1")
        self.assertEqual(pools[0]["liquidity_usd"], 100000.0)
        self.assertEqual(pools[0]["transactions_24h"]["buys"], 10)
        self.assertEqual(pools[0]["evidence"]["endpoint"],
                         "/onchain/networks/solana/trending_pools")

    def test_normalize_token_info(self):
        info = normalize_token_info(
            {"data": {"attributes": {"gt_score": "77", "mint_authority": None}}}, "MINT1")
        self.assertEqual(info["gt_score"], 77.0)
        self.assertIsNone(info["mint_authority"])

    def test_concentration_from_amounts(self):
        result = concentration_from_amounts(1000, [100, 500, 50, 50, 50, 50])
        self.assertEqual(result["top_1_pct"], 50.0)
        self.assertEqual(result["top_5_pct"], 75.0)
        self.assertEqual(concentration_from_amounts(0, [1]), {})
        self.assertEqual(concentration_from_amounts(100, []), {})


if __name__ == "__main__":
    unittest.main()
