from __future__ import annotations

import html
import json
from typing import Any


def render_text(report: dict[str, Any]) -> str:
    lines = [
        "LongTail Sentinel — Solana long-tail due-diligence agent",
        f"Generated: {report['generated_at']}",
        f"Mode: {report['mode']}",
        "Data: CoinGecko API (market/pool data) + Solana JSON-RPC (mint verification)",
    ]
    summary = report.get("summary") or {}
    if summary:
        by_label = summary.get("by_label") or {}
        lines.append(
            "Summary: "
            + " · ".join(f"{label} {by_label.get(label, 0)}" for label in
                         ("WATCH", "REVIEW", "AVOID", "INSUFFICIENT_DATA"))
            + f"  ({summary.get('candidates_scanned', 0)} scanned, "
              f"{summary.get('total_flags', 0)} flags)"
        )
    lines.append("")
    for item in report["candidates"]:
        pool, verdict = item["pool"], item["verdict"]
        lines.extend(
            [
                f"{pool.get('base_symbol') or '?'}  [{verdict['label']}]  score {verdict['score']}/100",
                f"  Pool: {pool.get('pool_name')} on {pool.get('dex')}",
                f"  Mint: {pool.get('base_mint')}",
                f"  Price: {_money(pool.get('price_usd'))} | Liquidity: {_money(pool.get('liquidity_usd'))} | "
                f"24h volume: {_money(pool.get('volume_24h_usd'))} | 24h: {_pct(pool.get('price_change_24h_pct'))}",
            ]
        )
        for reason in verdict["reasons"]:
            lines.append(f"  + {reason}")
        for flag in verdict["flags"]:
            lines.append(f"  ! {flag}")
        if verdict["missing_data"]:
            lines.append(f"  ? Missing: {', '.join(verdict['missing_data'])}")
        lines.append("")
    lines.append("Research triage only — not financial advice or a trading signal.")
    lines.append("Market data attribution: CoinGecko API.")
    return "\n".join(lines)


def render_html(report: dict[str, Any]) -> str:
    cards = []
    for item in report["candidates"]:
        pool, verdict, solana = item["pool"], item["verdict"], item.get("solana") or {}
        reasons = "".join(f"<li>{html.escape(x)}</li>" for x in verdict["reasons"])
        flags = "".join(f"<li>{html.escape(x)}</li>" for x in verdict["flags"])
        missing_html = (
            "<h3>Missing data</h3><ul>"
            + "".join(f"<li>{html.escape(x)}</li>" for x in verdict["missing_data"])
            + "</ul>"
            if verdict["missing_data"] else ""
        )
        concentration = (solana.get("concentration") or {}).get("top_5_pct")
        cards.append(
            f"""
            <article class="card {html.escape(verdict['label'].lower())}">
              <div class="head"><h2>{html.escape(str(pool.get('base_symbol') or '?'))}</h2>
              <span>{html.escape(verdict['label'])} · {verdict['score']}/100</span></div>
              <p class="muted">{html.escape(str(pool.get('pool_name')))} · {html.escape(str(pool.get('dex')))}</p>
              <div class="grid">
                <div><small>Price</small><b>{_money(pool.get('price_usd'))}</b></div>
                <div><small>Liquidity</small><b>{_money(pool.get('liquidity_usd'))}</b></div>
                <div><small>24h volume</small><b>{_money(pool.get('volume_24h_usd'))}</b></div>
                <div><small>24h change</small><b>{_pct(pool.get('price_change_24h_pct'))}</b></div>
                <div><small>Top-5 concentration</small><b>{_pct_plain(concentration)}</b></div>
                <div><small>Mint authority</small><b>{'active' if solana.get('mint_authority') else 'disabled / none'}</b></div>
                <div><small>Freeze authority</small><b>{'active' if solana.get('freeze_authority') else 'disabled / none'}</b></div>
                <div><small>FDV</small><b>{_money(pool.get('fdv_usd'))}</b></div>
              </div>
              <div class="bar" role="img" aria-label="Score {verdict['score']} of 100"><i style="width:{verdict['score']}%"></i></div>
              <h3>Why</h3><ul>{reasons or '<li>No positive evidence recorded.</li>'}</ul>
              <h3>Flags</h3><ul>{flags or '<li>No hard flags under the current policy.</li>'}</ul>
              {missing_html}
              <details><summary>Audit evidence</summary><pre>{html.escape(json.dumps(item, indent=2))}</pre></details>
            </article>
            """
        )
    summary = report.get("summary") or {}
    by_label = summary.get("by_label") or {}
    summary_html = (
        '<div class="chips">'
        + "".join(
            f'<span class="chip {label.lower()}">{label} {by_label.get(label, 0)}</span>'
            for label in ("WATCH", "REVIEW", "AVOID", "INSUFFICIENT_DATA")
        )
        + f'<span class="chip">{summary.get("candidates_scanned", 0)} scanned · '
          f'{summary.get("total_flags", 0)} flags</span></div>'
        if summary else ""
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LongTail Sentinel</title>
<style>
body{{font-family:Inter,system-ui,sans-serif;background:#07111f;color:#e8f1ff;margin:0;padding:32px}}
main{{max-width:1100px;margin:auto}} .sub,.muted{{color:#9db4d0}} .card{{background:#0d1b2e;border:1px solid #213a5c;border-radius:18px;padding:22px;margin:18px 0}}
.head{{display:flex;justify-content:space-between;align-items:center}} .head span{{background:#17365e;padding:7px 12px;border-radius:999px;font-weight:700}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}} .grid div{{background:#10243f;padding:13px;border-radius:12px}}
small{{display:block;color:#9db4d0}} pre{{white-space:pre-wrap;word-break:break-word;background:#07111f;padding:14px;border-radius:12px;overflow:auto}}
.watch{{border-color:#1f9d6c}} .avoid{{border-color:#c84b4b}} .review{{border-color:#d6a23a}} .insufficient_data{{border-color:#7a8aa0}}
.chips{{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}} .chip{{background:#10243f;border:1px solid #213a5c;padding:7px 12px;border-radius:999px;font-weight:700}}
.bar{{height:10px;background:#10243f;border-radius:999px;overflow:hidden;margin:14px 0}} .bar i{{display:block;height:100%;background:#35d99a}}
.review .bar i{{background:#f2c14e}} .avoid .bar i{{background:#ff7b7b}} .insufficient_data .bar i{{background:#7a8aa0}}
@media(max-width:640px){{body{{padding:16px}} .head{{flex-direction:column;align-items:flex-start;gap:8px}}}}
</style></head><body><main>
<h1>LongTail Sentinel</h1>
<p class="sub">Auditable Solana long-tail due-diligence agent · {html.escape(report['generated_at'])} · {html.escape(report['mode'])}</p>
<p>CoinGecko supplies pool, price, liquidity, volume and token metadata. Solana JSON-RPC independently verifies the mint account, authorities, supply and largest-account concentration. Every label is traceable to the evidence below.</p>
{summary_html}
{''.join(cards)}
<section class="card"><h2>Method &amp; evidence chain</h2>
<ol>
<li><b>CoinGecko API</b> discovers Solana trending/new pools and supplies price, liquidity, FDV, volume, price change, transaction flow, pool age, DEX and GT Score.</li>
<li><b>Solana JSON-RPC</b> independently verifies each mint: <code>getAccountInfo</code> (account + mint/freeze authority), <code>getTokenSupply</code>, <code>getTokenLargestAccounts</code> (concentration).</li>
<li>A transparent policy scores visible evidence only. Any hard flag blocks <b>WATCH</b>; missing evidence is listed, never invented.</li>
</ol></section>
<footer class="sub">Research triage only — not financial advice or a trading signal. Market data attribution: CoinGecko API.</footer>
</main></body></html>"""


def _money(value: Any) -> str:
    if value is None:
        return "n/a"
    value = float(value)
    if abs(value) < 0.01:
        return f"${value:.8f}".rstrip("0").rstrip(".")
    return f"${value:,.2f}"


def _pct(value: Any) -> str:
    return "n/a" if value is None else f"{float(value):+.1f}%"


def _pct_plain(value: Any) -> str:
    return "n/a" if value is None else f"{float(value):.1f}%"
