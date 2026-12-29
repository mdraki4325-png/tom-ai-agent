"""Configuration, feed sources, and lightweight .env loader for Tom."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import List

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
HISTORY_FILE = DATA_DIR / "history.json"


def load_dotenv(env_path: Path | None = None) -> None:
    """Load simple KEY=VALUE pairs from .env without external dependencies."""
    path = env_path or (BASE_DIR / ".env")
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


@dataclass(frozen=True)
class FeedSource:
    name: str
    url: str
    category: str  # "world" or "income"
    kind: str = "rss"  # "rss" or "hn_api"
    weight: float = 1.0


# Free, reliable, no-API-key-needed sources verified reachable
FEEDS: List[FeedSource] = [
    # --- World AI Tech News ---
    FeedSource(
        name="The Verge AI",
        url="https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
        category="world",
        weight=1.35,
    ),
    FeedSource(
        name="VentureBeat AI",
        url="https://feeds.feedburner.com/venturebeat/SZYF",
        category="world",
        weight=1.25,
    ),
    FeedSource(
        name="MIT Technology Review",
        url="https://www.technologyreview.com/feed/",
        category="world",
        weight=1.3,
    ),
    FeedSource(
        name="OpenAI News",
        url="https://openai.com/news/rss.xml",
        category="world",
        weight=1.45,
    ),
    FeedSource(
        name="Google AI Blog",
        url="https://blog.google/technology/ai/rss/",
        category="world",
        weight=1.4,
    ),
    FeedSource(
        name="Ars Technica Tech",
        url="https://feeds.arstechnica.com/arstechnica/technology-lab",
        category="world",
        weight=1.1,
    ),
    FeedSource(
        name="TechCrunch AI (Google News)",
        url="https://news.google.com/rss/search?q=site:techcrunch.com+artificial+intelligence+when:7d&hl=en-US&gl=US&ceid=US:en",
        category="world",
        weight=1.35,
    ),
    FeedSource(
        name="Global AI Headlines (Google News)",
        url="https://news.google.com/rss/search?q=(artificial+intelligence+OR+AI+agent+OR+ChatGPT+OR+Gemini+OR+Claude)+when:3d&hl=en-US&gl=US&ceid=US:en",
        category="world",
        weight=1.15,
    ),
    FeedSource(
        name="Hacker News AI",
        url="https://hn.algolia.com/api/v1/search_by_date?query=AI&tags=story&numericFilters=points>25&hitsPerPage=25",
        category="world",
        kind="hn_api",
        weight=1.2,
    ),
    # --- AI Income, Startups & Monetization Stories ---
    FeedSource(
        name="AI Income & Startup Revenue (Google News)",
        url="https://news.google.com/rss/search?q=(%22making+money+with+AI%22+OR+%22AI+startup%22+revenue+OR+%22solo+founder%22+AI+MRR+OR+%22monetize%22+AI)+when:14d&hl=en-US&gl=US&ceid=US:en",
        category="income",
        weight=1.45,
    ),
    FeedSource(
        name="AI Business & Agents Revenue (Google News)",
        url="https://news.google.com/rss/search?q=(%22AI+agency%22+OR+%22AI+agents%22+revenue+OR+%22earn+with+AI%22+OR+%22side+hustle%22+AI)+when:14d&hl=en-US&gl=US&ceid=US:en",
        category="income",
        weight=1.35,
    ),
    FeedSource(
        name="Indie AI Products (Hacker News)",
        url="https://hn.algolia.com/api/v1/search?query=AI+MRR+OR+revenue+OR+SaaS&tags=story&numericFilters=points>15&hitsPerPage=20",
        category="income",
        kind="hn_api",
        weight=1.3,
    ),
]


def get_settings() -> dict:
    load_dotenv()
    return {
        "timezone": os.getenv("TIMEZONE", "Asia/Dhaka"),
        "top_world_count": int(os.getenv("TOP_WORLD_NEWS_COUNT", "7")),
        "top_income_count": int(os.getenv("TOP_INCOME_NEWS_COUNT", "3")),
        "gemini_api_key": os.getenv("GEMINI_API_KEY", "").strip(),
        "gemini_model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        "openai_api_key": os.getenv("OPENAI_API_KEY", "").strip(),
        "openai_model": os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
        "telegram_bot_token": os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        "telegram_chat_id": os.getenv("TELEGRAM_CHAT_ID", "").strip(),
        "smtp_host": os.getenv("SMTP_HOST", "smtp.gmail.com").strip(),
        "smtp_port": int(os.getenv("SMTP_PORT", "587")),
        "smtp_user": os.getenv("SMTP_USER", "").strip(),
        "smtp_password": os.getenv("SMTP_PASSWORD", "").strip(),
        "email_to": os.getenv("EMAIL_TO", "").strip(),
        "send_on_run": os.getenv("SEND_ON_RUN", "true").lower() == "true",
    }


USER_AGENT = (
    "Mozilla/5.0 (compatible; TomAINewsAgent/1.0; +https://github.com/tom-ai-agent)"
)
HTTP_TIMEOUT = 15
