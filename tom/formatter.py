"""Format Tom's daily Top 10 briefing as Markdown, mobile-friendly HTML, and Telegram text."""

from __future__ import annotations

import html
from datetime import datetime
from typing import List
from zoneinfo import ZoneInfo

from .fetcher import NewsItem

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
BN_MONTHS = {
    1: "জানুয়ারি", 2: "ফেব্রুয়ারি", 3: "মার্চ", 4: "এপ্রিল",
    5: "মে", 6: "জুন", 7: "জুলাই", 8: "আগস্ট",
    9: "সেপ্টেম্বর", 10: "অক্টোবর", 11: "নভেম্বর", 12: "ডিসেম্বর",
}


def bn_num(n: int) -> str:
    return str(n).translate(BN_DIGITS)


def format_bn_date(tz_name: str = "Asia/Dhaka") -> tuple[str, str]:
    now = datetime.now(ZoneInfo(tz_name))
    iso_date = now.strftime("%Y-%m-%d")
    bn_date = f"{bn_num(now.day)} {BN_MONTHS[now.month]} {bn_num(now.year)}"
    return iso_date, bn_date


def _item_to_md(idx: int, item: NewsItem) -> str:
    tag = f" `{item.tag_bn}`" if item.tag_bn else ""
    lines = [
        f"### {bn_num(idx)}. {item.bn_title}{tag}",
        f"- **কী হয়েছে:** {item.bn_what_happened}",
        f"- **সহজ ভাষায় মানে:** {item.bn_simple_meaning}",
        f"- **আয় / শেখার বিষয়:** {item.bn_income_or_takeaway}",
        f"- **সূত্র:** [{item.source}]({item.url})",
        "",
    ]
    return "\n".join(lines)


def build_markdown(
    world_items: List[NewsItem],
    income_items: List[NewsItem],
    bn_date: str,
    mode_note: str,
) -> str:
    parts = [
        f"# আসসালামু আলাইকুম! আমি টম — আজকের সকালের সহজ AI রিপোর্ট",
        f"**তারিখ:** {bn_date} (সকাল ৯:৩০ — বাংলাদেশ সময়)",
        "",
        "আজ পুরো দুনিয়ায় আর্টিফিশিয়াল ইন্টেলিজেন্স (AI) নিয়ে কী হচ্ছে আর কারা কীভাবে এটা দিয়ে টাকা আয় করছে — সবকিছু একেবারে সহজ বাংলায় সাজিয়ে দিলাম।",
        "",
        "---",
        "",
        "## দুনিয়ায় AI দিয়ে কী কী ঘটছে (টপ ৭ খবর)",
        "",
    ]
    idx = 1
    for item in world_items:
        parts.append(_item_to_md(idx, item))
        idx += 1

    parts.extend([
        "---",
        "",
        "## কে কীভাবে AI দিয়ে টাকা আয় করছে (টপ ৩ খবর)",
        "",
    ])
    for item in income_items:
        parts.append(_item_to_md(idx, item))
        idx += 1

    parts.extend([
        "---",
        "",
        f"> **টমের নোট:** {mode_note}",
        "> কোনো খবরের কোনো অংশ বুঝতে কঠিন লাগলে শুধু ওই খবরের নম্বরটা আমাকে বলুন, আরও ভেঙে গল্পের মতো বুঝিয়ে দেব!",
        "",
    ])
    return "\n".join(parts)


def build_html(
    world_items: List[NewsItem],
    income_items: List[NewsItem],
    bn_date: str,
    mode_note: str,
) -> str:
    def render_card(idx: int, item: NewsItem, is_income: bool) -> str:
        badge_cls = "badge-income" if is_income else "badge-world"
        card_cls = "card card-income" if is_income else "card"
        return f"""
        <article class="{card_cls}">
          <div class="card-top">
            <span class="num">{bn_num(idx)}</span>
            <span class="badge {badge_cls}">{html.escape(item.tag_bn or ('ব্যবসা ও আয়' if is_income else 'AI খবর'))}</span>
          </div>
          <h3>{html.escape(item.bn_title)}</h3>
          <p><strong>কী হয়েছে:</strong> {html.escape(item.bn_what_happened)}</p>
          <p><strong>সহজ ভাষায় মানে:</strong> {html.escape(item.bn_simple_meaning)}</p>
          <p class="takeaway"><strong>আয় / শেখার বিষয়:</strong> {html.escape(item.bn_income_or_takeaway)}</p>
          <a class="source-link" href="{html.escape(item.url)}" target="_blank" rel="noopener">মূল খবর পড়ুন: {html.escape(item.source)} ↗</a>
        </article>"""

    cards_world = []
    idx = 1
    for item in world_items:
        cards_world.append(render_card(idx, item, False))
        idx += 1

    cards_income = []
    for item in income_items:
        cards_income.append(render_card(idx, item, True))
        idx += 1

    return f"""<!DOCTYPE html>
<html lang="bn">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>টম (Tom) — {html.escape(bn_date)} | সহজ AI নিউজ</title>
  <style>
    :root {{
      --bg: #f6f7f9;
      --surface: #ffffff;
      --text: #1c2430;
      --muted: #5b6675;
      --accent: #0f766e;
      --accent-soft: #e6f5f3;
      --income: #b45309;
      --income-soft: #fef3c7;
      --border: #e5e9f0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Noto Sans Bengali", "Hind Siliguri", system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.65;
    }}
    .wrap {{ max-width: 780px; margin: 0 auto; padding: 24px 16px 48px; }}
    header {{
      background: linear-gradient(135deg, #0f766e, #115e59);
      color: #fff;
      padding: 24px;
      border-radius: 16px;
      margin-bottom: 24px;
    }}
    header h1 {{ margin: 0 0 6px; font-size: 1.55rem; }}
    header .meta {{ opacity: 0.9; font-size: 0.95rem; margin-bottom: 8px; }}
    header p {{ margin: 0; font-size: 0.98rem; opacity: 0.95; }}
    h2 {{
      font-size: 1.2rem;
      margin: 28px 0 12px;
      padding-bottom: 6px;
      border-bottom: 2px solid var(--border);
    }}
    h2.income-h {{ border-bottom-color: #f59e0b; color: #92400e; }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px 20px;
      margin-bottom: 14px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }}
    .card-income {{ border-left: 4px solid #f59e0b; }}
    .card-top {{ display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }}
    .num {{
      display: inline-flex; align-items: center; justify-content: center;
      width: 28px; height: 28px; border-radius: 50%;
      background: var(--text); color: #fff; font-weight: 700; font-size: 0.9rem;
    }}
    .badge {{
      padding: 3px 10px; border-radius: 999px; font-size: 0.8rem; font-weight: 600;
    }}
    .badge-world {{ background: var(--accent-soft); color: var(--accent); }}
    .badge-income {{ background: var(--income-soft); color: var(--income); }}
    .card h3 {{ margin: 0 0 10px; font-size: 1.12rem; line-height: 1.4; }}
    .card p {{ margin: 6px 0; font-size: 0.96rem; color: #2d3748; }}
    .takeaway {{
      background: #f8fafc; padding: 9px 12px; border-radius: 8px;
      border-left: 3px solid var(--accent); margin-top: 10px !important;
    }}
    .card-income .takeaway {{ border-left-color: #f59e0b; background: #fffbeb; }}
    .source-link {{
      display: inline-block; margin-top: 10px; font-size: 0.88rem;
      color: var(--accent); text-decoration: none; font-weight: 600;
    }}
    .source-link:hover {{ text-decoration: underline; }}
    footer {{
      margin-top: 28px; padding: 14px 16px; border-radius: 12px;
      background: #eef2f6; color: var(--muted); font-size: 0.9rem;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>আসসালামু আলাইকুম! আমি টম</h1>
      <div class="meta">তারিখ: {html.escape(bn_date)} · প্রতিদিন সকাল ৯:৩০ (বাংলাদেশ সময়)</div>
      <p>আজ পুরো দুনিয়ায় AI দিয়ে কী হচ্ছে আর কারা কীভাবে টাকা আয় করছে — একেবারে সহজ বাংলায় আপনার জন্য সাজানো।</p>
    </header>

    <h2>দুনিয়ায় AI দিয়ে কী কী ঘটছে (টপ {bn_num(len(world_items))})</h2>
    {"".join(cards_world)}

    <h2 class="income-h">কে কীভাবে AI দিয়ে টাকা আয় করছে (টপ {bn_num(len(income_items))})</h2>
    {"".join(cards_income)}

    <footer>
      <strong>টমের নোট:</strong> {html.escape(mode_note)}<br />
      কোনো খবর বুঝতে কঠিন লাগলে শুধু ওই খবরের নম্বরটা বলুন — আমি আরও সহজ করে গল্পের মতো বুঝিয়ে দেব।
    </footer>
  </div>
</body>
</html>
"""


def build_telegram_chunks(
    world_items: List[NewsItem],
    income_items: List[NewsItem],
    bn_date: str,
    max_len: int = 3800,
) -> List[str]:
    """Split briefing into clean HTML chunks safely under Telegram's 4096-char limit."""
    header = (
        f"<b>আসসালামু আলাইকুম! আমি টম</b>\n"
        f"<b>{html.escape(bn_date)}</b> — আজকের টপ ১০ সহজ AI খবর ও আয়ের গল্প\n\n"
    )
    blocks: List[str] = [header + "<b>দুনিয়ায় AI দিয়ে কী হচ্ছে:</b>\n"]

    idx = 1
    for item in world_items:
        blocks.append(
            f"\n<b>{bn_num(idx)}. {html.escape(item.bn_title)}</b>\n"
            f"• <b>কী হয়েছে:</b> {html.escape(item.bn_what_happened)}\n"
            f"• <b>সহজ মানে:</b> {html.escape(item.bn_simple_meaning)}\n"
            f"• <b>শেখার বিষয়:</b> {html.escape(item.bn_income_or_takeaway)}\n"
            f"• <a href=\"{html.escape(item.url)}\">{html.escape(item.source)}</a>\n"
        )
        idx += 1

    blocks.append("\n\n<b>কে কীভাবে AI দিয়ে আয় করছে:</b>\n")
    for item in income_items:
        blocks.append(
            f"\n<b>{bn_num(idx)}. {html.escape(item.bn_title)}</b>\n"
            f"• <b>কী হয়েছে:</b> {html.escape(item.bn_what_happened)}\n"
            f"• <b>সহজ মানে:</b> {html.escape(item.bn_simple_meaning)}\n"
            f"• <b>আয়ের দিক:</b> {html.escape(item.bn_income_or_takeaway)}\n"
            f"• <a href=\"{html.escape(item.url)}\">{html.escape(item.source)}</a>\n"
        )
        idx += 1

    chunks: List[str] = []
    current = ""
    for block in blocks:
        if len(current) + len(block) > max_len and current:
            chunks.append(current.strip())
            current = block
        else:
            current += block
    if current.strip():
        chunks.append(current.strip())
    return chunks
