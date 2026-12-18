"""Telegram alerts to the family. Telegram, not SMS: SMS to Indian numbers needs DLT sender registration.

Sending never raises and gives up after a few seconds, because the caller is still on the line.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.request

from .messages import SCAM_LABELS

log = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"
MAX_QUOTE_CHARS = 500

_token: str | None = None


def bot_token(ssm=None) -> str:
    """The bot token lives in SSM Parameter Store as a SecureString, never in code or env vars."""
    global _token
    if _token is None:
        if ssm is None:
            import boto3

            ssm = boto3.client("ssm")
        name = os.environ.get("TELEGRAM_TOKEN_PARAM", "/pehredaar/telegram-bot-token")
        _token = ssm.get_parameter(Name=name, WithDecryption=True)["Parameter"]["Value"]
    return _token


def format_alert(verdict, *, parent: str, caller: str, transcript: str) -> str:
    quote = transcript if len(transcript) <= MAX_QUOTE_CHARS else transcript[:MAX_QUOTE_CHARS] + "…"
    if verdict.verdict == "SCAM":
        head = f"🚫 Pehredaar blocked a scam call to {parent}"
        tail = f"The call was ended. {parent}'s phone did not ring."
    else:
        head = f"⚠️ Suspicious call to {parent}"
        tail = f"{parent} heard a warning before the call connected. You may want to check on {parent}."
    lines = [head, f"From: {caller or 'number withheld'}"]
    if verdict.scam_type not in ("none", "other"):
        lines.append(f"Type: {SCAM_LABELS.get(verdict.scam_type, verdict.scam_type)}")
    lines.append(f"They said: “{quote or '(nothing)'}”")
    if verdict.red_flags:
        lines.append("Why: " + "; ".join(verdict.red_flags))
    if verdict.family_summary:
        lines.append(verdict.family_summary)
    lines.append(tail)
    return "\n".join(lines)


def send(text: str, *, chat_id: str | None = None, token: str | None = None,
         urlopen=urllib.request.urlopen, timeout: float = 3) -> bool:
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID", "")
    if not chat_id:
        log.warning("TELEGRAM_CHAT_ID is not set; no alert sent")
        return False
    try:
        token = token or bot_token()
        request = urllib.request.Request(
            f"{TELEGRAM_API}/bot{token}/sendMessage",
            data=json.dumps({"chat_id": chat_id, "text": text, "disable_web_page_preview": True}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=timeout) as response:
            return 200 <= response.status < 300
    except Exception as exc:
        # Log only the error type: the request URL contains the bot token.
        log.warning("Telegram alert failed: %s", type(exc).__name__)
        return False
