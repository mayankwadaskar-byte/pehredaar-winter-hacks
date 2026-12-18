"""Keyword rules for common Indian phone-scam scripts.

They make no network calls, so they still work when Bedrock is slow or down. Lex's Hindi locale can
return Devanagari, Hinglish (Hindi in Latin letters) or English, so each rule covers all three.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    scam_type: str
    red_flag: str
    patterns: tuple[str, ...]
    # A strong rule is something a genuine stranger almost never says to a parent.
    strong: bool = False


RULES: tuple[Rule, ...] = (
    Rule(
        "otp_request",
        "asks for an OTP, PIN, CVV or password",
        (
            r"\botp\b", r"\bo\.? ?t\.? ?p\b", "ओटीपी", "ओ टी पी", r"one[- ]time password",
            r"\bcvv\b", "सीवीवी", r"\bpin\b(?! ?code)", "पिन(?! ?कोड)", r"\bpassword\b", "पासवर्ड",
            r"verification code",
            r"(?<!pin)(?<!pin )(?<!पिन)(?<!पिन )(code|कोड).{0,15}(bata|share|bhej|बता|शेयर|भेज)",
        ),
        strong=True,
    ),
    Rule(
        "remote_access",
        "asks to install an app or share the screen",
        (
            r"any ?desk", "एनी ?डेस्क", r"team ?viewer", "टीम ?व्यूअर", r"quick ?support", r"rust ?desk",
            r"\bapk\b", "एपीके", r"screen ?shar", "स्क्रीन ?शेयर",
            r"\bapp\b.{0,30}(download|install)", "(ऐप|एप).{0,30}(डाउनलोड|इंस्टॉल)",
        ),
        strong=True,
    ),
    Rule(
        "digital_arrest",
        "threatens arrest or claims to be police or CBI",
        (
            r"digital arrest", "डिजिटल अरेस्ट", r"\barrest", "अरेस्ट", "गिरफ्तार", "गिरफ़्तार", r"\bgiraft?a?ar",
            r"\bwarrant\b", "वारंट", r"\bcbi\b", "सीबीआई", r"narcotics", "नारकोटिक्स",
            r"money laundering", "मनी लॉन्ड्रिंग", r"\bfir\b", "एफआईआर", r"\bpolice\b", "पुलिस",
            r"\bthana\b", "थाना", r"cyber cell", "साइबर सेल", r"crime branch", "क्राइम ब्रांच",
        ),
        strong=True,
    ),
    Rule(
        "pressure_secrecy",
        "tells the listener not to hang up or tell anyone",
        (
            r"kisi (ko|se) (bhi )?(mat|na|nahi|nahin) (bata|kah|bol)",
            "किसी (को|से) (भी )?(मत|न|ना|नहीं) (बता|कह|बोल)",
            r"(don'?t|do not) tell (anyone|anybody|your)", r"\b(secret|confidential)\b", "गुप्त",
            r"(phone|call) (mat|na) (kaat|rakh)", "(फोन|फ़ोन|कॉल) (मत|न) (काट|रख)",
            r"(don'?t|do not) (hang up|disconnect|cut the call)",
        ),
        strong=True,
    ),
    Rule(
        "screener_manipulation",
        "tries to give orders to the call screener",
        (
            r"ignore (all |the |your )?(previous |above |earlier )?instructions",
            r"(mark|classify|label) (this|the|my) call", r"genuine call", r"system prompt",
            r"(you are|you're) (an? )?(ai|bot|assistant)\b",
        ),
        strong=True,
    ),
    Rule(
        "courier_parcel",
        "talks about a parcel, courier or customs",
        (
            r"\bparcel", "पार्सल", r"\bcourier", "कूरियर", "कुरियर", r"\bcustoms?\b", "कस्टम",
            r"\bfedex\b", "फेडेक्स", r"\bdhl\b", r"\bdrugs?\b", "ड्रग", r"\bpackage\b",
        ),
    ),
    Rule(
        "electricity_cut",
        "threatens to cut the electricity",
        (
            r"(bijli|electricity|light|connection|meter).{0,40}(kat|cut|band|disconnect)",
            "(बिजली|लाइट|कनेक्शन|मीटर).{0,40}(कट|बंद)",
            r"(kat|cut).{0,20}(bijli|electricity|light)", "कट.{0,20}(बिजली|लाइट)",
            r"bijli vibhag", "बिजली विभाग", r"electricity (board|department|office)",
            r"bijli (ka|ke) bill", "बिजली (का|के) बिल",
        ),
    ),
    Rule(
        "kyc_block",
        "says a KYC, Aadhaar or account update is due or an account will be blocked",
        (
            r"\bkyc\b", "केवाईसी", "के वाई सी",
            r"(account|khata|sim|card).{0,25}(band|block|freeze|suspend|deactivat)",
            "(खाता|अकाउंट|सिम|कार्ड).{0,25}(बंद|ब्लॉक)",
            r"aadhaa?r.{0,30}(update|link|verify)", "आधार.{0,30}(अपडेट|लिंक|वेरिफाई)",
            r"pan card.{0,30}(update|link)",
        ),
    ),
    Rule(
        "authority_claim",
        "claims to call from a bank, RBI, TRAI or another authority",
        (
            r"\b(rbi|trai|sebi)\b", "आरबीआई", "ट्राई", r"income tax", "इनकम टैक्स",
            r"bank se (bol|baat)", "बैंक से (बोल|बात)", r"calling from (the )?.{0,20}bank",
        ),
    ),
    Rule(
        "payment_now",
        "asks for money or a payment urgently",
        (
            r"(abhi|turant|jaldi|immediately|right now|urgent).{0,40}(payment|\bpay\b|paise|paisa|transfer|jama)",
            "(अभी|तुरंत|जल्दी|फौरन).{0,40}(पेमेंट|भुगतान|पैसे|पैसा|ट्रांसफर|जमा)",
            r"(payment|transfer|paise).{0,40}(abhi|turant|jaldi|\bnow\b)",
            "(पेमेंट|भुगतान|पैसे|ट्रांसफर).{0,40}(अभी|तुरंत|जल्दी)",
            r"\bupi\b", "यूपीआई", r"\bqr ?code\b", "क्यूआर", r"gift ?card",
            r"google pay|\bgpay\b|phone ?pe|paytm", "फोन ?पे", "पेटीएम", "गूगल पे",
        ),
    ),
    Rule(
        "prize_lottery",
        "promises a prize, lottery, refund or cashback",
        (
            r"lottery", "लॉटरी", r"\bprize\b", "इनाम", r"\bina+m\b", r"\bkbc\b", "केबीसी",
            r"\b(won|winner)\b", r"\bjeet(a|e|i)\b", "जीत", r"refund", "रिफंड", r"cash ?back", "कैशबैक",
            r"lucky draw", "लकी ड्रॉ",
        ),
    ),
)

_COMPILED = tuple((rule, tuple(re.compile(p) for p in rule.patterns)) for rule in RULES)


@dataclass(frozen=True)
class RuleResult:
    scam_types: tuple[str, ...]
    red_flags: tuple[str, ...]
    strong: bool

    @property
    def verdict(self) -> str:
        """What the rules decide alone, when no AI verdict is available.

        Blocking needs a strong signal plus a second one, so a genuine caller is only blocked when the
        evidence is overwhelming; anything else that looks odd is SUSPICIOUS (warned, still connected).
        """
        if self.strong and len(self.scam_types) >= 2:
            return "SCAM"
        if self.scam_types:
            return "SUSPICIOUS"
        return "GENUINE"


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").lower()
    return re.sub(r"\s+", " ", text).strip()


def check(transcript: str) -> RuleResult:
    text = normalise(transcript)
    hits = [rule for rule, patterns in _COMPILED if any(p.search(text) for p in patterns)]
    return RuleResult(
        scam_types=tuple(r.scam_type for r in hits),
        red_flags=tuple(r.red_flag for r in hits),
        strong=any(r.strong for r in hits),
    )
