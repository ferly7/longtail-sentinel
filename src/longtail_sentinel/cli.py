from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .coingecko import CoinGeckoClient, CoinGeckoError
from .demo_data import demo_pools, demo_solana_verification, demo_token_info
from .report import render_html, render_text
from .scoring import Policy, score_candidate
from .solana_rpc import SolanaRPC, SolanaRPCError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="longtail-sentinel",
        description="Auditable Solana long-tail due-diligence agent powered by CoinGecko + Solana RPC.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="Scan Solana pools and produce an auditable research queue")
    scan.add_argument("--source", choices=["trending", "new"], default="trending")
    scan.add_argument("--limit", type=_positive_int, default=10,
                      help="Maximum pools to scan (default 10)")
    scan.add_argument("--label", choices=["WATCH", "REVIEW", "AVOID", "INSUFFICIENT_DATA"],
                      help="Only show candidates with this verdict label")
    scan.add_argument("--demo", action="store_true", help="Use clearly labelled synthetic offline fixtures")
    scan.add_argument("--no-solana-rpc", action="store_true", help="Skip live Solana mint verification")
    scan.add_argument("--json", action="store_true", help="Print JSON instead of text")
    scan.add_argument("--out", help="Write JSON report to this path")
    scan.add_argument("--html", help="Write HTML dashboard/report to this path")
    scan.add_argument("--audit-log", help="Append one JSONL audit record to this path")
    scan.add_argument("--min-liquidity", type=float, default=25_000)

    wallet = sub.add_parser("wallet", help="Read a Solana wallet balance via JSON-RPC")
    wallet.add_argument("address")
    wallet.add_argument("--json", action="store_true")

    sub.add_parser("doctor", help="Check local configuration without revealing secrets")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "doctor":
            return doctor()
        if args.command == "wallet":
            result = SolanaRPC.from_env().wallet_snapshot(args.address)
            print(json.dumps(result, indent=2) if args.json else result)
            return 0
        if args.command == "scan":
            report = scan(args)
            if args.out:
                _ensure_parent(args.out)
                Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
            if args.html:
                _ensure_parent(args.html)
                Path(args.html).write_text(render_html(report), encoding="utf-8")
            if args.audit_log:
                _ensure_parent(args.audit_log)
                with Path(args.audit_log).open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(report) + "\n")
            print(json.dumps(report, indent=2) if args.json else render_text(report))
            return 0
    except (CoinGeckoError, SolanaRPCError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 1


def doctor() -> int:
    print("LongTail Sentinel doctor")
    print(f"COINGECKO_API_KEY: {'set (value hidden)' if os.getenv('COINGECKO_API_KEY') else 'not set'}")
    print(f"COINGECKO_API_MODE: {os.getenv('COINGECKO_API_MODE', 'pro')}")
    print(f"SOLANA_RPC_URL: {os.getenv('SOLANA_RPC_URL', 'https://api.mainnet-beta.solana.com')}")
    print("Offline demo: python3 -m longtail_sentinel scan --demo")
    print("Live scan needs COINGECKO_API_KEY set; the key value is never printed.")
    return 0


def scan(args: argparse.Namespace) -> dict[str, Any]:
    policy = Policy(min_liquidity_usd=args.min_liquidity)
    candidates: list[dict[str, Any]] = []

    if args.demo:
        pools = demo_pools()[: args.limit]
        mode = "DEMO — synthetic offline fixtures, not live market data"
        for pool in pools:
            solana = demo_solana_verification(pool.get("base_symbol"))
            token_info = demo_token_info(pool.get("base_symbol"))
            candidates.append(_candidate(pool, token_info, solana, policy))
    else:
        client = CoinGeckoClient.from_env()
        pools = client.solana_pools(source=args.source, limit=args.limit)
        rpc = None if args.no_solana_rpc else SolanaRPC.from_env()
        mode = f"LIVE — CoinGecko {args.source} Solana pools"
        for pool in pools:
            mint = pool.get("base_mint")
            token_info: dict[str, Any] = {}
            solana: dict[str, Any] = {}
            errors: list[str] = []
            if mint:
                try:
                    token_info = client.token_info(mint)
                except CoinGeckoError as exc:
                    errors.append(str(exc))
                if rpc is not None:
                    try:
                        solana = rpc.verify_mint(mint)
                    except SolanaRPCError as exc:
                        errors.append(str(exc))
            item = _candidate(pool, token_info, solana, policy)
            if errors:
                item["errors"] = errors
            candidates.append(item)

    candidates.sort(key=lambda item: item["verdict"]["score"], reverse=True)
    summary = summarize(candidates)
    if getattr(args, "label", None):
        candidates = [c for c in candidates if c["verdict"]["label"] == args.label]
    return {
        "summary": summary,
        "product": "LongTail Sentinel",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "track": "Long Tail — AI Agents with CoinGecko Data",
        "data_sources": [
            "CoinGecko API: Solana onchain pools, liquidity, volume, price change, token info",
            "Solana JSON-RPC: getAccountInfo, getTokenSupply, getTokenLargestAccounts",
        ],
        "candidates": candidates,
        "disclaimer": "Research triage only; not financial advice or a trading signal.",
    }


def _candidate(pool, token_info, solana, policy):
    return {
        "pool": pool,
        "token_info": token_info,
        "solana": solana,
        "verdict": score_candidate(pool, token_info, solana, policy),
    }


if __name__ == "__main__":
    raise SystemExit(main())


LABELS = ("WATCH", "REVIEW", "AVOID", "INSUFFICIENT_DATA")


def summarize(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Counts per label over the full scan (before any --label filter)."""
    counts = {label: 0 for label in LABELS}
    for item in candidates:
        counts[item["verdict"]["label"]] = counts.get(item["verdict"]["label"], 0) + 1
    top = candidates[0] if candidates else None
    return {
        "candidates_scanned": len(candidates),
        "by_label": counts,
        "total_flags": sum(len(c["verdict"]["flags"]) for c in candidates),
        "top_candidate": (
            {
                "symbol": (top["pool"] or {}).get("base_symbol"),
                "label": top["verdict"]["label"],
                "score": top["verdict"]["score"],
            }
            if top
            else None
        ),
    }


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("--limit must be at least 1")
    return number


def _ensure_parent(path: str) -> None:
    parent = Path(path).expanduser().parent
    if str(parent) not in {"", "."}:
        parent.mkdir(parents=True, exist_ok=True)
