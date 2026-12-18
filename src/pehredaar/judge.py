"""Decides whether an unknown caller is GENUINE, SUSPICIOUS or a SCAM.

The AI model on Amazon Bedrock decides first. The keyword rules check its work: they can raise an AI
"GENUINE" to "SUSPICIOUS", and they decide alone if Bedrock fails. Nothing here ever lowers a verdict.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass

from . import VERDICTS, scam_rules
from .prompt import SCAM_TYPES, SYSTEM_PROMPT, user_message

log = logging.getLogger(__name__)

MAX_RED_FLAGS = 5


@dataclass(frozen=True)
class Verdict:
    verdict: str
    confidence: float
    scam_type: str
    red_flags: tuple[str, ...]
    family_summary: str
    source: str  # "ai", "ai+rules" or "rules"


class ModelError(Exception):
    """The model's answer can't be used."""


_client = None


def bedrock_client():
    global _client
    if _client is None:
        import boto3
        from botocore.config import Config

        _client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ.get("BEDROCK_REGION", "us-east-1"),
            # The caller is waiting on the line: give up quickly and let the rules decide.
            config=Config(connect_timeout=2, read_timeout=6, retries={"max_attempts": 2, "mode": "standard"}),
        )
    return _client


def ask_model(transcript: str, *, client, model_id: str) -> dict:
    response = client.converse(
        modelId=model_id,
        system=[{"text": SYSTEM_PROMPT}],
        messages=[{"role": "user", "content": [{"text": user_message(transcript)}]}],
        inferenceConfig={"maxTokens": 400, "temperature": 0},
    )
    # Refused, filtered or cut off: don't trust a partial answer.
    if response.get("stopReason") != "end_turn":
        raise ModelError(f"model stopped with {response.get('stopReason')!r}")
    blocks = response["output"]["message"]["content"]
    return parse_answer("".join(block.get("text", "") for block in blocks))


def parse_answer(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ModelError("no JSON object in the answer")
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ModelError("answer is not valid JSON") from exc
    if not isinstance(data, dict):
        raise ModelError("answer is not a JSON object")

    verdict = str(data.get("verdict", "")).strip().upper()
    if verdict not in VERDICTS:
        raise ModelError(f"unknown verdict {verdict!r}")
    try:
        confidence = min(max(float(data.get("confidence", 0.5)), 0.0), 1.0)
    except (TypeError, ValueError):
        confidence = 0.5
    scam_type = str(data.get("scam_type") or "none").strip()
    if scam_type not in SCAM_TYPES:
        scam_type = "other"
    flags = data.get("red_flags")
    flags = tuple(str(f)[:120] for f in flags[:4]) if isinstance(flags, list) else ()
    return {
        "verdict": verdict,
        "confidence": confidence,
        "scam_type": scam_type,
        "red_flags": flags,
        "family_summary": str(data.get("family_summary") or "")[:400],
    }


def from_rules(rules: scam_rules.RuleResult) -> Verdict:
    """The keyword rules decide alone. Without the AI we can't call anything GENUINE."""
    verdict = rules.verdict if rules.verdict != "GENUINE" else "SUSPICIOUS"
    return Verdict(
        verdict=verdict,
        confidence=0.5,
        scam_type=rules.scam_types[0] if rules.scam_types else "none",
        red_flags=rules.red_flags[:MAX_RED_FLAGS] or ("AI check unavailable",),
        family_summary="The AI check was unavailable, so Pehredaar's keyword rules decided.",
        source="rules",
    )


def combine(ai: dict, rules: scam_rules.RuleResult) -> Verdict:
    verdict, source = ai["verdict"], "ai"
    if verdict == "GENUINE" and (rules.strong or len(rules.scam_types) >= 2):
        verdict, source = "SUSPICIOUS", "ai+rules"

    flags = list(ai["red_flags"])
    scam_type = ai["scam_type"]
    if verdict != "GENUINE":
        flags += [f for f in rules.red_flags if f not in flags]
        if scam_type == "none" and rules.scam_types:
            scam_type = rules.scam_types[0]
    return Verdict(
        verdict=verdict,
        confidence=ai["confidence"],
        scam_type=scam_type,
        red_flags=tuple(flags[:MAX_RED_FLAGS]),
        family_summary=ai["family_summary"],
        source=source,
    )


def judge(transcript: str, *, client=None, model_id: str | None = None) -> Verdict:
    transcript = (transcript or "").strip()
    if not transcript:
        return Verdict("SUSPICIOUS", 0.5, "none", ("caller said nothing",),
                       "The caller didn't say who they were or why they called.", "rules")

    rules = scam_rules.check(transcript)
    model_id = model_id or os.environ.get("BEDROCK_MODEL_ID", "")
    try:
        if not model_id:
            raise ModelError("BEDROCK_MODEL_ID is not set")
        ai = ask_model(transcript, client=client or bedrock_client(), model_id=model_id)
    except Exception as exc:  # any failure: the call must still get a verdict
        log.warning("AI judge unavailable, keyword rules decide: %s", exc)
        return from_rules(rules)
    return combine(ai, rules)
