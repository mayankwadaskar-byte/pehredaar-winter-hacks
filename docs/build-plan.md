# Build plan (Winter Hacks, Dec 17–20)

> **Status, Dec 18:** the code in this repo is written and its tests pass (75), but nothing is deployed to
> AWS yet. The website is live at [pehredaar-winter-hacks-zdvo.vercel.app](https://pehredaar-winter-hacks-zdvo.vercel.app/),
> with the explainer at [/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html).
> Boxes are ticked only once a step works for real.

## Before Dec 17: setup only
Check the rules on what may be prepared before the start.
- [ ] AWS account, a $10 billing alarm, free-tier credits
- [ ] Bedrock model access for your chosen model
- [ ] Amazon Connect instance in `us-east-1` and a US DID number (an Indian number needs local documents
      and can take weeks)
- [ ] Check Hindi (`hi_IN`) and Indian English support in Lex V2, Transcribe and Polly in `us-east-1`, and
      pick the Polly voices that sound clearest on a phone line
- [ ] Call forwarding is skipped for the demo: callers dial the US number directly. Test it later, once
      Pehredaar has an Indian number
- [ ] Dual-SIM feature phone for the live demo
- [ ] Telegram bot from @BotFather, token saved in SSM

## Day 1 (Thu): the phone line works
- [ ] `sam deploy` in `us-east-1`; contact flow answers, greets and transfers to SIM 2 (`+91…`)
- [ ] Check the Connect instance can call India; if not, ask AWS Support to enable it the same day
- [ ] Allowlist: family numbers are put straight through (add them with `scripts/add_contact.py`)
- [ ] **Goal:** dial Pehredaar's US number (from the Connect softphone or any phone with international
      calling) → SIM 2 rings through Pehredaar

## Day 2 (Fri): the AI brain
- [ ] Lex bot asks "Who is calling and why?" in Hindi
- [ ] ScreenFunction judges the answer with Bedrock; route by verdict
- [ ] Parent's warning in Hindi or English, chosen with the `ParentLanguage` deploy setting. The warning is
      fixed text, never written by the AI (see [architecture.md](architecture.md))
- [ ] Call log in DynamoDB
- [ ] Test ~20 scripted calls (10 scam, 10 genuine); record accuracy

## Day 3 (Sat): family alerts and dashboard
- [ ] Telegram alert with transcript and red flags
- [ ] Dashboard (S3 + CloudFront): live calls, blocked scams, scam types
- [ ] **Hindi (or English) warning to the parent before suspicious calls**, spoken by Polly before the
      call connects. Test first that Connect can play it to an external +91 number on transfer; if not,
      use the fallback in [setup.md](setup.md), or change the courier scene in the demo. Optional touch: a
      recorded clip in a family member's voice instead
- [ ] Test the grey-area courier call from the demo script until the AI judges it SUSPICIOUS every time
- [ ] Stretch: keep listening after connecting; alert if the caller asks for an OTP mid-call

## Day 4 (Sun): make it presentable
- [ ] Rehearse the demo in [demo-script.md](demo-script.md): open with the Bhopal case, dial Pehredaar's US number and re-enact the call → blocked → Telegram alert; say once that in real use Maa's SIM forwards to it
- [ ] Check the Hindi warning is loud and clear on speaker in the demo room or recording
- [ ] 3-minute video: problem, live demo, architecture, what's different
- [ ] README with architecture diagram and comparison table
- [x] Website live on Vercel: [pehredaar-winter-hacks-zdvo.vercel.app](https://pehredaar-winter-hacks-zdvo.vercel.app/), with the explainer at [/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html), linked from the README, writeup, deck and demo script
- [ ] Submit by the evening, not at 11:59 PM

## Risks and fallbacks
| Risk | Fallback |
|---|---|
| Connect can't call India (+91) | Ask AWS Support to enable India; until then, show the transfer step in the contact flow and logs |
| International call costs from a phone | Place the demo calls from the Connect softphone in a browser |
| Phone line too fiddly | Judges call through the Connect softphone in a browser |
| Polly's voice sounds robotic on the phone line | Try the other Hindi voice, or play a recorded clip |
| AI doesn't judge the courier call SUSPICIOUS | Adjust the caller's script; fall back to showing only the scam and genuine calls |
| AI blocks genuine callers | Connect suspicious calls with a warning; block only clear scams |
| Costs | Short test calls; watch the billing alarm |
