# Pehredaar – Winter Hacks submission

Mayank Wadaskar · first drafted Dec 8, 2026 (before the hackathon), updated Dec 18, 2026

## Summary

Pehredaar is an AI that answers every call to an elderly parent's basic keypad phone first, blocks scam callers before the phone rings, and alerts the family instantly. It runs on AWS and needs no smartphone, app or internet on the parent's side.

**Tagline:** This winter, keep your parents safe from scam calls. **Website:** [pehredaar-winter-hacks-zdvo.vercel.app](https://pehredaar-winter-hacks-zdvo.vercel.app/) **Explainer:** [pehredaar-winter-hacks-zdvo.vercel.app/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html)

| Item | Details |
| --- | --- |
| Team | Solo |
| Event | Winter Hacks, Bharat Builds Tour (WeMakeDevs × AWS Builder Center), Dec 17–20, 2026 |
| Repository | [github.com/mayankwadaskar-byte/pehredaar-winter-hacks](https://github.com/mayankwadaskar-byte/pehredaar-winter-hacks) (public; code written during Winter Hacks) |
| Demo video | Link to add (shows AWS in use, as the rules require) |
| Live demo number | Add if judges can call it |

## The problem

Scammers phone older people in India posing as electricity officials, police, banks or couriers, and talk them into paying or sharing an OTP. The tools that catch these calls, such as Google's scam detection and Truecaller, need a smartphone. Many parents still use a basic keypad phone, so nothing stands between them and the caller.

| Figure | What it measures | Source |
| --- | --- | --- |
| ₹1,935 crore | Lost to "digital arrest" scams in India in 2024, from about 1.24 lakh complaints | [ThePrint](https://theprint.in/judiciary/e-zero-fir-mechanism-now-operational-in-19-states-govt-tells-sc-bench-hearing-digital-arrests-case/3005204/) |
| Over ₹100 crore | Lost by senior citizens in Pune in 136 digital arrest cases over 19 months | [Punekar News](https://www.punekarnews.in/senior-citizens-lose-rs-100-crore-in-136-digital-arrest-scams-in-pune-in-19-months/) |
| ₹8 lakh | Taken from a 68-year-old in Bhopal after a fake electricity officer threatened to cut his power | [Free Press Journal](https://www.freepressjournal.in/bhopal/bhopal-cyber-fraud-surge-elderly-man-loses-8-lakh-in-fake-electricity-scam) |

These figures were gathered from search summaries of the linked reports. Open each source and confirm the numbers before submitting.

## What Pehredaar does

Pehredaar picks up every call before the parent does, asks unknown callers who they are and why they are calling, and acts on the answer within seconds.

| Caller | What happens | What the family sees |
| --- | --- | --- |
| Family contact | Connected straight away | Nothing |
| Genuine stranger, such as a clinic | Connected; the phone rings as normal | Nothing |
| Suspicious, such as an unclear courier call | The parent hears a spoken Hindi warning, then the call connects | A Telegram alert with what the caller said |
| Scam | Blocked; the parent's phone never rings | A Telegram alert with the scam type and red flags |

The warning the parent hears:

> सावधान! यह कॉल धोखाधड़ी हो सकती है। किसी को भी OTP, PIN या पैसे न दें।
>
> "Careful! This call could be a fraud. Don't give anyone an OTP, a PIN or money."

**How it works on a keypad phone:** the parent's phone holds two SIMs. SIM 1, the number everyone has, forwards every call to Pehredaar with a one-time code (`**21*<number>#`). SIM 2 is a private number only Pehredaar knows, and approved calls ring there. Scammers can only reach SIM 1, so every call passes through Pehredaar. In the hackathon demo, Pehredaar’s number is a US number on Amazon Connect and callers dial it directly; an Indian number comes next.

## Architecture

Unknown callers are judged before Maa’s phone ever rings:

```mermaid
flowchart LR
    C[Caller dials Maa<br/>SIM 1 forwards] --> AC[Amazon Connect<br/>answers in the cloud]
    AC --> L[AWS Lambda<br/>family? DynamoDB]
    L -- family --> S2[SIM 2 rings<br/>Maa's private number]
    L -- unknown --> LX[Amazon Lex V2<br/>asks who and why]
    LX --> B[Amazon Bedrock<br/>AI judge + keyword rules]
    B -- GENUINE --> G[Connected to SIM 2]
    B -- SUSPICIOUS --> W[Polly warns Maa in Hindi,<br/>then connects + Telegram alert]
    B -- SCAM --> X[Call ended<br/>Telegram alert to the family]
```

More detail in [architecture.md](architecture.md).

Family calls go straight through. Every other caller talks to the AI first, and Maa's phone only rings if the call is judged safe or comes with a spoken warning. The whole stack is one AWS SAM template: two Lambda functions (Python 3.12, arm64), two DynamoDB tables, and IAM permissions for Bedrock and SSM Parameter Store, which holds the Telegram token.

## How we used AWS

Every step of a call runs on AWS, from the phone number to the AI judge and the call log.

| Service | Role in Pehredaar |
| --- | --- |
| Amazon Connect | Pehredaar's phone number: answers forwarded calls and connects approved ones to SIM 2 (a US number in us-east-1 for the demo) |
| Amazon Lex | The voice that asks "who is calling and why?" and captures the answer |
| Amazon Bedrock | The scam judge: an AI model, called through the Converse API with boto3, returns a verdict, red flags and a summary for the family. The warning the parent hears is fixed text, never written by the AI |
| Amazon Polly | Speaks the Hindi warning to the parent before a suspicious call connects |
| AWS Lambda | Checks the family contact list and runs the judge |
| Amazon DynamoDB | Stores the family contact list and every screened call |
| AWS SAM | Deploys the functions, tables and permissions in one step |
| AWS Systems Manager Parameter Store | Keeps the Telegram bot token out of the code |

If the AI model is slow, unavailable or refuses, keyword rules in English and Hindi decide instead, so a call never fails because of the AI. Family alerts go through Telegram, because SMS to Indian numbers needs DLT sender registration.

## Why winter

Winter gives scammers their most convincing scripts and leaves their usual targets more exposed.

- **Bills peak.** Heaters and geysers push electricity bills up, so "your power will be cut tonight, pay now" sounds believable.
- **Festive season.** Christmas, New Year and weddings bring parcels, gifts and payments, so fake courier, prize and "wrong transfer" calls land more often.
- **Parents more alone.** Many older parents stay indoors through the cold months, often in a different city from their children.
- **Family busy and far away.** Year-end deadlines and travel mean children check in less, right when scammers call more.

Pehredaar's scam judge is tuned for these winter scripts: electricity and heating-bill threats, festive parcel and customs calls, prize and lottery fees, KYC expiry and wrong-transfer refunds.

## How it compares

Existing scam-call tools assume a smartphone and a parent who reads the screen. Pehredaar works on any phone, because the screening happens in the cloud before the call rings.

|  | Google call screening | Truecaller | Telecom spam alerts (e.g. Airtel) | **Pehredaar** |
| --- | --- | --- | --- | --- |
| Works on a basic feature phone | No (Pixel / Android only) | No (smartphone app) | Yes | **Yes** |
| Listens to what the caller says | Yes | No (number reputation) | No (number reputation) | **Yes** |
| Catches a scammer on a fresh number | Partly | Rarely | Rarely | **Yes, judges the words** |
| Warning spoken aloud in Hindi | No | No | No | **Yes** |
| Family alerted in real time | No | No | No | **Yes (Telegram)** |
| Parent has to read or tap anything | Yes | Yes | Reads a label | **No** |

*Check these entries against each product's current features before submitting.*

## Results, challenges and learnings

**Results** *(fill in after testing; don't estimate)*

- Test calls placed end to end: \[number\]
- Scam scripts correctly blocked or warned: \[x of y\]
- Genuine calls let through: \[x of y\]
- Typical time from caller's answer to verdict: \[seconds\]
- Automated tests passing: 75, run on every push with GitHub Actions

**Challenges**

- **Call-forwarding loop.** Forwarding the parent's number to the AI, then connecting approved calls back to that same number, would loop. Two SIMs solve it: SIM 1 is public and forwards everything; approved calls ring SIM 2, which only Pehredaar knows.
- **Getting a phone number.** Amazon Connect needs local documents for an Indian number, and approval can take weeks. So the demo runs in us-east-1 on a US number, and callers dial it directly instead of through a forwarded Indian SIM.
- **A caller is waiting.** The verdict has to arrive in seconds, so the Bedrock call has a short timeout and the screener never waits on the AI for long.
- **The AI must never be a single point of failure.** If Bedrock errors, times out or returns something unusable, keyword rules in English, Hinglish and Devanagari still decide. If the rules see a strong scam signal the AI missed, the call is still warned.
- **Hindi and Hinglish speech.** Callers mix languages mid-sentence. \[Add what you found while testing Lex transcription.\]

**What we learned**

- &#91;Add two or three honest lessons from the build.\]

## AI tools used

As the rules require, here is every AI tool used to build Pehredaar:

- **Claude (Anthropic), through Claude Code:** used for brainstorming and originality checks, planning the architecture, writing and reviewing code and tests, and drafting documentation and this writeup. Every change was reviewed and accepted by me.
- **Amazon Bedrock:** the model that judges calls at runtime is part of the product, not a build tool. \[Name the Bedrock model you deploy with.\]

&#91;Add any other AI tool you used, or delete this line.\]

## What's next

- **More languages.** Add Marathi, Tamil, Bengali and other regional languages for both the screening question and the spoken warning.
- **An Indian number.** Move Pehredaar from the demo’s US number to an Indian number on Amazon Connect, so the parent’s SIM forwards calls within India.
- **One SIM instead of two.** Work with a telecom partner so screening can happen inside the network, without a second SIM.
- **Shared scam memory.** When one family's screener blocks a number, warn every other Pehredaar user about it, and report it to the government's Chakshu portal.
- **Family dashboard.** A simple page where children add trusted contacts, review screened calls and change settings.
- **Pilot.** Test with a small group of families and senior-citizen groups, and measure how many scam calls are stopped.
