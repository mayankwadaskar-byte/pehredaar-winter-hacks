# Pehredaar (पहरेदार)

**An AI call screener for parents who use a basic keypad phone.**

Pehredaar picks up first. It listens to unknown callers in Hindi or English, decides whether the call is
genuine, suspicious or a scam, and only then lets the phone ring. Scam calls are blocked, suspicious
calls come with a spoken warning to the parent, and the family gets a Telegram alert.

**This winter, keep your parents safe from scam calls.**

**Website:** [pehredaar-winter-hacks-zdvo.vercel.app](https://pehredaar-winter-hacks-zdvo.vercel.app/) ·
**Explainer:** [pehredaar-winter-hacks-zdvo.vercel.app/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html)

The warning Maa hears before a suspicious call connects:

> **सावधान! यह कॉल धोखाधड़ी हो सकती है। किसी को भी OTP, PIN या पैसे न दें।**
>
> *"Careful! This call could be a fraud. Don't give anyone an OTP, a PIN or money."*

No reading and no app: just a familiar language at the moment it matters. Your parent needs no
smartphone, no app and no internet, only a dual-SIM keypad phone.

Built for **Winter Hacks** (WeMakeDevs × AWS Builder Center, Bharat Builds), Dec 17–20, 2026.

## Why

Phone scams in India target older people who are alone at home: fake electricity-bill calls, "your
parcel has drugs" courier calls, "digital arrest" by fake police, fake KYC and OTP requests. Most
scam-protection apps need a smartphone. Many parents still use a keypad phone, so Pehredaar works on
the phone network instead of on the handset.

## Why winter

Winter hands scammers their best scripts, and puts the people they target most at the most risk:

- **Heating and electricity bills peak.** Heaters and geysers push bills up, so "your electricity will be
  cut tonight, pay this bill now" sounds believable.
- **It's festive season.** Christmas, New Year and wedding season bring courier and gift parcels, so
  "a FedEx parcel in your name has drugs" and "you've won a New Year prize, pay the fee" land more often.
  With more gifts and payments changing hands, "I sent you money by mistake" is easier to fall for.
- **Parents are more alone.** In the cold months many elderly parents stay indoors, often in a different
  city from their children. A scammer's call may be the only conversation of their day, and there is
  no one beside them to say "this sounds wrong".
- **Family is busy and far away.** Year-end deadlines and travel mean children check in less, right when
  scammers call more.

### The numbers

- **Digital arrest scams alone:** about **1.24 lakh complaints and ₹1,935 crore lost in 2024**, according to
  government figures given to the Supreme Court ([ThePrint](https://theprint.in/judiciary/e-zero-fir-mechanism-now-operational-in-19-states-govt-tells-sc-bench-hearing-digital-arrests-case/3005204/)).
  In **January–August 2026, another ~21,900 complaints and over ₹647 crore** were reported to the court
  ([The420](https://the420.in/?p=103978)).
- **Older people are the main targets.** Pune Cyber Police data shows senior citizens lost **over ₹100 crore
  in 136 digital arrest scams in 19 months** (₹53.52 crore in 2025, ₹46.27 crore in January–July 2026)
  ([Punekar News](https://www.punekarnews.in/senior-citizens-lose-rs-100-crore-in-136-digital-arrest-scams-in-pune-in-19-months/)),
  and Chandigarh police describe senior citizens as the primary targets ([The420](https://the420.in/chandigarh-digital-arrest-scams-8-crore-2026/)).
- **Festive season brings more scams.** In McAfee's Diwali 2025 survey, **1 in 3 Indians** said they were
  hit by online fraud during the festive season, and **91%** received suspicious shopping messages
  ([Business Standard](https://www.business-standard.com/industry/news/diwali-cyber-scams-ai-deepfake-fraud-online-shopping-india-125101000975_1.html)).
  Police also reported an **86% increase in fake delivery websites** during the festive rush ([Metro India](https://www.metroindia.net/news/articlenews/spike-in-fake-delivery-websites-during-festive-season-33402)).
- **Electricity-bill scams hit the elderly.** A 68-year-old in Bhopal lost **₹8 lakh** after a caller
  threatened to cut his power ([Free Press Journal](https://www.freepressjournal.in/bhopal/bhopal-cyber-fraud-surge-elderly-man-loses-8-lakh-in-fake-electricity-scam)).
  A 66-year-old retired officer in Jalandhar lost **₹1.2 lakh** the same way; the electricity department
  says it never sends such messages ([The Tribune](https://www.tribuneindia.com/news/jalandhar/sr-citizen-loses-rs-1-2l-in-electricity-bill-scam-427428)).

Pehredaar puts a guard on the line through the season: it hears the scam first, warns your parent in
their language, and tells you instantly, wherever you are.

**Winter-season scam scripts it is tuned for:** electricity and heating-bill threats, festive parcel and
customs calls, New Year lottery and gift fees, year-end "KYC expiry" and bank calls, and "wrong transfer"
refund requests.

## Why this is different

| | Google Scam Detection | Truecaller Family | Airtel network filter | **Pehredaar** |
|---|---|---|---|---|
| Works on feature phones | ❌ | ❌ | ⚠️ unclear | ✅ |
| Understands what the caller says | ✅ | ❌ | ❌ (call patterns only) | ✅ |
| Alerts the family live | ❌ | ✅ (app only) | ❌ | ✅ |
| Hindi or English voice warning | ⚠️ Hindi | ❌ | ❌ | ✅ |

## How it works

1. Maa's public number (SIM 1) forwards every call to Pehredaar's number on Amazon Connect.
2. Family numbers on the allowlist are connected straight away.
3. Anyone else is asked who they are and why they're calling. An Amazon Lex V2 bot (Hindi, `hi_IN`)
   turns their answer into text.
4. A Lambda function asks an AI model on Amazon Bedrock to judge it, with local keyword rules as a
   safety net.
5. The verdict decides what happens:
   - **GENUINE**: the call goes through to Maa's private number (SIM 2).
   - **SUSPICIOUS**: the call goes through, but Maa first hears a warning in Hindi.
   - **SCAM**: the call is ended, and the family gets a Telegram alert.

**Why two SIMs:** if approved calls were connected back to SIM 1, they would be forwarded to Pehredaar
again, in a loop. SIM 2 is a private number that only Pehredaar knows, so scammers can't reach it.

## Safety design

- **A call never fails because of the AI.** If Bedrock errors, times out, refuses or returns unusable
  JSON, the keyword rules decide. If anything else goes wrong, the call is treated as SUSPICIOUS: Maa
  hears the warning and the call still connects, so a genuine caller is never cut off.
- **When the AI answers, blocking needs its agreement.** If the AI calls a caller genuine but the rules
  see a strong scam signal, the call is connected with a warning instead of being blocked. Without the
  AI, the rules block only on a strong signal plus a second one.
- **The AI never writes what Maa hears.** The warning and the caller's messages are fixed sentences, so a
  caller can't talk the model into saying something unsafe. A caller who gives the screener orders is
  itself a red flag.
- **Silent callers** get a warning, not a block.
- **Privacy.** Call transcripts are deleted after 90 days, and both tables are encrypted at rest.
- **No secrets in code.** The Telegram token lives in SSM Parameter Store and is never logged.

> **Hackathon demo:** Pehredaar's number is a US number on Amazon Connect in `us-east-1`, and the demo
> calls it directly. An Indian number needs local documents and can take weeks; moving to one is next.

## About this repo

The idea, research and architecture were planned before the hackathon. The call-screening code
(`src/`, `tests/`, `template.yaml`, `scripts/`) was written from scratch during Winter Hacks.

The project website, the explainer page (`site/`), the pitch deck (`docs/pitch-deck.pdf`) and a first
draft of the submission writeup (`docs/submission.md`) are the exception: all were made on Dec 8, before
the hackathon, and added here on Dec 18. During the
hackathon they only got small updates: the US-number demo note, the link to this repo, the explainer's
status and plan, the deck's "What's next" slide, and the deploy script's default region.

## What's in the repo

| Path | What it does |
|---|---|
| `src/pehredaar/handlers/allowlist.py` | Lambda that Amazon Connect calls first: is the caller family? |
| `src/pehredaar/handlers/screen.py` | Lambda code hook for the Lex V2 bot: judges the caller, logs the call, alerts the family |
| `src/pehredaar/judge.py`, `prompt.py` | The AI judge on Amazon Bedrock (Converse API), with a fixed system prompt |
| `src/pehredaar/scam_rules.py` | Keyword rules for Indian scam scripts in Hindi, Hinglish and English; the safety net |
| `src/pehredaar/alerts.py` | Telegram alerts to the family |
| `src/pehredaar/store.py` | DynamoDB family allowlist and call log (transcripts expire after 90 days) |
| `template.yaml` | AWS SAM template: two Lambdas, two DynamoDB tables, IAM permissions |
| `scripts/deploy.sh` | One-command deploy and test, for AWS CloudShell |
| `scripts/add_contact.py` | Adds a family member to the allowlist |
| `index.html`, `explainer.html`, `pehredaar-website.zip` | Copies of the website and explainer at the repo root, which Vercel serves |
| `site/index.html`, `site/deploy.sh` | The project website (built before the hackathon) and a script that deploys it to AWS Amplify |
| `site/explainer.html` | A one-page explainer of Pehredaar for family and judges (built before the hackathon), live at [/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html) |
| `docs/architecture.md` | How the pieces fit: contact flow, what the bot says, how verdicts are decided, data, alerts |
| `docs/build-plan.md` | The day-by-day plan for Dec 17–20, with risks and fallbacks |
| `docs/submission.md` | The hackathon submission writeup |
| `docs/pitch-deck.pdf` | The 13-slide pitch deck (made before the hackathon) |
| `docs/demo-script.md` | The 3-minute demo: the Bhopal opener, three live calls, and the close |
| `docs/setup.md` | Console steps for the Lex V2 bot and the Amazon Connect contact flow |

## Deploy

**Quickest way:** in AWS CloudShell (us-east-1), run `bash scripts/deploy.sh` after cloning. It checks
Bedrock, asks for the Telegram bot token without showing it, saves it in SSM, finds the family group,
deploys the stack and tests the judge with a scam line and a genuine line. The steps below do the same by hand.

Everything runs in one region, `us-east-1`, because Amazon Connect, the Lex V2 bot and the Lambdas must
share it. The easiest place to run these commands is AWS CloudShell, which already has the AWS CLI, SAM
and Python.

1. **Pick a Bedrock model.** In the Bedrock console, open the model catalogue and choose a fast model that
   supports the Converse API. Copy its model ID, or its inference profile ID (starting with `us.`) if the
   console shows one.
2. **Make a Telegram bot.** Message `@BotFather` on Telegram, send `/newbot` and keep the token it gives
   you secret. Add the bot to a family group, send `/start@YourBotName` there (bots don't see ordinary group messages), then open
   `https://api.telegram.org/bot<token>/getUpdates` and copy the group's `chat.id` (it starts with `-`).
3. **Save the token in SSM Parameter Store.** This asks for the token without showing it on screen:

   ```bash
   read -rs TOKEN && aws ssm put-parameter --region us-east-1 --name /pehredaar/telegram-bot-token --type SecureString --value "$TOKEN"
   ```

4. **Deploy.**

   ```bash
   git clone https://github.com/mayankwadaskar-byte/pehredaar-winter-hacks && cd pehredaar-winter-hacks
   sam deploy --guided --stack-name pehredaar --region us-east-1 --capabilities CAPABILITY_IAM
   ```

   Give it `TelegramChatId` and `BedrockModelId`; the other settings have defaults. `sam build` isn't
   needed: the code has no dependencies beyond boto3, which the Lambda runtime includes.

5. **Test the judge without a phone.** This sends the electricity-bill scam line straight to the Lambda:

   ```bash
   FN=$(aws cloudformation describe-stacks --region us-east-1 --stack-name pehredaar --query "Stacks[0].Outputs[?OutputKey=='ScreenFunctionArn'].OutputValue" --output text)
   aws lambda invoke --region us-east-1 --function-name "$FN" --cli-binary-format raw-in-base64-out --payload '{"inputTranscript":"Main bijli vibhag se bol raha hoon. Aaj raat bijli kat jayegi, abhi payment kar dijiye.","sessionState":{"sessionAttributes":{"caller":"+15550100"},"intent":{"name":"ScreenCall"}}}' out.json && cat out.json
   ```

   `out.json` should show `"verdict": "SCAM"`, the family group should get a Telegram alert, and the Calls
   table should have a new row.

6. **Add family numbers** to the allowlist:

   ```bash
   python3 scripts/add_contact.py "+91 98765 43210" Rahul
   ```

7. **Build the Lex V2 bot and the Amazon Connect contact flow** by following [docs/setup.md](docs/setup.md).

## Website

The website is live at [pehredaar-winter-hacks-zdvo.vercel.app](https://pehredaar-winter-hacks-zdvo.vercel.app/), hosted on Vercel from the
`index.html` at the root of this repo, a copy of `site/index.html`. The explainer is live at
[/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html), from the root `explainer.html`, a copy of `site/explainer.html`. Keep each pair
the same when you edit them.

`site/index.html` is a single page with no build step. To put it on AWS Amplify Hosting, either zip
`index.html` and drag it into **Amplify → Create new app → Deploy without Git**, or run this from a
terminal signed in to AWS:

```bash
bash site/deploy.sh
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

The tests need no AWS account: Bedrock, DynamoDB, SSM and Telegram are replaced with fakes.
