"""Main entry point for Tom (টম) daily AI news & income briefing agent."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from typing import List

from .config import REPORTS_DIR, get_settings
from .fetcher import NewsItem, fetch_all_items
from .formatter import (
    build_html,
    build_markdown,
    build_telegram_chunks,
    format_bn_date,
)
from .notifier import send_email, send_telegram
from .ranker import save_history, select_top_ten
from .simplifier import simplify_items


def _serialize_item(item: NewsItem) -> dict:
    data = asdict(item)
    data["published_at"] = item.published_at.isoformat()
    return data


def run(dry_run: bool = False, ignore_history: bool = False) -> int:
    settings = get_settings()
    iso_date, bn_date = format_bn_date(settings["timezone"])

    print(f"[টম] শুরু করছি... তারিখ: {bn_date} ({iso_date})")
    print("[টম] ইন্টারনেট থেকে AI নিউজ ও আয়ের খবর খুঁজছি...")

    all_items, warnings = fetch_all_items()
    print(f"[টম] মোট {len(all_items)}টি কাঁচা খবর পাওয়া গেছে।")
    for w in warnings:
        print(f"  সতর্কতা: {w}")

    world_top, income_top = select_top_ten(
        all_items,
        world_count=settings["top_world_count"],
        income_count=settings["top_income_count"],
        ignore_history=ignore_history,
    )
    combined: List[NewsItem] = world_top + income_top
    print(
        f"[টম] বাছাই করা হয়েছে: {len(world_top)}টি দুনিয়ার AI খবর + "
        f"{len(income_top)}টি আয়ের খবর = মোট {len(combined)}টি।"
    )

    if not combined:
        print("[টম] আজ নতুন কোনো খবর পাওয়া যায়নি।")
        return 1

    mode_used, mode_note = simplify_items(combined, settings)
    print(f"[টম] বাংলা ব্যাখ্যা মোড: {mode_used} — {mode_note}")

    md_text = build_markdown(world_top, income_top, bn_date, mode_note)
    html_text = build_html(world_top, income_top, bn_date, mode_note)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    md_path = REPORTS_DIR / f"{iso_date}.md"
    html_path = REPORTS_DIR / f"{iso_date}.html"
    json_path = REPORTS_DIR / f"{iso_date}.json"

    md_path.write_text(md_text, encoding="utf-8")
    html_path.write_text(html_text, encoding="utf-8")
    json_path.write_text(
        json.dumps(
            {
                "date": iso_date,
                "bn_date": bn_date,
                "mode": mode_used,
                "world_news": [_serialize_item(x) for x in world_top],
                "income_news": [_serialize_item(x) for x in income_top],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"[টম] রিপোর্ট সেভ হয়েছে:")
    print(f"  - Markdown: {md_path}")
    print(f"  - HTML:     {html_path}")
    print(f"  - JSON:     {json_path}")

    if not dry_run:
        save_history(combined)

    if dry_run or not settings["send_on_run"]:
        print("[টম] Dry-run মোড: Telegram/ইমেইল পাঠানো হয়নি।")
        return 0

    if settings["telegram_bot_token"] and settings["telegram_chat_id"]:
        chunks = build_telegram_chunks(world_top, income_top, bn_date)
        ok, msg = send_telegram(chunks, settings["telegram_bot_token"], settings["telegram_chat_id"])
        print(f"[টম] {'✓' if ok else '✗'} {msg}")
    else:
        print("[টম] Telegram সেট করা নেই (.env বা GitHub Secrets-এ যোগ করলে অটো মেসেজ যাবে)।")

    if settings["smtp_user"] and settings["smtp_password"] and settings["email_to"]:
        ok, msg = send_email(
            subject=f"টমের সকালের AI রিপোর্ট — {bn_date}",
            plain_md=md_text,
            html_body=html_text,
            smtp_host=settings["smtp_host"],
            smtp_port=settings["smtp_port"],
            smtp_user=settings["smtp_user"],
            smtp_password=settings["smtp_password"],
            email_to=settings["email_to"],
        )
        print(f"[টম] {'✓' if ok else '✗'} {msg}")

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="টম (Tom) — প্রতিদিন সকালের সহজ বাংলা AI নিউজ ও আয়ের খবর এজেন্ট"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="শুধু রিপোর্ট তৈরি করবে; Telegram/ইমেইল পাঠাবে না বা history আপডেট করবে না।",
    )
    parser.add_argument(
        "--ignore-history",
        action="store_true",
        help="আগে দেখানো খবরগুলোও আবার বিবেচনা করবে।",
    )
    args = parser.parse_args()
    sys.exit(run(dry_run=args.dry_run, ignore_history=args.ignore_history))


if __name__ == "__main__":
    main()
