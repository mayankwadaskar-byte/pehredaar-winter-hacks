"""Fixed words Pehredaar speaks and sends. The AI never writes what the parent hears, so a caller can't
talk the model into telling Maa something unsafe."""

PARENT_WARNING = {
    "hi": "सावधान! यह कॉल धोखाधड़ी हो सकती है। किसी को भी OTP, PIN या पैसे न दें।",
    "en": "Careful! This call could be a fraud. Don't give anyone an OTP, a PIN or money.",
}

CALLER_HOLD = {
    "hi": "धन्यवाद। कृपया लाइन पर बने रहिए, आपकी कॉल जोड़ी जा रही है।",
    "en": "Thank you. Please stay on the line while I connect you.",
}

CALLER_BLOCKED = {
    "hi": "माफ़ कीजिए, यह कॉल जोड़ी नहीं जा सकती। धन्यवाद।",
    "en": "Sorry, this call can't be connected. Goodbye.",
}

SCAM_LABELS = {
    "electricity_cut": "electricity bill threat",
    "courier_parcel": "courier or customs parcel",
    "digital_arrest": "fake police or digital arrest",
    "kyc_block": "KYC or account-block threat",
    "otp_request": "OTP or PIN request",
    "remote_access": "screen-sharing app",
    "prize_lottery": "lottery or prize",
    "family_emergency": "relative in trouble",
    "payment_now": "urgent payment demand",
    "authority_claim": "claims to be a bank or authority",
    "pressure_secrecy": "pressure and secrecy",
    "screener_manipulation": "tried to trick the screener",
    "other": "other",
    "none": "none",
}


def language(code: str) -> str:
    """'hi', 'hi_IN' and anything unknown give Hindi; 'en', 'en_IN', 'en_US' give English."""
    return "en" if (code or "").lower().startswith("en") else "hi"


def parent_warning(lang: str) -> str:
    return PARENT_WARNING[language(lang)]


def caller_message(verdict: str, lang: str) -> str:
    table = CALLER_BLOCKED if verdict == "SCAM" else CALLER_HOLD
    return table[language(lang)]
