from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


class CoinGeckoError(RuntimeError):
    pass


@dataclass
class CoinGeckoClient:
    """Small CoinGecko REST client for the Long Tail hackathon.

    The complimentary Analyst key uses the Pro base URL and
    ``x-cg-pro-api-key``. A Demo key can be used by setting
    COINGECKO_API_MODE=demo.
    """

    api_key: str | None = None
    mode: str = "pro"
    timeout: int = 25

    @classmethod
    def from_env(cls) -> "CoinGeckoClient":
        mode = os.getenv("COINGECKO_API_MODE", "pro").strip().lower()
        if mode not in {"pro", "demo"}:
            raise CoinGeckoError(
                f"COINGECKO_API_MODE must be 'pro' or 'demo', got {mode!r}."
            )
        return cls(api_key=os.getenv("COINGECKO_API_KEY") or None, mode=mode)

    @property
    def base_url(self) -> str:
        if self.mode == "demo":
            return "https://api.coingecko.com/api/v3"
        return "https://pro-api.coingecko.com/api/v3"

    @property
    def header_name(self) -> str:
        return "x-cg-demo-api-key" if self.mode == "demo" else "x-cg-pro-api-key"

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.api_key:
            raise CoinGeckoError(
                "COINGECKO_API_KEY is not set. Claim the hackathon Analyst key "
                "or run with --demo for the clearly labelled offline demo."
            )
        query = urllib.parse.urlencode(params or {})
        url = f"{self.base_url}{path}" + (f"?{query}" if query else "")
        request = urllib.request.Request(
            url,
            headers={
                self.header_name: self.api_key,
                "Accept": "application/json",
                "User-Agent": "LongTail-Sentinel/0.1 (+hackathon research agent)",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:500]
            raise CoinGeckoError(f"CoinGecko HTTP {exc.code}: {body}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise CoinGeckoError(f"CoinGecko request failed: {exc}") from exc

    def solana_pools(self, source: str = "trending", limit: int = 10) -> list[dict[str, Any]]:
        endpoint = "new_pools" if source == "new" else "trending_pools"
        payload = self.get(
            f"/onchain/networks/solana/{endpoint}",
            {"include": "base_token,quote_token,dex", "page": 1, "duration": "24h"},
        )
        return normalize_pools(payload, endpoint, limit)

    def token_info(self, mint: str) -> dict[str, Any]:
        payload = self.get(f"/onchain/networks/solana/tokens/{mint}/info")
        return normalize_token_info(payload, mint)


def _strip_network(value: str) -> str | None:
    if not value:
        return None
    return value.split("_", 1)[1] if "_" in value else value


def _float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _nested_float(attrs: dict[str, Any], key: str, child: str) -> float | None:
    value = attrs.get(key)
    if isinstance(value, dict):
        return _float(value.get(child))
    return None


def _transactions(attrs: dict[str, Any]) -> dict[str, int | None]:
    tx = attrs.get("transactions") or {}
    h24 = tx.get("h24") if isinstance(tx, dict) else {}
    if not isinstance(h24, dict):
        h24 = {}
    result: dict[str, int | None] = {}
    for key in ("buys", "sells", "buyers", "sellers"):
        try:
            result[key] = int(h24[key]) if h24.get(key) is not None else None
        except (TypeError, ValueError):
            result[key] = None
    return result


def normalize_pools(payload: dict[str, Any], endpoint: str, limit: int) -> list[dict[str, Any]]:
    """Normalize a CoinGecko onchain pools payload (pure, unit-testable)."""
    rows = payload.get("data") or []
    included = {item.get("id"): item for item in payload.get("included") or []}
    pools: list[dict[str, Any]] = []
    for row in rows[:limit]:
        attrs = dict(row.get("attributes") or {})
        relationships = row.get("relationships") or {}
        base_id = ((relationships.get("base_token") or {}).get("data") or {}).get("id", "")
        quote_id = ((relationships.get("quote_token") or {}).get("data") or {}).get("id", "")
        dex_id = ((relationships.get("dex") or {}).get("data") or {}).get("id", "")
        base = (included.get(base_id) or {}).get("attributes") or {}
        quote = (included.get(quote_id) or {}).get("attributes") or {}
        dex = (included.get(dex_id) or {}).get("attributes") or {}
        pools.append(
            {
                "pool_address": attrs.get("address"),
                "pool_name": attrs.get("name"),
                "dex": dex.get("name") or dex_id,
                "base_mint": base.get("address") or _strip_network(base_id),
                "base_symbol": base.get("symbol"),
                "base_name": base.get("name"),
                "quote_symbol": quote.get("symbol"),
                "price_usd": _float(attrs.get("base_token_price_usd")),
                "liquidity_usd": _float(attrs.get("reserve_in_usd")),
                "fdv_usd": _float(attrs.get("fdv_usd")),
                "market_cap_usd": _float(attrs.get("market_cap_usd")),
                "volume_24h_usd": _nested_float(attrs, "volume_usd", "h24"),
                "price_change_1h_pct": _nested_float(attrs, "price_change_percentage", "h1"),
                "price_change_6h_pct": _nested_float(attrs, "price_change_percentage", "h6"),
                "price_change_24h_pct": _nested_float(attrs, "price_change_percentage", "h24"),
                "transactions_24h": _transactions(attrs),
                "pool_created_at": attrs.get("pool_created_at"),
                "source": "CoinGecko API",
                "evidence": {
                    "endpoint": f"/onchain/networks/solana/{endpoint}",
                    "pool_id": row.get("id"),
                },
            }
        )
    return pools


def normalize_token_info(payload: dict[str, Any], mint: str) -> dict[str, Any]:
    """Normalize a CoinGecko token-info payload (pure, unit-testable)."""
    attrs = ((payload.get("data") or {}).get("attributes") or {})
    return {
        "gt_score": _float(attrs.get("gt_score")),
        "mint_authority": attrs.get("mint_authority"),
        "freeze_authority": attrs.get("freeze_authority"),
        "holders": attrs.get("holders"),
        "categories": attrs.get("categories"),
        "evidence": {"endpoint": f"/onchain/networks/solana/tokens/{mint}/info"},
    }
