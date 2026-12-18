import json
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from pehredaar import alerts
from pehredaar.judge import Verdict
from pehredaar.phones import normalise
from pehredaar.store import CallStore

SCAM = Verdict("SCAM", 0.934, "electricity_cut", ("threatens power cut", "asks for urgent payment"),
               "Caller claimed to be from the electricity board.", "ai")
SUSPICIOUS = Verdict("SUSPICIOUS", 0.6, "courier_parcel", ("parcel held at customs",), "", "ai")


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("+919876543210", "+919876543210"),
        ("98765 43210", "+919876543210"),
        ("09876543210", "+919876543210"),
        ("919876543210", "+919876543210"),
        ("0091-98765-43210", "+919876543210"),
        ("+1 (555) 010-0123", "+15550100123"),
        ("anonymous", ""),
        ("", ""),
    ],
)
def test_normalise(raw, expected):
    assert normalise(raw) == expected


class FakeTable:
    def __init__(self, items=None):
        self.items = dict(items or {})
        self.put = []

    def get_item(self, Key):
        item = self.items.get(Key["phone"])
        return {"Item": item} if item else {}

    def put_item(self, Item):
        self.put.append(Item)


class FakeDynamo:
    def __init__(self, **tables):
        self.tables = tables

    def Table(self, name):
        return self.tables[name]


def test_family_lookup():
    contacts = FakeTable({"+919876543210": {"phone": "+919876543210", "name": "Rahul"}})
    store = CallStore("contacts", "calls", dynamodb=FakeDynamo(contacts=contacts))
    assert store.family_name("+919876543210") == "Rahul"
    assert store.family_name("+15550100") is None


def test_call_log_item_is_dynamodb_safe_and_expires():
    calls = FakeTable()
    store = CallStore("contacts", "calls", dynamodb=FakeDynamo(calls=calls), keep_days=90)
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    store.log_call(contact_id="c-1", caller="+15550100", transcript="x" * 5000, verdict=SCAM, now=now)
    item = calls.put[0]
    assert item["contact_id"] == "c-1"
    assert item["ts"] == "2026-12-18T12:00:00+00:00"
    assert item["confidence"] == Decimal("0.93")
    assert item["red_flags"] == ["threatens power cut", "asks for urgent payment"]
    assert len(item["transcript"]) == 2000
    assert item["expires_at"] == int(datetime(2027, 3, 18, 12, 0, tzinfo=timezone.utc).timestamp())


def test_scam_alert_text():
    text = alerts.format_alert(SCAM, parent="Maa", caller="+15550100", transcript="Bijli kat jayegi")
    assert text.startswith("🚫 Pehredaar blocked a scam call to Maa")
    assert "From: +15550100" in text
    assert "Type: electricity bill threat" in text
    assert "They said: “Bijli kat jayegi”" in text
    assert "Why: threatens power cut; asks for urgent payment" in text
    assert text.endswith("Maa's phone did not ring.")


def test_suspicious_alert_text():
    text = alerts.format_alert(SUSPICIOUS, parent="Maa", caller="", transcript="")
    assert text.startswith("⚠️ Suspicious call to Maa")
    assert "From: number withheld" in text
    assert "Maa heard a warning" in text


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_send_posts_to_telegram():
    sent = []

    def fake_urlopen(request, timeout):
        sent.append((request, timeout))
        return FakeResponse()

    assert alerts.send("hello", chat_id="-100123", token="TOKEN", urlopen=fake_urlopen)
    request, timeout = sent[0]
    assert request.full_url == "https://api.telegram.org/botTOKEN/sendMessage"
    assert json.loads(request.data) == {"chat_id": "-100123", "text": "hello", "disable_web_page_preview": True}
    assert timeout == 3


def test_send_never_raises_and_does_not_log_the_token(caplog):
    def broken(request, timeout):
        raise OSError(f"failed to reach {request.full_url}")

    assert alerts.send("hello", chat_id="-100123", token="SECRET-TOKEN", urlopen=broken) is False
    assert "SECRET-TOKEN" not in caplog.text


def test_send_without_chat_id(monkeypatch):
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert alerts.send("hello", token="T", urlopen=lambda *a, **k: pytest.fail("should not send")) is False


def test_token_is_read_once_from_ssm(monkeypatch):
    monkeypatch.setattr(alerts, "_token", None)

    class FakeSSM:
        calls = 0

        def get_parameter(self, Name, WithDecryption):
            FakeSSM.calls += 1
            assert Name == "/pehredaar/telegram-bot-token" and WithDecryption
            return {"Parameter": {"Value": "abc"}}

    ssm = FakeSSM()
    assert alerts.bot_token(ssm) == "abc"
    assert alerts.bot_token(ssm) == "abc"
    assert FakeSSM.calls == 1
    monkeypatch.setattr(alerts, "_token", None)
