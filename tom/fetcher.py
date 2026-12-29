"""Fetch AI news and income stories from RSS/Atom feeds and Hacker News API."""

from __future__ import annotations

import html
import json
import re
import ssl
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import List

from .config import FEEDS, HTTP_TIMEOUT, USER_AGENT, FeedSource

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


@dataclass
class NewsItem:
    title: str
    url: str
    source: str
    category: str  # "world" or "income"
    summary: str = ""
    published_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    weight: float = 1.0
    points: int = 0
    score: float = 0.0
    # Filled by simplifier in easy Bengali:
    bn_title: str = ""
    bn_what_happened: str = ""
    bn_simple_meaning: str = ""
    bn_income_or_takeaway: str = ""
    tag_bn: str = ""


def _clean_text(raw: str | None, max_len: int = 420) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = WS_RE.sub(" ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rsplit(" ", 1)[0] + "…"
    return text


def _parse_datetime(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(timezone.utc)
    raw = raw.strip()
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        pass
    try:
        normalized = raw.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


def _http_get(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/atom+xml, application/xml, application/json, text/xml;q=0.9, */*;q=0.8",
        },
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT, context=ctx) as resp:
        return resp.read()


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _fetch_rss(feed: FeedSource, limit: int = 18) -> List[NewsItem]:
    raw_xml = _http_get(feed.url)
    root = ET.fromstring(raw_xml)
    items: List[NewsItem] = []

    for elem in root.iter():
        lname = _local_name(elem.tag)
        if lname not in ("item", "entry"):
            continue
        title = ""
        link = ""
        desc = ""
        pub = ""
        source_label = feed.name

        for child in elem:
            cname = _local_name(child.tag)
            if cname == "title" and not title:
                title = _clean_text(child.text, 220)
            elif cname == "link" and not link:
                href = child.attrib.get("href")
                if href:
                    link = href.strip()
                elif child.text:
                    link = child.text.strip()
            elif cname in ("description", "summary", "content") and not desc:
                desc = _clean_text(child.text, 420)
            elif cname in ("pubdate", "published", "updated") and not pub:
                pub = (child.text or "").strip()
            elif cname == "source" and child.text:
                source_label = _clean_text(child.text, 60)

        if not title or not link:
            continue

        # Google News titles often end with " - Publisher Name"
        if " - " in title and "Google News" in feed.name:
            parts = title.rsplit(" - ", 1)
            if len(parts[1]) <= 40:
                title = parts[0].strip()
                if source_label == feed.name:
                    source_label = parts[1].strip()

        items.append(
            NewsItem(
                title=title,
                url=link,
                source=source_label,
                category=feed.category,
                summary=desc,
                published_at=_parse_datetime(pub),
                weight=feed.weight,
            )
        )
        if len(items) >= limit:
            break
    return items


def _fetch_hn(feed: FeedSource, limit: int = 18) -> List[NewsItem]:
    data = json.loads(_http_get(feed.url).decode("utf-8", errors="replace"))
    items: List[NewsItem] = []
    for hit in data.get("hits", []):
        title = _clean_text(hit.get("title"), 220)
        url = (hit.get("url") or "").strip()
        if not url and hit.get("objectID"):
            url = f"https://news.ycombinator.com/item?id={hit['objectID']}"
        if not title or not url:
            continue
        points = int(hit.get("points") or 0)
        num_comments = int(hit.get("num_comments") or 0)
        summary = f"Hacker News আলোচনা: {points} পয়েন্ট এবং {num_comments} টি মন্তব্য।"
        items.append(
            NewsItem(
                title=title,
                url=url,
                source="Hacker News",
                category=feed.category,
                summary=summary,
                published_at=_parse_datetime(hit.get("created_at")),
                weight=feed.weight,
                points=points,
            )
        )
        if len(items) >= limit:
            break
    return items


def fetch_all_items(feeds: List[FeedSource] | None = None) -> tuple[List[NewsItem], List[str]]:
    """Fetch from all configured feeds; return (items, warnings)."""
    import time

    target_feeds = feeds or FEEDS
    all_items: List[NewsItem] = []
    warnings: List[str] = []
    last_was_gnews = False

    for feed in target_feeds:
        is_gnews = "news.google.com" in feed.url
        if is_gnews and last_was_gnews:
            time.sleep(0.8)
        last_was_gnews = is_gnews
        try:
            if feed.kind == "hn_api":
                fetched = _fetch_hn(feed)
            else:
                fetched = _fetch_rss(feed)
            all_items.extend(fetched)
        except (urllib.error.URLError, TimeoutError, ET.ParseError, json.JSONDecodeError, ValueError) as exc:
            warnings.append(f"[{feed.name}] লোড হয়নি: {exc}")
        except Exception as exc:
            warnings.append(f"[{feed.name}] অপ্রত্যাশিত সমস্যা: {exc}")

    return all_items, warnings
