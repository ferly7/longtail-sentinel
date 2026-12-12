from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class SolanaRPCError(RuntimeError):
    pass


@dataclass
class SolanaRPC:
    """Read-only Solana JSON-RPC verifier.

    This is the meaningful Solana component: every CoinGecko candidate is
    cross-checked against mainnet account state before the agent labels it.
    No signing, wallet connection, or transaction submission is performed.
    """

    url: str = "https://api.mainnet-beta.solana.com"
    timeout: int = 25

    @classmethod
    def from_env(cls) -> "SolanaRPC":
        return cls(url=os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com"))

    def call(self, method: str, params: list[Any]) -> Any:
        body = json.dumps(
            {"jsonrpc": "2.0", "id": "longtail-sentinel", "method": method, "params": params}
        ).encode("utf-8")
        request = urllib.request.Request(
            self.url,
            data=body,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        payload = None
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code != 429 or attempt == 2:
                    break
                time.sleep(1.5 * (attempt + 1))
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                break
        if payload is None:
            raise SolanaRPCError(f"Solana RPC {method} failed: {last_error}") from last_error
        if payload.get("error"):
            raise SolanaRPCError(f"Solana RPC {method} error: {payload['error']}")
        return payload.get("result")

    def verify_mint(self, mint: str) -> dict[str, Any]:
        errors: list[str] = []
        account = self.call(
            "getAccountInfo",
            [mint, {"encoding": "jsonParsed", "commitment": "confirmed"}],
        )
        value = (account or {}).get("value") if isinstance(account, dict) else None
        parsed = (((value or {}).get("data") or {}).get("parsed") or {})
        info = parsed.get("info") or {}

        try:
            supply_result = self.call("getTokenSupply", [mint, {"commitment": "confirmed"}])
        except SolanaRPCError as exc:
            errors.append(str(exc))
            supply_result = {}
        supply_value = (supply_result or {}).get("value") or {}

        try:
            largest_result = self.call(
                "getTokenLargestAccounts", [mint, {"commitment": "confirmed"}]
            )
        except SolanaRPCError as exc:
            # Public RPCs rate-limit this method first. Keep the verified
            # account/supply evidence and surface the missing concentration
            # explicitly instead of failing the whole candidate.
            errors.append(str(exc))
            largest_result = {}
        largest = (largest_result or {}).get("value") or []
        total_raw = _int(supply_value.get("amount"))
        largest_raw = [_int(item.get("amount")) or 0 for item in largest]
        concentration = concentration_from_amounts(total_raw, largest_raw)

        return {
            "exists": value is not None,
            "owner_program": (value or {}).get("owner"),
            "executable": (value or {}).get("executable"),
            "lamports": (value or {}).get("lamports"),
            "mint_authority": info.get("mintAuthority"),
            "freeze_authority": info.get("freezeAuthority"),
            "decimals": info.get("decimals", supply_value.get("decimals")),
            "supply_ui": supply_value.get("uiAmount"),
            "supply_raw": supply_value.get("amount"),
            "largest_accounts": [
                {
                    "address": item.get("address"),
                    "ui_amount": item.get("uiAmount"),
                    "decimals": item.get("decimals"),
                }
                for item in largest[:10]
            ],
            "concentration": concentration,
            "errors": errors,
            "evidence": {
                "rpc": self.url,
                "methods": ["getAccountInfo", "getTokenSupply", "getTokenLargestAccounts"],
                "slot": ((account or {}).get("context") or {}).get("slot"),
                "caveat": (
                    "Largest token accounts can include DEX pool vaults and "
                    "exchange wallets; concentration is a review flag, not proof "
                    "of a single beneficial owner."
                ),
            },
        }

    def wallet_snapshot(self, wallet: str) -> dict[str, Any]:
        balance = self.call("getBalance", [wallet, {"commitment": "confirmed"}])
        lamports = (balance or {}).get("value")
        return {
            "wallet": wallet,
            "sol_balance": (lamports / 1_000_000_000) if isinstance(lamports, int) else None,
            "slot": ((balance or {}).get("context") or {}).get("slot"),
            "evidence": {"rpc": self.url, "methods": ["getBalance"]},
        }


def _int(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def concentration_from_amounts(
    total_raw: int | None, largest_raw: list[int]
) -> dict[str, float]:
    """Top-1/5/10 token-account share of supply (pure, unit-testable).

    Largest accounts may include DEX pool vaults or exchange wallets, so this
    is a review flag, not proof of a single beneficial owner.
    """
    if not total_raw or not largest_raw:
        return {}
    ordered = sorted(largest_raw, reverse=True)
    return {
        "top_1_pct": round(100 * sum(ordered[:1]) / total_raw, 4),
        "top_5_pct": round(100 * sum(ordered[:5]) / total_raw, 4),
        "top_10_pct": round(100 * sum(ordered[:10]) / total_raw, 4),
    }
