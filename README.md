# LongTail Sentinel

**An auditable due-diligence agent for Solana long-tail tokens.**

**Live dashboard:** https://ferly7.github.io/longtail-sentinel/ — verified live-scan verdicts (3 WATCH · 5 REVIEW · 2 AVOID), evidence per candidate.

**Demo video (2:44):** https://youtu.be/JbY7nrlX5NE

LongTail Sentinel scans trending and newly created Solana pools with the
CoinGecko API, then independently verifies every candidate mint against
Solana mainnet with JSON-RPC. It turns the evidence into a transparent
research queue — `WATCH`, `REVIEW`, `AVOID`, or `INSUFFICIENT_DATA` — with the
exact reasons, red flags, missing data, and source evidence attached.

It does **not** promise profit, generate buy/sell signals, connect a wallet,
sign transactions, or move funds. The agent's job is narrower and more useful:
stop a human from wasting attention on pools whose visible market structure or
mint controls already look dangerous, and make every judgement reproducible.

![LongTail Sentinel demo dashboard](assets/demo-dashboard.png)

> The screenshots and offline demo use synthetic fixtures and are labelled
> DEMO. Live mode uses CoinGecko API data and Solana mainnet RPC reads.
> All visuals are generated from the actual local demo output by
> `scripts/make_assets.py`, so they cannot drift from the product.

![LongTail Sentinel demo animation](assets/demo.gif)

## Judge quickstart (60 seconds, no API key)

Requirements: Python 3.10+. No third-party packages.

```bash
export PYTHONPATH="$PWD/src"
python3 -m longtail_sentinel scan --demo
```

Expected summary line:

```text
Summary: WATCH 1 · REVIEW 1 · AVOID 1 · INSUFFICIENT_DATA 1  (4 scanned, 11 flags)
```

Generate the JSON report, HTML dashboard, and append-only audit log:

```bash
./scripts/demo.sh
# reports/demo-report.json
# reports/demo-report.html
# reports/audit-log.jsonl
```

Run the tests (12 tests, offline):

```bash
PYTHONPATH="$PWD/src" python3 -m unittest discover -s tests -v
```

Check configuration without revealing any key:

```bash
python3 -m longtail_sentinel doctor
```

![LongTail Sentinel terminal demo](assets/demo-terminal.png)

## What the demo proves

The offline demo exercises the full pipeline — normalization shape, scoring
policy, Solana-verification shape, summary, and text/JSON/HTML reporting —
against four labelled synthetic candidates, one per label:

| Candidate | Label | Score | Why |
|---|---|---:|---|
| DEMO | `WATCH` | 100 | Deep liquidity, normal volume/liquidity, contained FDV/liquidity, mint + freeze authority disabled, top-5 concentration 38% |
| MID | `REVIEW` | 74 | Healthy market structure, but freeze authority is still active — a hard flag blocks `WATCH` even above the score threshold |
| GAPS | `INSUFFICIENT_DATA` | 38 | Liquidity, volume, FDV, price change, tx flow, and Solana verification all missing — named explicitly, never invented |
| RISK | `AVOID` | 0 | Thin liquidity, 22.35× volume/liquidity, FDV 341× liquidity, +390% 24h, 2h-old pool, active mint + freeze authority, top-5 concentration 88% |

## Why this exists

Long-tail Solana discovery is usually a feed of tickers, screenshots, and
unsupported claims. A pool can look exciting while having liquidity too thin
to exit, volume many times larger than liquidity, FDV hundreds of times
larger than the pool, a pool only a few hours old, active mint or freeze
authority, extreme holder-account concentration, or one-sided transaction
flow. LongTail Sentinel checks those conditions in one pass and shows its work.

## Architecture

![LongTail Sentinel evidence chain](assets/architecture.svg)

```text
CoinGecko API ──► pool discovery + market structure ──┐
                                                       ├─► transparent policy ─► WATCH / REVIEW /
Solana JSON-RPC ─► mint account, authority, supply, ──┘    AVOID / INSUFFICIENT_DATA
                   largest-account concentration           + reasons, flags, missing data,
                                                             JSON / HTML / JSONL audit trail
```

## How CoinGecko API is used

CoinGecko is the market-data core of the product — without it there are no
candidates and no market-structure evidence:

| Endpoint | What the agent takes from it | How it affects the verdict |
|---|---|---|
| `GET /onchain/networks/solana/trending_pools` | Pool identity, DEX, base/quote token, price, reserve/liquidity, FDV/market cap, 24h volume, 1h/6h/24h price change, buy/sell transaction counts, pool creation time | Liquidity gate, volume/liquidity band, FDV/liquidity ratio, extreme-move flag, flow balance, pool-age flag |
| `GET /onchain/networks/solana/new_pools` | Same fields for newly created pools (`--source new`) | Same policy, aimed at the riskiest end of the long tail |
| `GET /onchain/networks/solana/tokens/{mint}/info` | GT Score, mint/freeze authority (fallback), holders, categories | GT Score strength/weakness; authority fallback when RPC evidence is unavailable |

The hackathon Analyst key uses the Pro base URL
(`https://pro-api.coingecko.com/api/v3`) with the key sent only in the
`x-cg-pro-api-key` header. A Demo key is also supported
(`COINGECKO_API_MODE=demo`, `x-cg-demo-api-key`). The key is read from the
`COINGECKO_API_KEY` environment variable, is never printed by `doctor`, and
is never written to reports or committed to the repo. See `.env.example`
(empty values only).

Market data attribution: **CoinGecko API**.

## How Solana is used

Solana is not decorative. Every live candidate mint is cross-checked directly
against Solana mainnet JSON-RPC before it is labelled:

| RPC method | Evidence | How it affects the verdict |
|---|---|---|
| `getAccountInfo` (`jsonParsed`) | Mint account exists, owner program, mint authority, freeze authority, decimals | Missing mint is a hard flag; active mint/freeze authority flags block `WATCH` |
| `getTokenSupply` | Total supply and decimals | Denominator for concentration; recorded in the audit evidence |
| `getTokenLargestAccounts` | Largest token accounts | Top-1/top-5/top-10 concentration; top-5 above 70% is flagged |
| `getBalance` | Optional read-only wallet snapshot (`wallet` command) | Context only; never required for a scan |

The report records the RPC URL, methods, slot when available, and the caveat
that largest token accounts may include DEX pool vaults or exchange wallets.
If a public RPC rate-limits `getTokenLargestAccounts`, the agent keeps the
verified account/supply evidence and marks concentration as missing instead
of inventing it. RPC 429s are retried with backoff.

No wallet connection, signing, or transaction submission is required or
performed anywhere in the codebase.

## Scoring policy

The score starts at 50 and moves only for visible evidence:

| Evidence | Effect |
|---|---:|
| Liquidity below $25k | −24 |
| Liquidity at or above $250k | +14 |
| Normal volume/liquidity band | +8 |
| Extreme volume/liquidity ratio | −12 |
| FDV more than 80× liquidity | −14 |
| Extreme 24h move beyond ±150% | −12 |
| Balanced buy/sell flow | +5 |
| Pool younger than 6 hours | −12 |
| Strong GT Score | +8 |
| Mint verified on Solana | +6 |
| Active mint authority | −12 |
| Active freeze authority | −10 |
| Top-5 concentration above 70% | −12 |

Labels:

- **WATCH** — score at least 72 **and no hard flags**. A single flag (for
  example active freeze authority) demotes a high score to REVIEW.
- **REVIEW** — score at least 52; human review required.
- **AVOID** — visible structure/control risks dominate.
- **INSUFFICIENT_DATA** — too much evidence is missing to label responsibly;
  the missing fields are listed by name.

These are research-triage labels, not trading recommendations.

## Live scan

With a CoinGecko API key in the environment:

```bash
export PYTHONPATH="$PWD/src"
export COINGECKO_API_KEY="<your-key>"
export COINGECKO_API_MODE=pro
export SOLANA_RPC_URL="https://api.mainnet-beta.solana.com"

python3 -m longtail_sentinel scan \
  --source trending \
  --limit 10 \
  --out reports/live-report.json \
  --html reports/live-report.html \
  --audit-log reports/audit-log.jsonl
```

Scan newly created pools instead, or filter the queue to one label:

```bash
python3 -m longtail_sentinel scan --source new --limit 10
python3 -m longtail_sentinel scan --demo --label AVOID
```

Verified live run (12 Dec 2026, CoinGecko Analyst hackathon access):
trending Solana pools returned 10 candidates — **3 WATCH, 5 REVIEW,
2 AVOID** — with the top candidate `mihao` at **WATCH 100/100**
($218,713 liquidity, GT Score 82/100, mint and freeze authority disabled,
mint verified on Solana mainnet). A second live run over newly created
pools also completed with 10 candidates. Largest-account concentration was
rate-limited by the public Solana RPC in that run and is reported as
missing data, never invented. Market data attribution: **CoinGecko API**.

Read a Solana wallet balance (read-only):

```bash
python3 -m longtail_sentinel wallet <SOLANA_ADDRESS>
```

## Output shape

Every scan — demo or live — produces the same auditable structure:

```json
{
  "product": "LongTail Sentinel",
  "generated_at": "…",
  "mode": "DEMO — synthetic offline fixtures, not live market data",
  "summary": {
    "candidates_scanned": 4,
    "by_label": {"WATCH": 1, "REVIEW": 1, "AVOID": 1, "INSUFFICIENT_DATA": 1},
    "total_flags": 11,
    "top_candidate": {"symbol": "DEMO", "label": "WATCH", "score": 100.0}
  },
  "candidates": [
    {
      "pool": {"base_symbol": "DEMO", "liquidity_usd": 420000},
      "token_info": {"gt_score": 82},
      "solana": {"exists": true, "mint_authority": null,
                 "concentration": {"top_5_pct": 38.0}},
      "verdict": {"score": 100.0, "label": "WATCH",
                  "reasons": ["…"], "flags": [], "missing_data": []}
    }
  ],
  "disclaimer": "Research triage only; not financial advice or a trading signal."
}
```

## Project structure

```text
src/longtail_sentinel/
  cli.py          Agent commands, scan orchestration, summary
  coingecko.py    CoinGecko REST client + pure payload normalization
  solana_rpc.py   Read-only Solana JSON-RPC verifier + concentration math
  scoring.py      Transparent policy and labels
  demo_data.py    Clearly labelled synthetic offline fixtures
  report.py       Text and HTML audit reports
tests/            12 offline unit tests (scoring, pipeline, normalization)
scripts/demo.sh   One-command demo (JSON + HTML + audit log)
scripts/make_assets.py  Regenerate screenshots/GIF from demo output (Pillow)
docs/             Submission, build-in-public, video, and claim checklists
examples/         Policy/watchlist example
assets/           Demo dashboard, terminal, GIF, architecture diagram
```

## Built during the hackathon

LongTail Sentinel was designed and built for the CoinGecko × Superteam
**Long Tail** hackathon, AI Agents track. The MVP in this repo includes the
CoinGecko pool scanner (trending/new), per-mint token-info enrichment, Solana
mint verifier with graceful RPC degradation, transparent scoring policy with
hard-flag gating, offline synthetic demo covering all four labels,
text/JSON/HTML/JSONL audit outputs, summary counts, label filtering, and
12 offline unit tests.

## Limitations and next steps

- Live mode is implemented against the documented CoinGecko onchain endpoints
  and requires an API key; the offline demo is the key-free path for judges.
- Public Solana RPC endpoints rate-limit `getTokenLargestAccounts`; a
  dedicated RPC URL can be supplied through `SOLANA_RPC_URL`.
- Largest-account concentration can include pool vaults and exchange wallets,
  so it is treated as a review flag rather than proof of beneficial ownership.
- The policy is a triage heuristic, not a safety guarantee: a `WATCH` label
  means "no visible red flags under this policy", nothing more.
- Next iterations: mint watchlist mode, scheduled scans with change alerts,
  category/comparable context from CoinGecko, and a hosted dashboard.

## Safety

- Never commit `.env` or an API key; `.env.example` ships with empty values.
- Demo fixtures are synthetic and must not be presented as live market data.
- No wallet connection, signing, trading, or fund movement anywhere.
- Research triage only — not financial advice.

## License

MIT — see `LICENSE`.
