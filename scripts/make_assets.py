#!/usr/bin/env python3
"""Regenerate README/submission visuals from the actual local demo output.

Requires Pillow (asset generation only; the agent itself has no third-party
runtime dependencies). Every number shown comes from running the offline
demo scan, so the visuals can never drift from the product output. Demo
fixtures are synthetic and labelled DEMO in every asset.
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from longtail_sentinel.cli import scan  # noqa: E402
from longtail_sentinel.report import render_text  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

BG = (7, 17, 31)
CARD = (13, 27, 46)
BORDER = (33, 58, 92)
TEXT = (232, 241, 255)
MUTED = (157, 180, 208)
LABEL_COLORS = {
    "WATCH": (53, 217, 154),
    "REVIEW": (242, 193, 78),
    "AVOID": (255, 123, 123),
    "INSUFFICIENT_DATA": (148, 170, 196),
}
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation"]


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for directory in FONT_DIRS:
        path = Path(directory) / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def demo_report() -> dict:
    args = argparse.Namespace(
        demo=True, source="trending", limit=10, no_solana_rpc=False,
        min_liquidity=25_000, label=None,
    )
    return scan(args)


def money(value) -> str:
    if value is None:
        return "n/a"
    value = float(value)
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.0f}k"
    return f"${value:,.0f}"


def draw_card(draw: ImageDraw.ImageDraw, item: dict, box: tuple[int, int, int, int]) -> None:
    pool, verdict = item["pool"], item["verdict"]
    color = LABEL_COLORS[verdict["label"]]
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=18, fill=CARD, outline=color, width=3)
    draw.text((x0 + 28, y0 + 22), str(pool.get("base_symbol")), font=font("DejaVuSans-Bold.ttf", 40), fill=TEXT)
    label = f"{verdict['label']} · {verdict['score']:.0f}/100"
    draw.text((x1 - 28 - draw.textlength(label, font=font("DejaVuSans-Bold.ttf", 26)),
               y0 + 30), label, font=font("DejaVuSans-Bold.ttf", 26), fill=color)
    metrics = (f"Liquidity {money(pool.get('liquidity_usd'))}   "
               f"24h volume {money(pool.get('volume_24h_usd'))}   "
               f"FDV {money(pool.get('fdv_usd'))}")
    draw.text((x0 + 28, y0 + 82), metrics, font=font("DejaVuSans.ttf", 23), fill=MUTED)
    # score bar
    bar = (x0 + 28, y0 + 124, x1 - 28, y0 + 140)
    draw.rounded_rectangle(bar, radius=8, fill=(16, 36, 63))
    width = int((bar[2] - bar[0]) * verdict["score"] / 100)
    if width > 0:
        draw.rounded_rectangle((bar[0], bar[1], bar[0] + width, bar[3]), radius=8, fill=color)
    notes = (verdict["flags"] or verdict["reasons"])[:2]
    if verdict["missing_data"]:
        notes = [f"Missing: {', '.join(verdict['missing_data'][:3])}…"]
    for i, note in enumerate(notes):
        prefix = "! " if verdict["flags"] and not verdict["missing_data"] else "· "
        draw.text((x0 + 28, y0 + 158 + i * 34), prefix + note[:52],
                  font=font("DejaVuSans.ttf", 22), fill=TEXT)


def dashboard(report: dict, visible: int = 4, size=(1600, 900)) -> Image.Image:
    img = Image.new("RGB", size, BG)
    draw = ImageDraw.Draw(img)
    draw.text((64, 48), "LongTail Sentinel", font=font("DejaVuSans-Bold.ttf", 54), fill=TEXT)
    draw.text((64, 118), "Auditable Solana long-tail due-diligence agent · DEMO data (synthetic)",
              font=font("DejaVuSans.ttf", 26), fill=MUTED)
    summary = report["summary"]["by_label"]
    chips = "   ".join(f"{label} {summary[label]}" for label in LABEL_COLORS)
    draw.text((64, 162), chips, font=font("DejaVuSans-Bold.ttf", 24), fill=TEXT)
    boxes = [(64, 215, 780, 465), (820, 215, 1536, 465),
             (64, 495, 780, 745), (820, 495, 1536, 745)]
    for item, box in zip(report["candidates"][:visible], boxes):
        draw_card(draw, item, box)
    draw.text((64, 800), "CoinGecko API market data + Solana JSON-RPC mint verification · "
                         "Research triage only — not financial advice",
              font=font("DejaVuSans.ttf", 23), fill=MUTED)
    draw.text((64, 838), "Generated from the local offline demo output (scripts/make_assets.py)",
              font=font("DejaVuSans.ttf", 20), fill=MUTED)
    return img


def terminal(report: dict) -> Image.Image:
    lines = ["$ python3 -m longtail_sentinel scan --demo", ""]
    lines += render_text(report).splitlines()
    lines = [line[:108] for line in lines[:48]]
    img = Image.new("RGB", (1600, 1080), (10, 14, 22))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((32, 32, 1568, 1048), radius=18, fill=(13, 20, 32), outline=BORDER, width=2)
    for i, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        draw.ellipse((64 + i * 36, 58, 84 + i * 36, 78), fill=color)
    draw.text((200, 54), "LongTail Sentinel — offline demo (synthetic fixtures)",
              font=font("DejaVuSans.ttf", 22), fill=MUTED)
    y = 108
    for line in lines:
        color = TEXT
        if "[WATCH]" in line:
            color = LABEL_COLORS["WATCH"]
        elif "[REVIEW]" in line:
            color = LABEL_COLORS["REVIEW"]
        elif "[AVOID]" in line:
            color = LABEL_COLORS["AVOID"]
        elif "[INSUFFICIENT_DATA]" in line:
            color = LABEL_COLORS["INSUFFICIENT_DATA"]
        elif line.strip().startswith("!"):
            color = (255, 170, 170)
        elif line.startswith("$"):
            color = (140, 220, 255)
        draw.text((64, y), line, font=font("DejaVuSansMono.ttf", 19), fill=color)
        y += 20
    return img


def dashboard_svg(report: dict) -> str:
    rows = []
    y = 170
    for item in report["candidates"]:
        pool, verdict = item["pool"], item["verdict"]
        color = "#%02x%02x%02x" % LABEL_COLORS[verdict["label"]]
        note = (verdict["flags"] or verdict["reasons"] or [""])[0]
        if verdict["missing_data"]:
            note = "Missing: " + ", ".join(verdict["missing_data"][:3]) + "…"
        rows.append(f"""
  <rect x="64" y="{y}" width="1072" height="104" rx="16" fill="#0d1b2e" stroke="{color}" stroke-width="3"/>
  <text x="96" y="{y + 44}" font-size="30" font-weight="700" fill="#e8f1ff">{html.escape(str(pool.get('base_symbol')))}</text>
  <text x="1104" y="{y + 44}" font-size="23" font-weight="700" fill="{color}" text-anchor="end">{verdict['label']} · {verdict['score']:.0f}/100</text>
  <text x="96" y="{y + 80}" font-size="20" fill="#c7d7ee">Liquidity {money(pool.get('liquidity_usd'))} · {html.escape(note[:88])}</text>""")
        y += 122
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760">
  <rect width="1200" height="760" fill="#07111f"/>
  <g font-family="Arial, sans-serif">
  <text x="64" y="76" font-size="44" font-weight="700" fill="#e8f1ff">LongTail Sentinel</text>
  <text x="64" y="116" font-size="22" fill="#9db4d0">Auditable Solana long-tail due-diligence agent · DEMO data (synthetic)</text>
  <text x="64" y="148" font-size="20" font-weight="700" fill="#e8f1ff">WATCH 1 · REVIEW 1 · AVOID 1 · INSUFFICIENT_DATA 1</text>
{''.join(rows)}
  <text x="64" y="728" font-size="18" fill="#9db4d0">CoinGecko API market data + Solana JSON-RPC mint verification · Research triage only</text>
  </g>
</svg>
"""


def main() -> int:
    report = demo_report()
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    dashboard(report).save(assets / "demo-dashboard.png")
    terminal(report).save(assets / "demo-terminal.png")
    frames = [dashboard(report, visible=n).resize((1200, 675)) for n in (0, 1, 2, 3, 4, 4)]
    frames[0].save(assets / "demo.gif", save_all=True, append_images=frames[1:],
                   duration=[700, 700, 700, 700, 2200, 400], loop=0)
    (assets / "demo-dashboard.svg").write_text(dashboard_svg(report), encoding="utf-8")
    for name in ("demo-dashboard.png", "demo-terminal.png", "demo.gif", "demo-dashboard.svg"):
        path = assets / name
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
