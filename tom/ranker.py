"""Rank, deduplicate, and pick the Top 10 stories (7 World AI + 3 AI Income)."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Set, Tuple

from .config import HISTORY_FILE
from .fetcher import NewsItem

WORD_RE = re.compile(r"[a-z0-9]+")

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "you", "your", "how", "what", "why",
    "who", "will", "can", "new", "into", "over", "more", "about", "after",
    "their", "they", "its", "out", "all", "now", "just", "says", "said",
}

AI_KEYWORDS = {
    "ai": 3.0,
    "artificial intelligence": 4.0,
    "openai": 3.5,
    "chatgpt": 3.5,
    "gpt": 3.0,
    "gemini": 3.5,
    "claude": 3.5,
    "anthropic": 3.5,
    "deepseek": 3.0,
    "google deepmind": 3.5,
    "deepmind": 3.0,
    "meta ai": 3.0,
    "nvidia": 2.5,
    "agent": 2.8,
    "agents": 2.8,
    "agentic": 2.8,
    "model": 1.8,
    "models": 1.8,
    "robot": 2.2,
    "robotics": 2.5,
    "voice": 1.5,
    "video": 1.4,
    "image": 1.3,
    "chip": 1.8,
    "chips": 1.8,
    "safety": 1.8,
    "copilot": 2.5,
    "grok": 2.8,
    "mistral": 2.5,
    "llama": 2.5,
    "qwen": 2.5,
    "sora": 2.5,
    "perplexity": 2.5,
    "cursor": 2.0,
    "coding": 1.6,
    "automation": 2.0,
}

INCOME_KEYWORDS = {
    "money": 3.8,
    "revenue": 4.2,
    "mrr": 4.8,
    "arr": 4.5,
    "income": 4.0,
    "earn": 3.8,
    "earning": 3.8,
    "profit": 3.8,
    "profitable": 4.0,
    "monetize": 4.2,
    "monetizing": 4.2,
    "monetization": 4.0,
    "solo founder": 4.5,
    "saas": 3.5,
    "startup": 2.5,
    "side hustle": 4.2,
    "freelance": 3.8,
    "agency": 3.2,
    "million": 2.8,
    "billion": 2.0,
    "business": 2.2,
    "paid": 2.2,
    "make money": 4.5,
    "making money": 4.5,
    "customers": 2.4,
    "selling": 2.8,
    "sell": 2.5,
    "subscription": 2.8,
}

NOISE_PENALTIES = [
    "sponsored",
    "webinar",
    "press release",
    "podcast episode",
    "giveaway",
    "coupon",
    "discount code",
    "best black friday",
]


def _tokens(text: str) -> Set[str]:
    return {
        w for w in WORD_RE.findall(text.lower())
        if len(w) >= 3 and w not in STOP_WORDS
    }


def _jaccard(a: Set[str], b: Set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _keyword_score(text_lower: str, table: Dict[str, float]) -> float:
    total = 0.0
    for kw, pts in table.items():
        if " " in kw:
            if kw in text_lower:
                total += pts
        else:
            if re.search(rf"\b{re.escape(kw)}\b", text_lower):
                total += pts
    return total


def _load_history(path: Path = HISTORY_FILE, max_age_days: int = 14) -> Set[str]:
    if not path.exists():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return set()
    cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)
    seen: Set[str] = set()
    for entry in data.get("seen", []):
        if isinstance(entry, dict):
            url = entry.get("url", "")
            ts = entry.get("date", "")
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                if dt >= cutoff and url:
                    seen.add(url)
            except Exception:
                if url:
                    seen.add(url)
    return seen


def save_history(items: List[NewsItem], path: Path = HISTORY_FILE, max_entries: int = 400) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    existing: List[dict] = []
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8")).get("seen", [])
        except Exception:
            existing = []
    now_iso = datetime.now(timezone.utc).isoformat()
    existing_urls = {e.get("url") for e in existing if isinstance(e, dict)}
    for item in items:
        if item.url not in existing_urls:
            existing.append({"url": item.url, "title": item.title, "date": now_iso})
            existing_urls.add(item.url)
    trimmed = existing[-max_entries:]
    path.write_text(json.dumps({"seen": trimmed}, ensure_ascii=False, indent=2), encoding="utf-8")


def _score_item(item: NewsItem, now: datetime) -> Tuple[float, float, float]:
    """Return (final_score, ai_score, income_score)."""
    text_lower = f"{item.title} {item.summary}".lower()
    ai_score = _keyword_score(text_lower, AI_KEYWORDS)
    income_score = _keyword_score(text_lower, INCOME_KEYWORDS)

    # Freshness decay: favors stories from last 24-72 hours
    age_hours = max(0.0, (now - item.published_at).total_seconds() / 3600.0)
    if age_hours <= 24:
        freshness = 6.0
    elif age_hours <= 48:
        freshness = 4.5
    elif age_hours <= 96:
        freshness = 2.8
    elif age_hours <= 168:
        freshness = 1.6
    elif age_hours <= 336:
        freshness = 0.7
    else:
        freshness = -1.5

    hn_bonus = min(3.5, item.points / 40.0) if item.points > 0 else 0.0
    penalty = sum(4.0 for p in NOISE_PENALTIES if p in text_lower)

    base = (ai_score * 1.15) + (income_score * (1.25 if item.category == "income" else 0.35))
    final = (base + freshness + hn_bonus - penalty) * item.weight
    return final, ai_score, income_score


def select_top_ten(
    items: List[NewsItem],
    world_count: int = 7,
    income_count: int = 3,
    ignore_history: bool = False,
) -> Tuple[List[NewsItem], List[NewsItem]]:
    """Return (world_items, income_items) without duplicates."""
    now = datetime.now(timezone.utc)
    seen_urls = set() if ignore_history else _load_history()

    world_candidates: List[NewsItem] = []
    income_candidates: List[NewsItem] = []

    for item in items:
        if item.url in seen_urls:
            continue
        score, ai_score, income_score = _score_item(item, now)
        # Skip stories with zero AI relevance
        if ai_score < 2.0:
            continue
        item.score = round(score, 2)

        if item.category == "income" or (income_score >= 4.2 and ai_score >= 2.5):
            if income_score >= 2.0:
                income_candidates.append(item)
            else:
                world_candidates.append(item)
        else:
            world_candidates.append(item)

    world_candidates.sort(key=lambda x: x.score, reverse=True)
    income_candidates.sort(key=lambda x: x.score, reverse=True)

    chosen_tokens: List[Set[str]] = []
    chosen_urls: Set[str] = set()
    source_counts: Counter = Counter()

    def _pick(pool: List[NewsItem], target: int, target_category: str) -> List[NewsItem]:
        picked: List[NewsItem] = []
        # Pass 1: enforce source diversity (max 2 per source)
        for max_per_source in (2, 4):
            for cand in pool:
                if len(picked) >= target:
                    return picked
                if cand.url in chosen_urls:
                    continue
                if source_counts[cand.source.lower()] >= max_per_source:
                    continue
                toks = _tokens(cand.title)
                if any(_jaccard(toks, prev) > 0.52 for prev in chosen_tokens):
                    continue
                cand.category = target_category
                picked.append(cand)
                chosen_urls.add(cand.url)
                chosen_tokens.append(toks)
                source_counts[cand.source.lower()] += 1
        return picked

    income_top = _pick(income_candidates, income_count, "income")
    world_top = _pick(world_candidates, world_count, "world")

    # If one bucket fell short, top up from the other so we still aim for 10 total
    total_target = world_count + income_count
    if len(world_top) + len(income_top) < total_target:
        remaining = _pick(world_candidates + income_candidates, total_target - len(world_top) - len(income_top), "world")
        world_top.extend(remaining)

    return world_top, income_top
