"""DynamoDB: the family allowlist (Contacts) and the call log (Calls)."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

MAX_TRANSCRIPT_CHARS = 2000


class CallStore:
    def __init__(self, contacts_table: str | None = None, calls_table: str | None = None, *,
                 dynamodb=None, keep_days: int | None = None):
        self._contacts_name = contacts_table or os.environ.get("CONTACTS_TABLE", "")
        self._calls_name = calls_table or os.environ.get("CALLS_TABLE", "")
        self._dynamodb = dynamodb
        # Transcripts are personal: the table's TTL deletes them after this many days.
        self.keep_days = keep_days or int(os.environ.get("CALL_LOG_DAYS", "90"))

    def _table(self, name: str):
        if self._dynamodb is None:
            import boto3

            self._dynamodb = boto3.resource("dynamodb")
        return self._dynamodb.Table(name)

    def family_name(self, phone: str) -> str | None:
        item = self._table(self._contacts_name).get_item(Key={"phone": phone}).get("Item")
        return str(item.get("name") or "Family") if item else None

    def add_family(self, phone: str, name: str) -> None:
        self._table(self._contacts_name).put_item(Item={"phone": phone, "name": name})

    def log_call(self, *, contact_id: str, caller: str, transcript: str, verdict, now: datetime | None = None) -> dict:
        now = now or datetime.now(timezone.utc)
        item = {
            "contact_id": contact_id or "unknown",
            "ts": now.isoformat(timespec="seconds"),
            "caller": caller,
            "transcript": transcript[:MAX_TRANSCRIPT_CHARS],
            "verdict": verdict.verdict,
            "confidence": Decimal(str(round(verdict.confidence, 2))),
            "scam_type": verdict.scam_type,
            "red_flags": list(verdict.red_flags),
            "source": verdict.source,
            "expires_at": int((now + timedelta(days=self.keep_days)).timestamp()),
        }
        self._table(self._calls_name).put_item(Item=item)
        return item
