from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone


def demo_pools() -> list[dict]:
    """Synthetic offline fixtures.

    These are intentionally labelled DEMO and are not market observations.
    They exist so judges can run the full agent without an API key.
    """

    now = datetime.now(timezone.utc)
    rows = [
        {
            "pool_address": "DEMO_POOL_HEALTHY",
            "pool_name": "DEMO / SOL",
            "dex": "Demo DEX",
            "base_mint": "DEMO_MINT_HEALTHY_SYNTHETIC",
            "base_symbol": "DEMO",
            "base_name": "Demo Healthy Long Tail",
            "quote_symbol": "SOL",
            "price_usd": 0.042,
            "liquidity_usd": 420_000,
            "fdv_usd": 4_200_000,
            "market_cap_usd": 3_800_000,
            "volume_24h_usd": 310_000,
            "price_change_1h_pct": 1.2,
            "price_change_6h_pct": 4.5,
            "price_change_24h_pct": 11.0,
            "transactions_24h": {"buys": 620, "sells": 540, "buyers": 410, "sellers": 390},
            "pool_created_at": (now - timedelta(days=74)).isoformat(),
            "source": "DEMO synthetic fixture",
            "evidence": {"endpoint": "offline demo fixture", "pool_id": "demo_healthy"},
        },
        {
            "pool_address": "DEMO_POOL_RISKY",
            "pool_name": "RISK / SOL",
            "dex": "Demo DEX",
            "base_mint": "DEMO_MINT_RISKY_SYNTHETIC",
            "base_symbol": "RISK",
            "base_name": "Demo Risky New Pool",
            "quote_symbol": "SOL",
            "price_usd": 0.00091,
            "liquidity_usd": 8_500,
            "fdv_usd": 2_900_000,
            "market_cap_usd": None,
            "volume_24h_usd": 190_000,
            "price_change_1h_pct": 84.0,
            "price_change_6h_pct": 210.0,
            "price_change_24h_pct": 390.0,
            "transactions_24h": {"buys": 180, "sells": 610, "buyers": 150, "sellers": 520},
            "pool_created_at": (now - timedelta(hours=2)).isoformat(),
            "source": "DEMO synthetic fixture",
            "evidence": {"endpoint": "offline demo fixture", "pool_id": "demo_risky"},
        },
        {
            "pool_address": "DEMO_POOL_REVIEW",
            "pool_name": "MID / SOL",
            "dex": "Demo DEX",
            "base_mint": "DEMO_MINT_REVIEW_SYNTHETIC",
            "base_symbol": "MID",
            "base_name": "Demo Review Candidate",
            "quote_symbol": "SOL",
            "price_usd": 0.18,
            "liquidity_usd": 96_000,
            "fdv_usd": 5_100_000,
            "market_cap_usd": 4_700_000,
            "volume_24h_usd": 42_000,
            "price_change_1h_pct": -2.0,
            "price_change_6h_pct": -9.0,
            "price_change_24h_pct": -24.0,
            "transactions_24h": {"buys": 210, "sells": 260, "buyers": 180, "sellers": 220},
            "pool_created_at": (now - timedelta(days=19)).isoformat(),
            "source": "DEMO synthetic fixture",
            "evidence": {"endpoint": "offline demo fixture", "pool_id": "demo_review"},
        },
        {
            "pool_address": "DEMO_POOL_GAPS",
            "pool_name": "GAPS / SOL",
            "dex": "Demo DEX",
            "base_mint": "DEMO_MINT_GAPS_SYNTHETIC",
            "base_symbol": "GAPS",
            "base_name": "Demo Insufficient-Data Candidate",
            "quote_symbol": "SOL",
            "price_usd": None,
            "liquidity_usd": None,
            "fdv_usd": None,
            "market_cap_usd": None,
            "volume_24h_usd": None,
            "price_change_1h_pct": None,
            "price_change_6h_pct": None,
            "price_change_24h_pct": None,
            "transactions_24h": {},
            "pool_created_at": (now - timedelta(days=3)).isoformat(),
            "source": "DEMO synthetic fixture",
            "evidence": {"endpoint": "offline demo fixture", "pool_id": "demo_gaps"},
        },
    ]
    return deepcopy(rows)


def demo_solana_verification(symbol: str | None) -> dict:
    if symbol == "GAPS":
        return {}
    if symbol == "RISK":
        return {
            "exists": True,
            "owner_program": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
            "mint_authority": "DEMO_ACTIVE_MINT_AUTHORITY",
            "freeze_authority": "DEMO_ACTIVE_FREEZE_AUTHORITY",
            "decimals": 6,
            "supply_ui": 1_000_000_000,
            "concentration": {"top_1_pct": 61.0, "top_5_pct": 88.0, "top_10_pct": 94.0},
            "evidence": {"rpc": "offline demo fixture", "methods": ["demo"]},
        }
    if symbol == "MID":
        return {
            "exists": True,
            "owner_program": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
            "mint_authority": None,
            "freeze_authority": "DEMO_ACTIVE_FREEZE_AUTHORITY",
            "decimals": 6,
            "supply_ui": 250_000_000,
            "concentration": {"top_1_pct": 28.0, "top_5_pct": 57.0, "top_10_pct": 68.0},
            "evidence": {"rpc": "offline demo fixture", "methods": ["demo"]},
        }
    return {
        "exists": True,
        "owner_program": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
        "mint_authority": None,
        "freeze_authority": None,
        "decimals": 6,
        "supply_ui": 100_000_000,
        "concentration": {"top_1_pct": 14.0, "top_5_pct": 38.0, "top_10_pct": 49.0},
        "evidence": {"rpc": "offline demo fixture", "methods": ["demo"]},
    }


def demo_token_info(symbol: str | None) -> dict:
    """Synthetic CoinGecko token-info fixture, keyed by demo symbol."""
    scores = {"DEMO": 82, "MID": 55, "RISK": 20}
    if symbol not in scores:
        return {}
    return {
        "gt_score": scores[symbol],
        "mint_authority": "DEMO_ACTIVE_MINT_AUTHORITY" if symbol == "RISK" else None,
        "freeze_authority": (
            "DEMO_ACTIVE_FREEZE_AUTHORITY" if symbol in {"MID", "RISK"} else None
        ),
        "evidence": {"endpoint": "offline demo fixture"},
    }
