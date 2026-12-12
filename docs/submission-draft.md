# Superteam submission draft — LongTail Sentinel

Status: **TERKIRIM 12 Des 2026 14:19 WIB — "Submission Received!" di Superteam Earn.** Isi placeholder di bawah hanya setelah
link aslinya ada. Tenggat submit: **16 Des 2026 06:59 WIB**
(15 Des 2026 23:59 UTC). Trek: Long Tail — AI Agents with CoinGecko Data.

## Placeholder yang wajib diganti sebelum submit

- [x] Public GitHub repo: https://github.com/ferly7/longtail-sentinel
- [x] Demo video (≤3 menit): https://youtu.be/JbY7nrlX5NE
- [x] Build-in-public X posts: https://x.com/SifaAnggriawan/status/2131638934610579611, https://x.com/SifaAnggriawan/status/2131640376692031500, https://x.com/SifaAnggriawan/status/2131645562265141671
- [x] Live app/demo link: https://github.com/ferly7/longtail-sentinel
- Team X: @SifaAnggriawan

## Project name

```text
LongTail Sentinel
```

## One-line description

```text
LongTail Sentinel is an auditable due-diligence agent that scans Solana long-tail pools with CoinGecko API data, verifies each mint directly on Solana mainnet, and produces a transparent WATCH / REVIEW / AVOID research queue with evidence for every label.
```

## Problem

```text
Solana long-tail discovery is noisy. New and trending pools can look exciting while hiding thin liquidity, extreme FDV-to-liquidity ratios, suspicious volume, one-sided flow, active mint/freeze authority, or concentrated token accounts. Humans need a fast filter that shows its reasoning instead of another unsupported signal feed.
```

## Solution

```text
The agent: (1) pulls trending or newly created Solana pools from the CoinGecko API; (2) normalizes price, liquidity, FDV/market cap, volume, price change, transaction flow, pool age, DEX, and token metadata; (3) verifies the base mint on Solana mainnet through JSON-RPC — account existence, owner program, mint/freeze authority, supply, decimals, and largest-account concentration; (4) applies a transparent scoring policy where any hard flag blocks a WATCH label; and (5) outputs text, JSON, HTML, and append-only JSONL audit records with reasons, flags, missing data, endpoints, RPC methods, and caveats. Labels are research triage only: WATCH, REVIEW, AVOID, or INSUFFICIENT_DATA. The agent does not trade, connect a wallet, sign, or move funds.
```

## How CoinGecko API is used

```text
CoinGecko is the core market-data layer. The agent calls /onchain/networks/solana/trending_pools and /onchain/networks/solana/new_pools for pool discovery, price, liquidity (reserve_in_usd), FDV/market cap, 24h volume, 1h/6h/24h price change, buy/sell transaction counts, pool creation time, and DEX identity; and /onchain/networks/solana/tokens/{mint}/info for GT Score and token metadata. Those fields drive the liquidity gate, volume/liquidity band, FDV/liquidity ratio, extreme-move flag, flow balance, pool-age flag, and GT Score checks. The Analyst key is supplied through an environment variable and sent only in the x-cg-pro-api-key header; it is never committed or written to reports. Market data attribution: CoinGecko API.
```

## How Solana is used

```text
Every live candidate is cross-checked against Solana mainnet JSON-RPC: getAccountInfo verifies the mint account exists and reads mint/freeze authority from parsed account data; getTokenSupply reads supply and decimals; getTokenLargestAccounts estimates top-1/top-5/top-10 token-account concentration; getBalance powers an optional read-only wallet snapshot. This prevents the agent from trusting market data alone. If RPC evidence is missing or rate-limited, the report names the missing data explicitly instead of inventing it. No wallet connection, signing, or transaction submission is performed.
```

## What was built during the hackathon

```text
CoinGecko Solana pool scanner for trending/new pools with per-mint token-info enrichment; Solana mint verifier with graceful RPC degradation and 429 backoff; transparent scoring policy with hard-flag gating (a high score with an active freeze authority is REVIEW, not WATCH); offline synthetic demo covering all four labels so judges can run it without an API key; text, JSON, HTML, and JSONL audit outputs with summary counts and label filtering; 12 offline unit tests; README with judge quickstart, endpoint/RPC tables, and demo screenshots generated from the actual demo output.
```

## Demo results (synthetic fixtures, labelled DEMO)

| Candidate | Label | Score | Key evidence |
|---|---|---:|---|
| DEMO | WATCH | 100 | Liquidity $420k, volume/liquidity 0.74×, authorities disabled, top-5 38% |
| MID | REVIEW | 74 | Healthy structure, freeze authority active → hard flag blocks WATCH |
| GAPS | INSUFFICIENT_DATA | 38 | Six evidence fields missing, named explicitly |
| RISK | AVOID | 0 | Liquidity $8.5k, volume/liquidity 22.35×, FDV 341× liquidity, authorities active, top-5 88% |

## How judges can run it

```bash
export PYTHONPATH="$PWD/src"
python3 -m longtail_sentinel scan --demo
./scripts/demo.sh
PYTHONPATH="$PWD/src" python3 -m unittest discover -s tests -v
```

No third-party Python packages are required. Live mode only needs
`COINGECKO_API_KEY` in the environment.

## Limitations

```text
Public Solana RPC can rate-limit largest-account reads; a dedicated RPC URL can be supplied through SOLANA_RPC_URL. Largest token accounts may include pool vaults/exchange wallets, so concentration is a review flag, not proof of one beneficial owner. A WATCH label means no visible red flags under this policy, not a safety guarantee. Demo data is synthetic and labelled as such.
```

## Payout note

USDC payout through Superteam Earn to Ferly's Solana address supplied in the
Superteam profile/submission flow. Do not publish private keys or seed
phrases anywhere. Jangan mengklaim API sudah diklaim atau entri terkirim
sebelum ada bukti form/email/submit.
