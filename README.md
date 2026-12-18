# Pehredaar (पहरेदार)

**An AI call screener for parents who use a basic keypad phone.**

Pehredaar picks up first. It listens to unknown callers in Hindi or English, decides whether the call is
genuine, suspicious or a scam, and only then lets the phone ring. Scam calls are blocked, suspicious
calls come with a spoken warning to the parent, and the family gets a Telegram alert.

Built for AWS Winter Hacks (Dec 17–20, 2026).

## Why

Phone scams in India target older people who are alone at home: fake electricity-bill calls, "your
parcel has drugs" courier calls, "digital arrest" by fake police, fake KYC and OTP requests. Most
scam-protection apps need a smartphone. Many parents still use a keypad phone, so Pehredaar works on
the phone network instead of on the handset.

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

Pehredaar fails safe: if anything goes wrong, the call is treated as SUSPICIOUS, so a genuine caller is
never cut off.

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
| `scripts/add_contact.py` | Adds a family member to the allowlist |
| `site/index.html`, `site/deploy.sh` | The project website (built before the hackathon) and a script that deploys it to AWS Amplify |
| `site/explainer.html` | A one-page explainer of Pehredaar for family and judges (built before the hackathon) |
| `docs/architecture.md` | How the pieces fit: contact flow, what the bot says, how verdicts are decided, data, alerts |
| `docs/build-plan.md` | The day-by-day plan for Dec 17–20, with risks and fallbacks |
| `docs/submission.md` | The hackathon submission writeup |
| `docs/pitch-deck.pdf` | The 13-slide pitch deck (made before the hackathon) |
| `docs/demo-script.md` | The 3-minute demo: the Bhopal opener, three live calls, and the close |
| `docs/setup.md` | Console steps for the Lex V2 bot and the Amazon Connect contact flow |

## Deploy

Everything runs in one region, `us-east-1`, because Amazon Connect, the Lex V2 bot and the Lambdas must
share it. The easiest place to run these commands is AWS CloudShell, which already has the AWS CLI, SAM
and Python.

1. **Pick a Bedrock model.** In the Bedrock console, open the model catalogue and choose a fast model that
   supports the Converse API. Copy its model ID, or its inference profile ID (starting with `us.`) if the
   console shows one.
2. **Make a Telegram bot.** Message `@BotFather` on Telegram, send `/newbot` and keep the token it gives
   you secret. Add the bot to a family group, send a message there, then open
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

`site/index.html` is a single page with no build step. To put it on AWS Amplify Hosting, either zip
`index.html` and drag it into **Amplify → Create new app → Deploy without Git**, or run this from a
terminal signed in to AWS:

```bash
bash site/deploy.sh
```

## Tests

```bash
pip install pytest
pytest -q
```

The tests need no AWS account: Bedrock, DynamoDB, SSM and Telegram are replaced with fakes.
