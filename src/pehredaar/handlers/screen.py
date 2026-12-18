"""The Lex V2 bot's code hook: judge what the caller said, log it, alert the family, close the bot.

Amazon Connect reads the result as $.Lex.SessionAttributes.verdict (GENUINE, SUSPICIOUS or SCAM) and
$.Lex.SessionAttributes.parent_warning, the words Maa hears before a suspicious call connects.
"""

from __future__ import annotations

import json
import logging
import os

from .. import alerts, messages
from ..judge import Verdict, judge
from ..store import CallStore

log = logging.getLogger(__name__)

_store: CallStore | None = None


def _default_store() -> CallStore:
    global _store
    if _store is None:
        _store = CallStore()
    return _store


def handler(event, context=None, *, judge_fn=judge, store: CallStore | None = None, send_alert=alerts.send) -> dict:
    transcript = (event.get("inputTranscript") or "").strip()
    state = event.get("sessionState") or {}
    attrs = {k: str(v) for k, v in (state.get("sessionAttributes") or {}).items()}
    intent = dict(state.get("intent") or {"name": "ScreenCall"})
    caller = attrs.get("caller", "")
    contact_id = attrs.get("contact_id") or event.get("sessionId", "")
    parent = os.environ.get("PARENT_NAME", "Maa")

    try:
        verdict = judge_fn(transcript)
    except Exception:
        # Fail safe: warn and connect rather than drop a call that might be genuine.
        log.exception("Screening failed; treating the call as suspicious")
        verdict = Verdict("SUSPICIOUS", 0.0, "none", ("screening error",),
                          "Pehredaar couldn't screen this call, so it warned and connected it.", "error")

    log.info(json.dumps({"verdict": verdict.verdict, "source": verdict.source, "scam_type": verdict.scam_type}))

    try:
        (store or _default_store()).log_call(contact_id=contact_id, caller=caller, transcript=transcript,
                                             verdict=verdict)
    except Exception:
        log.exception("Couldn't write the call log")

    if verdict.verdict != "GENUINE":
        try:
            send_alert(alerts.format_alert(verdict, parent=parent, caller=caller, transcript=transcript))
        except Exception:
            log.exception("Couldn't send the family alert")

    attrs.update(
        verdict=verdict.verdict,
        scam_type=verdict.scam_type,
        confidence=f"{verdict.confidence:.2f}",
        red_flags="; ".join(verdict.red_flags),
        parent_warning=(messages.parent_warning(os.environ.get("PARENT_LANGUAGE", "hi"))
                        if verdict.verdict == "SUSPICIOUS" else ""),
    )
    intent["state"] = "Fulfilled"
    caller_language = (event.get("bot") or {}).get("localeId", "hi_IN")
    return {
        "sessionState": {"dialogAction": {"type": "Close"}, "intent": intent, "sessionAttributes": attrs},
        "messages": [{"contentType": "PlainText",
                      "content": messages.caller_message(verdict.verdict, caller_language)}],
    }
