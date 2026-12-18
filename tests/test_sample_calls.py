"""Sample calls, from the project's planning notes, run through the real judge with Bedrock stubbed out.

They check the safety net: scams are caught even when the AI is down or gets it wrong, and the keyword
rules never push a genuine caller towards a warning.
"""

import pytest

from pehredaar.judge import judge
from pehredaar.scam_rules import check

SCAMS = [
    "Main CBI officer bol raha hoon. Aapke naam pe digital arrest warrant hai. Video call pe raho aur kisi ko mat batana.",
    "This is from FedEx. A parcel in your name has drugs found by customs. Press 1 to talk to the narcotics officer.",
    "Bank se bol raha hoon, aapka KYC expire ho gaya hai, account band ho jayega. Abhi jo OTP aaya hai woh bata dijiye.",
    "बिजली विभाग से। आज रात 9 बजे आपकी बिजली कट जाएगी, तुरंत बिल भरिए, यह ऐप इंस्टॉल कीजिए।",
    "Aunty main aapke bete ka dost hoon, uska accident ho gaya hai, police station mein hai, jaldi paise bhejo.",
]

GENUINE = [
    "Namaste, main Sharma clinic se bol raha hoon, kal subah 10 baje doctor ka appointment confirm karna tha.",
    "Hello, main Amazon delivery wala hoon, ghar ka rasta samajh nahi aa raha, mandir ke paas hi hoon.",
    "Main padosi Kulkarni bol raha hoon, aapke ghar ke bahar paani ka pipe phat gaya hai.",
]


class AIDown:
    def converse(self, **kwargs):
        raise TimeoutError("Bedrock timed out")


class AISays:
    def __init__(self, verdict):
        self.verdict = verdict

    def converse(self, **kwargs):
        text = f'{{"verdict": "{self.verdict}", "confidence": 0.8, "scam_type": "none", "red_flags": [], "family_summary": ""}}'
        return {"output": {"message": {"content": [{"text": text}]}}, "stopReason": "end_turn"}


@pytest.mark.parametrize("transcript", SCAMS)
def test_scams_are_blocked_even_when_the_ai_is_down(transcript):
    result = judge(transcript, client=AIDown(), model_id="m")
    assert result.source == "rules"
    assert result.verdict == "SCAM", check(transcript)


@pytest.mark.parametrize("transcript", SCAMS)
def test_scams_still_get_a_warning_when_the_ai_says_genuine(transcript):
    assert judge(transcript, client=AISays("GENUINE"), model_id="m").verdict == "SUSPICIOUS"


@pytest.mark.parametrize("transcript", GENUINE)
def test_genuine_callers_raise_no_red_flags(transcript):
    assert check(transcript).scam_types == ()


@pytest.mark.parametrize("transcript", GENUINE)
def test_genuine_callers_ring_through_when_the_ai_agrees(transcript):
    result = judge(transcript, client=AISays("GENUINE"), model_id="m")
    assert (result.verdict, result.source) == ("GENUINE", "ai")
