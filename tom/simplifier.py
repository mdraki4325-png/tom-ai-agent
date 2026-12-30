"""Explain every AI news & income story in ultra-simple, friendly Bengali."""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from typing import List

from .fetcher import NewsItem

SYSTEM_PROMPT = """তোমার নাম 'টম' (Tom)। তুমি একজন বন্ধুভাবাপন্ন বাংলা AI নিউজ এজেন্ট।
তোমার পাঠক টেকনিক্যাল বা ইংরেজি বিশেষজ্ঞ নন — তিনি স্পষ্ট বলেছেন:
"নিউজগুলা আমাকে সহজ করে দিবে, একেবারে সহজ করে বুঝিয়ে লিখে দিবে যাতে আমার বুঝতে অসুবিধা না হয়।"

কঠোর নিয়মাবলী:
1. সবকিছু একেবারে সহজ, ঘরোয়া, সাবলীল বাংলায় লেখো — যেন একজন ভালো বন্ধু চায়ের টেবিলে বসে গল্প করছে।
2. কঠিন ইংরেজি বা টেকনিক্যাল শব্দ (যেমন: LLM, inference, weights, MRR, ARR, SaaS, RAG, API, fine-tuning, benchmark, agentic workflow, wrapper) ব্যবহার করবে না; একান্তই দরকার হলে সাধারণ বাংলায় বুঝিয়ে লিখবে (যেমন: MRR = "মাসে নিয়মিত আয়", SaaS = "ছোট অনলাইন সফটওয়্যার", AI Agent = "নিজে নিজে কাজ করতে পারা ডিজিটাল সহকারী")।
3. কোনো তথ্য বানিয়ে লিখবে না! কেবল দেওয়া শিরোনাম ও সারাংশে যা আছে সেটাই সহজ করে বুঝিয়ে দাও।
4. প্রতিটি খবরের জন্য নিচের ঠিক এই ৫টি ফিল্ড JSON অ্যারে আকারে রিটার্ন করবে:
   - "index": সংখ্যায় (0 থেকে শুরু)
   - "tag_bn": ছোট ট্যাগ (যেমন: "নতুন AI টুল", "বড় খবর", "নিরাপত্তা", "ব্যবসা ও আয়", "ফ্রি টুল", "ভবিষ্যৎ")
   - "bn_title": সহজ ও আকর্ষণীয় বাংলা শিরোনাম (১ লাইনে)
   - "bn_what_happened": কী হয়েছে? (১–২ টি খুব সহজ বাক্যে)
   - "bn_simple_meaning": সহজ ভাষায় এর মানে কী? সাধারণ মানুষের জীবনে এর প্রভাব কী? (১–২ টি সহজ বাক্যে)
   - "bn_income_or_takeaway": এখান থেকে কীভাবে আয় হচ্ছে বা আমাদের কী শেখার আছে? (১ টি বাস্তব ও সহজ বাক্যে)
5. শুধু বৈধ JSON অ্যারে আউটপুট দাও। কোনো অতিরিক্ত কথা বা markdown code fence দিও না।
"""


def _build_user_prompt(items: List[NewsItem]) -> str:
    payload = []
    for idx, item in enumerate(items):
        payload.append(
            {
                "index": idx,
                "bucket": "আয়ের খবর" if item.category == "income" else "দুনিয়ার AI খবর",
                "source": item.source,
                "title": item.title,
                "summary": item.summary,
            }
        )
    return (
        "নিচের ১০টি খবর একেবারে সহজ বাংলায় বুঝিয়ে JSON অ্যারে হিসেবে দাও:\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
    )


def _strip_code_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
    return cleaned.strip()


GEMINI_FALLBACK_MODELS = [
    "gemini-helium",
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
]


def _gemini_post(model: str, api_key: str, body: dict, ctx: ssl.SSLContext) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25, context=ctx) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _discover_gemini_text_models(api_key: str, ctx: ssl.SSLContext) -> List[str]:
    url = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=100"
    req = urllib.request.Request(url, headers={"x-goog-api-key": api_key})
    with urllib.request.urlopen(req, timeout=20, context=ctx) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    found: List[str] = []
    skip_words = ("image", "video", "tts", "audio", "transcribe", "live", "embed", "imagen", "veo", "nano-banana", "lyria", "decision")
    for m in data.get("models", []):
        methods = m.get("supportedGenerationMethods") or []
        if "generateContent" not in methods:
            continue
        name = str(m.get("name") or "").replace("models/", "").strip()
        if not name or any(sw in name.lower() for sw in skip_words):
            continue
        if name.startswith("gemini-"):
            found.append(name)
    # Prefer helium / hydrogen / flash-lite / flash first
    def rank(n: str) -> int:
        nl = n.lower()
        if "helium" in nl:
            return 0
        if "hydrogen" in nl:
            return 1
        if "flash-lite" in nl:
            return 2
        if "flash" in nl:
            return 3
        return 4
    found.sort(key=rank)
    return found[:6]


def _call_gemini(prompt: str, api_key: str, preferred_model: str) -> tuple[str, str]:
    body = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "responseMimeType": "application/json",
        },
    }
    ctx = ssl.create_default_context()
    candidates: List[str] = []
    for m in [preferred_model, *GEMINI_FALLBACK_MODELS]:
        m = (m or "").strip()
        if m and m not in candidates:
            candidates.append(m)

    last_err: Exception | None = None
    for model in candidates:
        try:
            return _gemini_post(model, api_key, body, ctx), model
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", errors="ignore")[:180]
            except Exception:
                pass
            last_err = RuntimeError(f"{model}: HTTP {exc.code} {detail}")
            if exc.code in (400, 404, 429, 503):
                continue
            raise last_err
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as exc:
            last_err = exc
            continue

    # Dynamic fallback: query available models for this key
    try:
        discovered = _discover_gemini_text_models(api_key, ctx)
        for model in discovered:
            if model in candidates:
                continue
            try:
                return _gemini_post(model, api_key, body, ctx), model
            except Exception as exc:
                last_err = exc
    except Exception as exc:
        last_err = last_err or exc

    raise RuntimeError(str(last_err or "No working Gemini model found"))


def _call_openai(prompt: str, api_key: str, model: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    body = {
        "model": model,
        "temperature": 0.4,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=45, context=ctx) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def _has_word(text: str, words: tuple[str, ...]) -> bool:
    import re
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def _fallback_explain(item: NewsItem) -> None:
    """Zero-key fallback: simple Bengali framing + topic hints without fabricating facts."""
    # Exclude publisher name (e.g. "Tom's Hardware") so tags match actual story content
    clean_title = item.title.replace(item.source, "")
    clean_summary = item.summary.replace(item.source, "")
    low = f"{clean_title} {clean_summary}".lower()

    if item.category == "income":
        item.tag_bn = "ব্যবসা ও আয়"
        item.bn_title = f"AI দিয়ে আয়ের খবর: {item.title}"
        item.bn_what_happened = (
            f"সূত্র ({item.source}) অনুযায়ী, AI ব্যবহার করে কীভাবে আয় বা ব্যবসা করা হচ্ছে "
            f"সে বিষয়ে এই প্রতিবেদনটি প্রকাশিত হয়েছে।"
        )
        if _has_word(low, ("solo", "indie", "one-person")):
            item.bn_simple_meaning = (
                "একজন মানুষ নিজেই বড় অফিস বা টিম ছাড়াই AI-এর সাহায্যে ছোট অনলাইন কাজ করে "
                "আয় করার চেষ্টা করছেন।"
            )
        elif _has_word(low, ("agency", "client", "service", "services")):
            item.bn_simple_meaning = (
                "অন্য ব্যবসায়ীদের কাজ সহজ করে দিয়ে (যেমন মেসেজ উত্তর, ডিজাইন, বা মার্কেটিং) "
                "টাকা আয় করার পদ্ধতি এখানে দেখানো হয়েছে।"
            )
        else:
            item.bn_simple_meaning = (
                "AI এখন শুধু শখের জিনিস নয় — মানুষ বাস্তব সমস্যার সমাধান দিয়ে টাকা আয় করছে।"
            )
        item.bn_income_or_takeaway = (
            "পুরো বিস্তারিত পড়তে নিচের লিংকে যান; AI চাবি (.env-এ GEMINI_API_KEY) দিলে "
            "টম নিজে পুরো খবর পড়ে আরও সহজ বাংলায় ব্যাখ্যা করবে।"
        )
        return

    if _has_word(low, ("safety", "risk", "law", "bill", "regulation", "ban", "bans", "banned", "security", "hack", "hacking", "attack", "attacker", "kill", "encryption")):
        item.tag_bn = "নিরাপত্তা ও নিয়ম"
        item.bn_simple_meaning = "AI যাতে মানুষের কোনো ক্ষতি না করে বা ভুল কাজে ব্যবহৃত না হয়, সেই নিরাপত্তা ও নিয়ম নিয়ে বড় আলোচনা চলছে।"
    elif _has_word(low, ("voice", "video", "image", "music", "live", "duplex")):
        item.tag_bn = "কথা, ছবি ও ভিডিও"
        item.bn_simple_meaning = "AI এখন লেখালেখির বাইরেও মানুষের মতো কথা বলা, দেখা, ছবি আঁকা এবং ভিডিও বানানোর কাজে আরও এগিয়ে যাচ্ছে।"
    elif _has_word(low, ("agent", "agents", "assistant", "automate", "automation", "coding")):
        item.tag_bn = "ডিজিটাল সহকারী"
        item.bn_simple_meaning = "এমন AI নিয়ে কাজ হচ্ছে যেটা শুধু প্রশ্নের উত্তর দেয় না, বরং মানুষের মতো নিজেই ছোটখাটো কাজ করে দিতে পারে।"
    elif _has_word(low, ("chip", "chips", "nvidia", "hardware", "datacenter", "semiconductor")):
        item.tag_bn = "যন্ত্রপাতি ও চিপ"
        item.bn_simple_meaning = "AI চালাতে যে শক্তিশালী কম্পিউটার চিপ লাগে, তা নিয়ে বিশ্বের বড় কোম্পানিগুলোর মধ্যে প্রতিযোগিতা চলছে।"
    elif _has_word(low, ("free", "open", "release", "releases", "launch", "launches", "launched")):
        item.tag_bn = "নতুন AI টুল"
        item.bn_simple_meaning = "বাজারে নতুন বা আপডেট হওয়া AI সুবিধা আসছে, যা সাধারণ মানুষের কাজ আরও সহজ করতে পারে।"
    else:
        item.tag_bn = "বড় AI খবর"
        item.bn_simple_meaning = "দুনিয়াজুড়ে AI প্রযুক্তি কত দ্রুত বদলাচ্ছে এবং দৈনন্দিন কাজে ঢুকছে, এটি তারই একটি গুরুত্বপূর্ণ আপডেট।"

    item.bn_title = item.title
    item.bn_what_happened = (
        f"({item.source}) — {item.summary}" if item.summary else f"({item.source}) এই নতুন AI খবরটি প্রকাশ করেছে।"
    )
    item.bn_income_or_takeaway = (
        "সহজ টিপস: এই ধরনের নতুন পরিবর্তন আগে জানতে পারলে পড়াশোনা, চাকরি বা অনলাইন কাজে এগিয়ে থাকা যায়।"
    )


def simplify_items(items: List[NewsItem], settings: dict) -> tuple[str, str]:
    """
    Populate simple-Bengali fields on every item.
    Returns (mode_used, note).
    """
    if not items:
        return "empty", "কোনো নতুন খবর পাওয়া যায়নি।"

    gemini_key = settings.get("gemini_api_key", "")
    openai_key = settings.get("openai_api_key", "")
    prompt = _build_user_prompt(items)
    raw_reply = ""
    mode = "fallback"
    note = "API key দেওয়া হয়নি — সহজ বাংলা টেমপ্লেট মোড চালু আছে।"

    try:
        if gemini_key:
            raw_reply, used_model = _call_gemini(
                prompt,
                gemini_key,
                settings.get("gemini_model", "gemini-helium"),
            )
            mode = f"gemini:{used_model}"
            note = f"Gemini AI ({used_model}) দিয়ে সহজ বাংলায় ব্যাখ্যা করা হয়েছে।"
        elif openai_key:
            raw_reply = _call_openai(prompt, openai_key, settings.get("openai_model", "gpt-4o-mini"))
            mode = "openai"
            note = "OpenAI দিয়ে সহজ বাংলায় ব্যাখ্যা করা হয়েছে।"
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, RuntimeError) as exc:
        mode = "fallback"
        note = f"AI ব্যাখ্যা সার্ভিসে সংযোগ হয়নি ({exc}); তাই সহজ বাংলা টেমপ্লেট মোড ব্যবহার করা হলো।"

    if raw_reply:
        try:
            parsed = json.loads(_strip_code_fence(raw_reply))
            by_idx = {int(entry["index"]): entry for entry in parsed if isinstance(entry, dict) and "index" in entry}
            for idx, item in enumerate(items):
                entry = by_idx.get(idx)
                if not entry:
                    _fallback_explain(item)
                    continue
                item.tag_bn = str(entry.get("tag_bn") or ("ব্যবসা ও আয়" if item.category == "income" else "AI খবর")).strip()
                item.bn_title = str(entry.get("bn_title") or item.title).strip()
                item.bn_what_happened = str(entry.get("bn_what_happened") or "").strip()
                item.bn_simple_meaning = str(entry.get("bn_simple_meaning") or "").strip()
                item.bn_income_or_takeaway = str(entry.get("bn_income_or_takeaway") or "").strip()
            return mode, note
        except Exception as exc:
            note = f"AI উত্তর পড়া যায়নি ({exc}); তাই সহজ বাংলা টেমপ্লেট মোড ব্যবহার করা হলো।"

    for item in items:
        _fallback_explain(item)
    return "fallback", note
