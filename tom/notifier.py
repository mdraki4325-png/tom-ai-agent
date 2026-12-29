"""Deliver Tom's daily briefing via Telegram Bot API and/or SMTP Email."""

from __future__ import annotations

import json
import smtplib
import ssl
import urllib.error
import urllib.request
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List


def send_telegram(chunks: List[str], bot_token: str, chat_id: str) -> tuple[bool, str]:
    if not bot_token or not chat_id:
        return False, "Telegram সেট করা হয়নি (TELEGRAM_BOT_TOKEN বা TELEGRAM_CHAT_ID ফাঁকা)।"

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    ctx = ssl.create_default_context()
    try:
        for chunk in chunks:
            payload = {
                "chat_id": chat_id,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20, context=ctx) as resp:
                if resp.status != 200:
                    return False, f"Telegram উত্তর দিয়েছে কোড {resp.status}"
        return True, f"Telegram-এ সফলভাবে পাঠানো হয়েছে ({len(chunks)}টি মেসেজ)।"
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return False, f"Telegram-এ পাঠাতে সমস্যা হয়েছে: {exc}"


def send_email(
    subject: str,
    plain_md: str,
    html_body: str,
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    email_to: str,
) -> tuple[bool, str]:
    if not (smtp_user and smtp_password and email_to):
        return False, "ইমেইল সেট করা হয়নি (SMTP_USER / SMTP_PASSWORD / EMAIL_TO ফাঁকা)।"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"Tom AI Agent <{smtp_user}>"
    msg["To"] = email_to
    msg.attach(MIMEText(plain_md, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP(smtp_host, smtp_port, timeout=25) as server:
            server.ehlo()
            server.starttls(context=ctx)
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, [email_to], msg.as_string())
        return True, f"ইমেইল সফলভাবে পাঠানো হয়েছে ({email_to})।"
    except Exception as exc:
        return False, f"ইমেইল পাঠাতে সমস্যা হয়েছে: {exc}"
