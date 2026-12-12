# Demo video script — maximum 3 minutes

Target: **2:30–2:50**. Naskah lisan utama terhitung 281 kata
(≈2:01 bicara pada tempo 140 kata/menit, sisanya jeda aksi layar). Rekam layar + suara. **Jangan pernah menampilkan API key,
`.env`, inbox email, seed phrase, atau detail dompet pribadi.**

Judul video yang disarankan:

```text
LongTail Sentinel — CoinGecko × Superteam Long Tail demo
```

Deskripsi video:

```text
LongTail Sentinel is an auditable due-diligence agent for Solana long-tail tokens. CoinGecko API finds trending/new Solana pools; Solana JSON-RPC verifies each mint; a transparent policy labels every candidate WATCH, REVIEW, AVOID, or INSUFFICIENT_DATA with evidence attached. The offline demo uses synthetic fixtures labelled DEMO. Research triage only — not financial advice. Market data attribution: CoinGecko API.
```

## 0:00–0:20 — Problem

Show: README top + `assets/demo-dashboard.png`.

Say: “Solana long-tail discovery is noisy. A trending pool can still have
thin liquidity, extreme FDV, active mint authority, or concentrated holders.
LongTail Sentinel is a due-diligence agent that checks the evidence before a
human spends attention on it.”

## 0:20–0:55 — How it works

Show: `assets/architecture.svg`, then README “How CoinGecko API is used” and
“How Solana is used”.

Say: “CoinGecko API finds trending or new Solana pools and provides price,
liquidity, volume, price change, transaction flow, FDV, pool age, and token
metadata, including GT Score. Then the agent verifies the mint directly on
Solana mainnet with JSON-RPC: the account itself, mint and freeze authority,
supply, and largest-account concentration. Market data proposes candidates.
Solana verifies them.”

## 0:55–1:40 — Run the agent

Run:

```bash
export PYTHONPATH="$PWD/src"
python3 -m longtail_sentinel scan --demo
```

Say: “This offline demo uses synthetic fixtures, so judges can run it without
an API key. Live mode runs the same pipeline on CoinGecko trending or new
Solana pools. The summary shows one candidate per label. DEMO is WATCH at one
hundred. MID scores seventy-four but stays REVIEW, because its freeze
authority is still active — one hard flag blocks WATCH. RISK is AVOID at zero:
thin liquidity, extreme volume, active mint authority. And GAPS is
INSUFFICIENT_DATA, with every missing field named instead of invented.”

Point to: summary line, MID flag, RISK flags, GAPS missing list.

## 1:40–2:15 — Audit report

Open `reports/demo-report.html` (jalankan `./scripts/demo.sh` dulu bila belum
ada). Expand one “Audit evidence” section.

Say: “Every label is auditable. The HTML report shows the score, the reasons,
the flags, the missing data, and the full JSON evidence, including which
CoinGecko endpoint and which Solana RPC methods produced it. If Solana RPC
data is rate-limited, the agent marks concentration as missing rather than
guessing.”

## 2:15–2:45 — Tests, safety, close

Run (atau tampilkan hasil yang sudah jalan):

```bash
PYTHONPATH="$PWD/src" python3 -m unittest discover -s tests -v
```

Say: “Twelve offline tests cover the scoring policy, the demo pipeline, and
the CoinGecko and Solana normalization. LongTail Sentinel does not trade,
connect a wallet, sign transactions, or promise profit. It produces a
research queue: WATCH, REVIEW, AVOID, or INSUFFICIENT_DATA. CoinGecko
supplies the market data, Solana supplies the onchain verification, and the
agent shows its work.”

Show: test result `Ran 12 tests … OK`, then repo file tree.

## Bila API key sudah datang sebelum rekaman (opsional, +20 detik)

Sisipkan setelah demo, hanya bila key benar-benar sudah diterima dan
`doctor` menunjukkan `COINGECKO_API_KEY: set (value hidden)`:

```bash
python3 -m longtail_sentinel scan --source trending --limit 5
```

Say: “And here is the same agent on live CoinGecko trending Solana pools,
with each mint verified on Solana mainnet.”

Jangan menampilkan perintah `export COINGECKO_API_KEY=...` di layar.
Bila key belum datang, lewati bagian ini — demo offline sudah cukup dan
jujur. Potong bagian lain agar total tetap ≤3:00.

## Recording checklist

- [ ] Terminal font large enough to read; window maximized.
- [ ] No API key, `.env`, email, or seed phrase visible in any frame.
- [ ] Demo clearly called synthetic; DEMO label visible.
- [ ] CoinGecko attribution visible in README/report.
- [ ] Summary line and all four labels shown.
- [ ] Test result shown (`Ran 12 tests … OK`).
- [ ] Duration checked at or below 3:00 before uploading.
- [ ] Video link viewable by anyone with the link; test in a private window.
- [ ] Simpan URL video untuk draf submit Superteam.
