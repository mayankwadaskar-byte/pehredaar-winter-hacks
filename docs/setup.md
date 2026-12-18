# Console setup: the Lex V2 bot and the Amazon Connect contact flow

Do these after `sam deploy` (see the README). Use `us-east-1` for everything. You'll need the stack
outputs `ScreenFunctionArn` and `AllowlistFunctionArn`.

## 1. The Lex V2 bot

1. In the **Amazon Lex** console, choose **Create bot → Create a blank bot**.
   - Name: `Pehredaar`. Let Lex create a role with basic permissions.
   - Children's privacy (COPPA): **No**.
   - Idle session timeout: 1 minute.
2. Add the language **Hindi (India)**, `hi_IN`. For the voice, pick a Hindi Polly voice such as Kajal or
   Aditi.
3. Create an intent named **`ScreenCall`**.
   - Add sample utterances that sound like how callers introduce themselves, in Devanagari and in Latin
     letters, for example:
     - `मैं बिजली विभाग से बोल रहा हूँ`
     - `main courier company se bol raha hoon`
     - `bank se call kar raha hoon`
     - `main aapke bete ka dost hoon`
     - `clinic se bol rahe hain`
     - `नमस्ते`
   - No slots and no confirmation.
   - Under **Fulfillment → Advanced options**, turn on **Use a Lambda function for fulfillment**.
   - Leave the closing response empty: the Lambda sends what the caller hears.
4. Open the built-in **`FallbackIntent`** and turn on the same fulfillment Lambda option there, so a
   caller whose words match no sample is still judged.
5. **Build** the bot.
6. Create a **version**, then an **alias** named `live` that points to it. In the alias, open
   **Languages → Hindi (India)** and choose the `ScreenFunction` Lambda (version `$LATEST`).
7. Test it in the console's test window with the alias `live`: type
   `Main bijli vibhag se bol raha hoon, aaj raat bijli kat jayegi, abhi payment kar dijiye`.
   Lex should reply `माफ़ कीजिए, यह कॉल जोड़ी नहीं जा सकती।`, and **Inspect** should show the session
   attribute `verdict` = `SCAM`.

## 2. Connect the Lambda and the bot to your instance

In the **Amazon Connect** console, open your instance, then **Flows**:

- Under **AWS Lambda**, add `AllowlistFunction`.
- Under **Amazon Lex**, choose region `us-east-1`, bot `Pehredaar`, alias `live`, and add it.

## 3. The contact flow

In the Connect admin website, go to **Routing → Flows → Create flow** and name it `Pehredaar screening`.
Add these blocks in order:

1. **Set voice**: language Hindi, voice Kajal or Aditi.
2. **Set logging behavior**: enabled, so each call shows up in CloudWatch while you test.
3. **Invoke AWS Lambda function**: `AllowlistFunction`, timeout 3 seconds, response validation
   **STRING_MAP**.
4. **Check contact attributes**: namespace **External**, key `known`, condition **Equals** `true`.
   - **Match** (family): go to block 7, the transfer to SIM 2.
   - **No match**: continue to block 5.
5. **Get customer input**
   - Prompt, as text-to-speech:
     `नमस्ते, यह कॉल पहरेदार ले रहा है। कृपया अपना नाम और कॉल करने का कारण बताइए।`
     ("Hello, Pehredaar is taking this call. Please say your name and why you're calling.")
   - **Amazon Lex** tab: bot `Pehredaar`, alias `live`. Add the intent `ScreenCall`.
   - **Session attributes**:
     - `caller` = system attribute **Customer number**
     - `contact_id` = system attribute **Contact id**
   - Route the `ScreenCall`, **Default** and **Error** branches all to block 6.
6. **Check contact attributes**: namespace **Lex**, type **Session attributes**, key `verdict`.
   - **Equals `SCAM`** → **Disconnect / hang up**. The bot has already told the caller the call can't be
     connected.
   - **Equals `GENUINE`** → block 7.
   - **Equals `SUSPICIOUS`**, and **No match** → block 7 with the warning (see "Warning Maa" below).
     Treating no match as suspicious means an error never drops a call that might be genuine.
7. **Transfer to phone number**: country code +91, Maa's SIM 2 number. Leave the caller ID setting empty,
   so Maa's phone shows the caller's own number.
8. Add **Disconnect / hang up** after the transfer's error branches, then **Save** and **Publish**.

Then go to **Channels → Phone numbers**, open Pehredaar's US number and set its flow to
`Pehredaar screening`.

## Warning Maa before a suspicious call: test this first

The design plays `$.Lex.SessionAttributes.parent_warning` to Maa when she answers, before the caller is
connected. **This is not verified yet:** Amazon Connect's whisper flows are documented for agents and
queues, and it isn't clear that a prompt can play to the person who answers an external transfer.

Test it with one call before relying on it. If Maa doesn't hear the warning, the fallback is to make Maa a
Connect agent with a desk phone set to SIM 2, send suspicious calls to her through a queue, and play the
warning as that agent's whisper, which Connect supports.

## The website

The website is already live at [pehredaar-winter-hacks-zdvo.vercel.app](https://pehredaar-winter-hacks-zdvo.vercel.app/), with the explainer at
[/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html). It needs no AWS setup: Vercel deploys it from this repo on every
push to `main`.

To change it, edit `site/index.html` or `site/explainer.html`, copy the file to the repo root (Vercel
serves the root copies), and push:

```bash
cp site/index.html site/explainer.html . && git add index.html explainer.html site && git commit -m "Update the website" && git push
```

## Checks before the demo

- [ ] One transfer to a +91 number goes through. If Connect refuses India, ask AWS Support to enable it.
- [ ] All three demo calls work: scam (ended, alert sent), suspicious (warning, connected, alert sent) and
      genuine (connected, no alert).
- [ ] A family number on the allowlist rings straight through.
- [ ] Each call has a row in the Calls DynamoDB table.
- [ ] The [website](https://pehredaar-winter-hacks-zdvo.vercel.app/) and the [explainer](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html) load, and their links work.
