# Architecture

## The two-SIM setup

| SIM | Who has the number | What it does |
|---|---|---|
| **SIM 1, public** | Everyone, including scammers | Forwards **every** incoming call to Pehredaar's Amazon Connect number (`**21*<number>#`; check the code with your carrier) |
| **SIM 2, private** | Only Pehredaar | Pehredaar connects approved calls here, so the phone rings as usual |

Check with the carrier what forwarded calls cost: they may be charged to SIM 1 as outgoing calls.

## Region and phone number (hackathon demo)

- **Region:** everything runs in `us-east-1` (N. Virginia). Amazon Connect, the Lex V2 bot and both Lambdas
  must share a region; Bedrock (`BedrockRegion`) could differ, but the demo keeps it in `us-east-1` too.
- **Pehredaar's number:** a US DID claimed in Amazon Connect, which is available straight away. An Indian
  number needs local documents, and approval can take weeks.
- **How the demo is called:** callers dial the US number directly, from Connect's browser softphone (the
  Contact Control Panel) or any phone with international calling. Forwarding SIM 1 to a US number would
  be an international forward, which carriers may block or charge for, so the demo skips it.
- **Approved calls** still go to SIM 2, an Indian (+91) number, so the Connect instance must be able to call
  India (see Day 0 checks).
- **Next:** move to an Indian Connect number, so SIM 1 forwards within India as designed above.

## Contact flow (Amazon Connect)

The console steps are in [setup.md](setup.md).

1. **Set voice** (a Hindi Polly voice such as Kajal or Aditi) and **Set logging behavior**.
2. **Invoke AWS Lambda function** → `AllowlistFunction`. It returns flat strings: `known` (`true` or
   `false`), `name` and `caller` (the number in E.164 form). A withheld number, or a failed lookup, gives
   `known` = `false`, so the call is screened rather than dropped.
3. **Check contact attributes** `$.External.known`:
   - `true` → **Transfer to phone number** (SIM 2, `+91…`), with no caller ID set, so Maa sees the
     caller's own number.
   - `false` → continue.
4. **Get customer input** with the Lex V2 bot (`hi_IN`, alias `live`). It asks, in Hindi, for the caller's
   name and why they're calling, and passes two session attributes: `caller` (Customer number) and
   `contact_id` (Contact id). Both the `ScreenCall` intent and the built-in `FallbackIntent` use
   `ScreenFunction` as their fulfilment code hook, so whatever the caller says is judged. The
   `ScreenCall`, Default and Error branches all go to step 5.
5. **Check contact attributes** `$.Lex.SessionAttributes.verdict`:
   - `GENUINE` → transfer to SIM 2.
   - `SUSPICIOUS` → transfer to SIM 2, playing `$.Lex.SessionAttributes.parent_warning` to Maa before
     the call connects (unverified; see Day 0 checks).
   - `SCAM` → **Disconnect**. The bot has already told the caller the call can't be connected.
   - No match (an error or a timeout) → treated as `SUSPICIOUS`, so a possibly genuine call is never
     dropped.

## What the bot says

These are fixed sentences in `messages.py`. The AI never writes what Maa or the caller hears, so a caller
can't talk the model into saying something unsafe.

| Who hears it | When | Words |
|---|---|---|
| Caller | `SCAM` | माफ़ कीजिए, यह कॉल जोड़ी नहीं जा सकती। धन्यवाद। ("Sorry, this call can't be connected.") |
| Caller | `GENUINE`, `SUSPICIOUS` | धन्यवाद। कृपया लाइन पर बने रहिए, आपकी कॉल जोड़ी जा रही है। ("Please stay on the line.") |
| Maa | `SUSPICIOUS` | सावधान! यह कॉल धोखाधड़ी हो सकती है। किसी को भी OTP, PIN या पैसे न दें। |

The caller's messages follow the bot's locale (`hi_IN` gives Hindi). Maa's warning follows the
`ParentLanguage` deploy setting (`hi` or `en`).

## The scam judge

`judge.py` sends the caller's words to an AI model on Amazon Bedrock through the **Converse API**
(`boto3`, no extra AI SDK), with the fixed system prompt in `prompt.py`, temperature 0, and gets back JSON:

```json
{
  "verdict": "SCAM",
  "confidence": 0.94,
  "scam_type": "digital_arrest",
  "red_flags": ["claims to be CBI", "threatens arrest", "asks for secrecy"],
  "family_summary": "Caller claimed to be a CBI officer and said a parcel with drugs was in Maa's name."
}
```

- `scam_type` is one of `electricity_cut`, `courier_parcel`, `digital_arrest`, `kyc_block`,
  `otp_request`, `remote_access`, `prize_lottery`, `family_emergency`, `payment_now`, `other`, `none`.
- The transcript is sent inside `<transcript>` tags, with angle brackets swapped out so it can't close
  the tag, and the prompt tells the model that a caller giving it orders is a red flag.
- A 6-second read timeout and one retry keep the caller's wait short. If the model stops for any reason
  other than finishing its answer (refused, guardrail, cut off), or its JSON can't be used, the answer is
  ignored and the rules decide.

`scam_rules.py` runs alongside it, with no network calls. Its patterns cover Devanagari, Hinglish and
English, because Lex's Hindi locale can return any of them. Some signals count as strong (an OTP or PIN
request, a screen-sharing app, police or "digital arrest" threats, "don't tell anyone", orders to the
screener).

| Situation | Final verdict |
|---|---|
| AI answered | The AI's verdict. An AI `GENUINE` is raised to `SUSPICIOUS` if the rules see a strong signal or two different scam signals. Rules never lower a verdict. |
| AI failed, rules see a strong signal plus another | `SCAM` |
| AI failed, rules see anything else | `SUSPICIOUS` |
| AI failed, rules see nothing | `SUSPICIOUS` (without the AI, nothing is called genuine) |
| Caller said nothing | `SUSPICIOUS`, without asking the AI |
| The handler itself crashes | `SUSPICIOUS` |

## Data

| Table | Key | Contents |
|---|---|---|
| Contacts | `phone` (E.164, e.g. `+919876543210`) | Family allowlist: `name`. Add people with `scripts/add_contact.py`. |
| Calls | `contact_id`, `ts` | Caller, transcript, verdict, confidence, scam type, red flags, `source` (`ai`, `ai+rules`, `rules` or `error`) and `expires_at` |

Transcripts are personal, so the Calls table's TTL deletes each row after 90 days (`CallLogDays`). Both
tables are encrypted at rest. Logging a call never holds up the call: a failed write is logged and skipped.

## Alerts

Telegram bot messages (`alerts.py`), sent for `SCAM` and `SUSPICIOUS` calls only, because SMS to Indian
numbers needs DLT sender registration. Each alert has the caller's number, the scam type, what they said,
the red flags and the AI's summary. The bot token is stored in SSM Parameter Store at
`/pehredaar/telegram-bot-token` and read once per Lambda container. Sending gives up after 3 seconds,
never raises, and never logs the request URL, because it contains the token.

## Website

The project website, [pehredaar-winter-hacks-zdvo.vercel.app](https://pehredaar-winter-hacks-zdvo.vercel.app/),
and the explainer, [/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html), are static
pages hosted on Vercel from the `index.html` and `explainer.html` at the repo root (copies of the files in
`site/`). They aren't part of the call path: Maa never sees a screen, and the screening runs entirely on
AWS. The website's family login is a demo with sample data; nothing on it connects to the tables above.

## To verify on Day 0

- Model access in your Bedrock region, and the IAM actions the first call needs.
- Decided: `us-east-1` with a US DID for the demo (see "Region and phone number" above).
- That the Connect instance can transfer calls to Indian (+91) numbers. If India is blocked, ask AWS
  Support to enable it the same day.
- That **Transfer to phone number** can play `parent_warning` to SIM 2 before the call connects. If it
  can't, the fallback in [setup.md](setup.md) makes Maa a Connect agent with a desk phone on SIM 2 and plays
  the warning as that agent's whisper.
- Lex V2's Hindi locale (`hi_IN`) in `us-east-1`, and Polly's Hindi and Indian English voices.
- Your carrier's call-forwarding code and its cost.
