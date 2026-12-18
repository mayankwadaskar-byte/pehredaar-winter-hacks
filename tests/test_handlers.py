import pytest

from pehredaar.handlers import allowlist, screen
from pehredaar.judge import Verdict
from pehredaar.messages import PARENT_WARNING


def connect_event(number):
    return {"Details": {"ContactData": {"CustomerEndpoint": {"Address": number, "Type": "TELEPHONE_NUMBER"}}}}


class FakeStore:
    def __init__(self, family=None, fail=False):
        self.family = family or {}
        self.fail = fail
        self.logged = []

    def family_name(self, phone):
        if self.fail:
            raise RuntimeError("DynamoDB down")
        return self.family.get(phone)

    def log_call(self, **kwargs):
        if self.fail:
            raise RuntimeError("DynamoDB down")
        self.logged.append(kwargs)


# Allowlist (Amazon Connect)

def test_family_member_is_known():
    store = FakeStore({"+919876543210": "Rahul"})
    assert allowlist.handler(connect_event("+919876543210"), store=store) == {
        "known": "true", "name": "Rahul", "caller": "+919876543210"}


def test_stranger_is_unknown():
    result = allowlist.handler(connect_event("+15550100"), store=FakeStore())
    assert result == {"known": "false", "name": "", "caller": "+15550100"}


def test_withheld_number_is_screened():
    assert allowlist.handler(connect_event("anonymous"), store=FakeStore())["known"] == "false"


def test_allowlist_failure_screens_the_call():
    assert allowlist.handler(connect_event("+919876543210"), store=FakeStore(fail=True))["known"] == "false"


# Screening (Lex V2 code hook)

def lex_event(transcript, locale="hi_IN"):
    return {
        "inputTranscript": transcript,
        "sessionId": "session-1",
        "invocationSource": "FulfillmentCodeHook",
        "bot": {"name": "Pehredaar", "localeId": locale},
        "sessionState": {
            "sessionAttributes": {"caller": "+15550100", "contact_id": "contact-1"},
            "intent": {"name": "ScreenCall", "slots": {}, "state": "InProgress"},
        },
    }


def fixed(verdict):
    return lambda transcript: Verdict(verdict, 0.9, "electricity_cut" if verdict == "SCAM" else "none",
                                      ("threatens power cut",) if verdict != "GENUINE" else (), "Summary.", "ai")


@pytest.fixture
def alerts_sent():
    return []


def run(verdict, alerts_sent, store=None, **event_args):
    return screen.handler(lex_event("Bijli kat jayegi", **event_args), judge_fn=fixed(verdict),
                          store=store or FakeStore(), send_alert=alerts_sent.append)


def test_scam_closes_the_bot_with_the_verdict(alerts_sent):
    store = FakeStore()
    result = run("SCAM", alerts_sent, store=store)
    state = result["sessionState"]
    assert state["dialogAction"] == {"type": "Close"}
    assert state["intent"] == {"name": "ScreenCall", "slots": {}, "state": "Fulfilled"}
    attrs = state["sessionAttributes"]
    assert attrs["verdict"] == "SCAM"
    assert attrs["caller"] == "+15550100"  # Connect's own attributes are kept
    assert attrs["parent_warning"] == ""
    assert all(isinstance(v, str) for v in attrs.values())
    assert result["messages"][0]["content"].startswith("माफ़ कीजिए")
    assert store.logged[0]["contact_id"] == "contact-1"
    assert len(alerts_sent) == 1 and "blocked a scam call" in alerts_sent[0]


def test_suspicious_call_carries_the_hindi_warning(alerts_sent):
    attrs = run("SUSPICIOUS", alerts_sent)["sessionState"]["sessionAttributes"]
    assert attrs["verdict"] == "SUSPICIOUS"
    assert attrs["parent_warning"] == PARENT_WARNING["hi"]
    assert len(alerts_sent) == 1


def test_parent_language_can_be_english(alerts_sent, monkeypatch):
    monkeypatch.setenv("PARENT_LANGUAGE", "en")
    attrs = run("SUSPICIOUS", alerts_sent)["sessionState"]["sessionAttributes"]
    assert attrs["parent_warning"] == PARENT_WARNING["en"]


def test_genuine_call_sends_no_alert(alerts_sent):
    result = run("GENUINE", alerts_sent, locale="en_IN")
    assert result["sessionState"]["sessionAttributes"]["verdict"] == "GENUINE"
    assert result["messages"][0]["content"].startswith("Thank you")
    assert alerts_sent == []


def test_judge_crash_still_connects_with_a_warning(alerts_sent):
    def broken(transcript):
        raise RuntimeError("boom")

    result = screen.handler(lex_event("hello"), judge_fn=broken, store=FakeStore(), send_alert=alerts_sent.append)
    assert result["sessionState"]["sessionAttributes"]["verdict"] == "SUSPICIOUS"


def test_storage_and_alert_failures_never_break_the_call():
    def broken_alert(text):
        raise RuntimeError("Telegram down")

    result = screen.handler(lex_event("Bijli kat jayegi"), judge_fn=fixed("SCAM"), store=FakeStore(fail=True),
                            send_alert=broken_alert)
    assert result["sessionState"]["sessionAttributes"]["verdict"] == "SCAM"


def test_screens_with_the_real_judge_when_bedrock_is_unreachable(alerts_sent, monkeypatch):
    # No model configured: the keyword rules decide, end to end through the handler.
    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    event = lex_event("Main CBI officer hoon, aapka parcel pakda gaya hai, kisi ko mat batana.")
    result = screen.handler(event, store=FakeStore(), send_alert=alerts_sent.append)
    assert result["sessionState"]["sessionAttributes"]["verdict"] == "SCAM"
