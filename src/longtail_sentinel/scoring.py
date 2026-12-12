from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class Policy:
    min_liquidity_usd: float = 25_000
    healthy_liquidity_usd: float = 250_000
    min_volume_liquidity_ratio: float = 0.05
    max_volume_liquidity_ratio: float = 8.0
    max_fdv_liquidity_ratio: float = 80.0
    max_abs_change_24h_pct: float = 150.0
    min_pool_age_hours: float = 6.0
    max_top5_concentration_pct: float = 70.0


def score_candidate(
    pool: dict[str, Any],
    token_info: dict[str, Any] | None = None,
    solana: dict[str, Any] | None = None,
    policy: Policy = Policy(),
    now: datetime | None = None,
) -> dict[str, Any]:
    """Transparent 0-100 research score. Higher means fewer visible red flags.

    It is deliberately not a buy/sell signal. The agent output is a research
    queue label: WATCH, REVIEW, AVOID, or INSUFFICIENT_DATA.
    """

    now = now or datetime.now(timezone.utc)
    token_info = token_info or {}
    solana = solana or {}
    score = 50.0
    reasons: list[str] = []
    flags: list[str] = []
    missing: list[str] = []

    liquidity = _num(pool.get("liquidity_usd"))
    volume = _num(pool.get("volume_24h_usd"))
    fdv = _num(pool.get("fdv_usd")) or _num(pool.get("market_cap_usd"))
    change24 = _num(pool.get("price_change_24h_pct"))
    tx = pool.get("transactions_24h") or {}
    buys, sells = tx.get("buys"), tx.get("sells")

    if liquidity is None:
        missing.append("liquidity")
        score -= 12
    elif liquidity < policy.min_liquidity_usd:
        flags.append(f"Thin liquidity (${liquidity:,.0f})")
        score -= 24
    elif liquidity >= policy.healthy_liquidity_usd:
        reasons.append(f"Liquidity is comparatively deep (${liquidity:,.0f})")
        score += 14
    else:
        reasons.append(f"Liquidity clears the minimum gate (${liquidity:,.0f})")
        score += 6

    if liquidity and volume is not None:
        ratio = volume / liquidity
        if ratio < policy.min_volume_liquidity_ratio:
            flags.append(f"Low 24h volume/liquidity ratio ({ratio:.2f}x)")
            score -= 10
        elif ratio > policy.max_volume_liquidity_ratio:
            flags.append(f"Extreme volume/liquidity ratio ({ratio:.2f}x); wash-trading check needed")
            score -= 12
        else:
            reasons.append(f"Volume/liquidity ratio is in the normal band ({ratio:.2f}x)")
            score += 8
    else:
        missing.append("24h volume")

    if liquidity and fdv:
        fdv_ratio = fdv / liquidity
        if fdv_ratio > policy.max_fdv_liquidity_ratio:
            flags.append(f"FDV is {fdv_ratio:.1f}x pool liquidity")
            score -= 14
        elif fdv_ratio <= 25:
            reasons.append(f"FDV/liquidity is contained ({fdv_ratio:.1f}x)")
            score += 6
    else:
        missing.append("FDV/market cap")

    if change24 is None:
        missing.append("24h price change")
    elif abs(change24) > policy.max_abs_change_24h_pct:
        flags.append(f"Extreme 24h move ({change24:+.1f}%)")
        score -= 12
    elif abs(change24) <= 35:
        reasons.append(f"24h move is not extreme ({change24:+.1f}%)")
        score += 4

    if isinstance(buys, int) and isinstance(sells, int) and buys + sells > 0:
        sell_share = sells / (buys + sells)
        if sell_share > 0.72:
            flags.append(f"Sell transactions dominate 24h flow ({sell_share:.0%} sells)")
            score -= 8
        elif 0.35 <= sell_share <= 0.65:
            reasons.append(f"Buy/sell transaction flow is balanced ({sell_share:.0%} sells)")
            score += 5
    else:
        missing.append("buy/sell transaction counts")

    age_hours = _pool_age_hours(pool.get("pool_created_at"), now)
    if age_hours is None:
        missing.append("pool creation time")
    elif age_hours < policy.min_pool_age_hours:
        flags.append(f"Very new pool ({age_hours:.1f}h old)")
        score -= 12
    elif age_hours >= 24 * 30:
        reasons.append(f"Pool has survived {age_hours / 24:.0f} days")
        score += 6
    else:
        reasons.append(f"Pool age is {age_hours:.1f}h")

    gt_score = _num(token_info.get("gt_score"))
    if gt_score is not None:
        if gt_score >= 70:
            reasons.append(f"CoinGecko GT Score is strong ({gt_score:.0f}/100)")
            score += 8
        elif gt_score < 35:
            flags.append(f"CoinGecko GT Score is weak ({gt_score:.0f}/100)")
            score -= 10

    # Prefer Solana RPC authority state; fall back to CoinGecko token info.
    mint_authority = solana.get("mint_authority", token_info.get("mint_authority"))
    freeze_authority = solana.get("freeze_authority", token_info.get("freeze_authority"))
    if solana.get("exists") is False:
        flags.append("Mint account was not found on Solana mainnet")
        score -= 35
    elif solana:
        rpc_label = str((solana.get("evidence") or {}).get("rpc") or "")
        if "offline demo" in rpc_label:
            reasons.append("Demo Solana verification fixture applied (not a live mainnet read)")
        else:
            reasons.append("Mint account verified directly on Solana mainnet")
        score += 6
    if mint_authority:
        flags.append("Mint authority is still active")
        score -= 12
    elif solana or token_info:
        reasons.append("Mint authority is disabled/not present")
        score += 5
    if freeze_authority:
        flags.append("Freeze authority is still active")
        score -= 10
    elif solana or token_info:
        reasons.append("Freeze authority is disabled/not present")
        score += 4

    if not solana:
        missing.append("Solana mint verification")
    concentration = (solana.get("concentration") or {}).get("top_5_pct")
    if solana and concentration is None:
        missing.append("largest-account concentration")
    if concentration is not None:
        if concentration > policy.max_top5_concentration_pct:
            flags.append(
                f"Top 5 token accounts hold {concentration:.1f}% of supply "
                "(may include pool vaults)"
            )
            score -= 12
        elif concentration <= 45:
            reasons.append(f"Top 5 token-account concentration is {concentration:.1f}%")
            score += 5

    score = max(0.0, min(100.0, round(score, 1)))
    if len(missing) >= 4 and not solana:
        label = "INSUFFICIENT_DATA"
    elif score >= 72 and not flags:
        label = "WATCH"
    elif score >= 52:
        label = "REVIEW"
    else:
        label = "AVOID"

    return {
        "score": score,
        "label": label,
        "reasons": reasons,
        "flags": flags,
        "missing_data": sorted(set(missing)),
        "policy": policy.__dict__,
        "disclaimer": "Research triage only; not financial advice or a trading signal.",
    }


def _num(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def _pool_age_hours(value: Any, now: datetime) -> float | None:
    if not value:
        return None
    try:
        created = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        return max(0.0, (now - created).total_seconds() / 3600)
    except ValueError:
        return None
