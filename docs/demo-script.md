# Demo script (3 minutes)

## 0:00–0:30 Opener: the Bhopal case

> "A 68-year-old man in Arera Colony, Bhopal, got a phone call. The caller said he was from the
> electricity company: there was a pending bill, and his power would be cut tonight. To stop it, he only
> had to make a small 'registration' payment.
>
> Soon after, **₹8 lakh** was withdrawn from his bank account.
>
> In winter, when bills are high and a power cut in the cold is the last thing anyone wants, this script
> works even better. And many older people still use a basic phone: no app, no scam filter, nobody on
> the line with them.
>
> So we built one."

Source: [Free Press Journal](https://www.freepressjournal.in/bhopal/bhopal-cyber-fraud-surge-elderly-man-loses-8-lakh-in-fake-electricity-scam).
Open the article and confirm the details before the demo; they were taken from a search summary.

On screen: the headline, then a basic feature phone.

## 0:30–2:05 Live demo: the same call, with Pehredaar

1. **Set the scene (10 s):** "This is Maa's feature phone, and this is Pehredaar's number on Amazon Connect.
   In real life, Maa's own SIM forwards every call to it. For this demo, we'll call Pehredaar directly."
   (Pehredaar's number is a US number in Amazon Connect, us-east-1: it can be claimed instantly, while an
   Indian number needs local documents.)
2. **Re-enact the Bhopal call (25 s):** someone dials Pehredaar's number, from Connect's browser softphone
   or any phone with international calling, and reads the scammer's
   script: *"Main bijli vibhag se bol raha hoon. Aapka bill pending hai, aaj raat bijli kat jayegi.
   Abhi registration ke liye chhota payment kar dijiye."*
3. **Pehredaar answers first (15 s):** it asks, in Hindi, *"नमस्ते, यह कॉल पहरेदार ले रहा है। कृपया अपना
   नाम और कॉल करने का कारण बताइए।"* ("Hello, Pehredaar is taking this call. Please say your name and why
   you're calling.") It judges the answer, then the caller hears *"माफ़ कीजिए, यह कॉल जोड़ी नहीं जा सकती।
   धन्यवाद।"* ("Sorry, this call can't be connected.") and the call ends. Maa's phone never rings.
4. **The family alert (15 s):** your phone, held up to the camera, gets a Telegram message like this
   (the "Why" reasons and the last-but-one line are the AI's own words, so they vary):

   > 🚫 Pehredaar blocked a scam call to Maa
   > From: +1…
   > Type: electricity bill threat
   > They said: "Main bijli vibhag se bol raha hoon. Aapka bill pending hai, aaj raat bijli kat jayegi…"
   > Why: threatens a power cut tonight; asks for an urgent payment
   > The caller claimed to be from the electricity board and asked for a payment.
   > The call was ended. Maa's phone did not ring.
5. **The Hindi warning (20 s):** a second call, a grey area: *"Courier se bol raha hoon, aapka parcel
   aaya hai, address confirm karna tha."* It could be genuine, so Pehredaar connects it, but first Maa
   hears a calm warning in Hindi, played on speaker for the judges. The caller hears *"धन्यवाद। कृपया
   लाइन पर बने रहिए, आपकी कॉल जोड़ी जा रही है।"* ("Thank you. Please stay on the line while I connect
   you."), and the family gets a "⚠️ Suspicious call to Maa" alert. Maa hears:

   > **सावधान! यह कॉल धोखाधड़ी हो सकती है। किसी को भी OTP, PIN या पैसे न दें।**
   >
   > *(Saavdhan! Yeh call dhokhadhadi ho sakti hai. Kisi ko bhi OTP, PIN ya paise na dein.)*
   >
   > "Careful! This call could be a fraud. Don't give anyone an OTP, a PIN or money."

   Say: "Maa doesn't use apps or read long messages. So Pehredaar simply speaks to her, in Hindi."
6. **Contrast (10 s):** a third call, from a "clinic confirming tomorrow's appointment", is connected
   with no warning, and Maa's phone rings as normal. Pehredaar stops scams, not genuine callers.

### Making the Hindi warning work

- The Lex bot returns the warning as the session attribute `parent_warning`, and Connect plays it with
  Amazon Polly's Hindi voice before a SUSPICIOUS call connects. Set `ParentLanguage` to `en` when
  deploying to use English instead.
- Test early that Maa actually hears it on a transfer to her +91 number: this isn't verified yet. The
  [setup guide](setup.md) has the steps and a fallback.
- Optional touch: play a clip recorded in a family member's voice, so Maa hears her own child warning her.
- Rehearse the courier call several times: the AI must judge it SUSPICIOUS, not SCAM or GENUINE. If it
  wobbles, adjust the script until it lands in the middle every time.

## 2:05–2:25 How it works

- The flow from [architecture.md](architecture.md): Amazon Connect → Lambda allowlist → Lex → AI model on
  Amazon Bedrock → DynamoDB → Telegram.
- The two-SIM trick, in one sentence: in real use SIM 1 forwards to Pehredaar's number, and approved calls ring SIM 2.
- The safety net: if the AI fails, keyword rules still decide, so a call never breaks.

## 2:25–3:00 Why it matters, and close

- **It isn't one unlucky man. (20 s)** Say:

  > "Bhopal isn't a one-off. In Pune, an 82-year-old was told he was under 'digital arrest' and lost
  > **₹10.74 crore**. Police traced it through more than 5,000 bank accounts. An 83-year-old retired
  > defence officer in Kondhwa lost **₹1 crore** the same way over about four weeks.
  > Across Pune, senior citizens lost **over ₹100 crore** to these scams in just 19 months.
  > Parents like these need a warning in their own language, before they pick up. That's Pehredaar."

  On screen: the two Pune headlines side by side, then the ₹100 crore figure.

  Sources: [₹10.74 crore case](https://www.punekarnews.in/rs-10-74-crore-fraud-5436-bank-accounts-pune-police-arrest-key-digital-arrest-scam-accused/),
  [₹1 crore case](https://www.punekarnews.in/pune-retired-defence-official-loses-rs-1-crore-in-digital-arrest-scam/),
  [₹100 crore in 19 months](https://www.punekarnews.in/senior-citizens-lose-rs-100-crore-in-136-digital-arrest-scams-in-pune-in-19-months/)
  (Punekar News). Open each one and confirm the figures before the demo; they were taken from a search
  summary, and outlets report the ₹10.74 crore case's amounts slightly differently.

- The numbers nationally: ₹1,935 crore lost to digital arrest scams in 2024 ([ThePrint](https://theprint.in/judiciary/e-zero-fir-mechanism-now-operational-in-19-states-govt-tells-sc-bench-hearing-digital-arrests-case/3005204/),
  reporting government figures given to the Supreme Court).
- The comparison table: the only one that works on a feature phone and alerts the family live.
- Close: **"The man in Bhopal didn't need a new phone. He needed someone to pick up first.
  This winter, Pehredaar picks up first."**
- Last screen: the three links, as on the deck's closing slide:
  - Website: [pehredaar-winter-hacks-zdvo.vercel.app](https://pehredaar-winter-hacks-zdvo.vercel.app/)
  - Explainer: [pehredaar-winter-hacks-zdvo.vercel.app/explainer.html](https://pehredaar-winter-hacks-zdvo.vercel.app/explainer.html)
  - Code: [github.com/mayankwadaskar-byte/pehredaar-winter-hacks](https://github.com/mayankwadaskar-byte/pehredaar-winter-hacks)

## Rehearsal checklist

- [ ] Run the demo end to end at least three times on the day
- [ ] Have a recorded backup video in case the phone line fails live
- [ ] Keep the scammer script on a card for whoever plays the caller
- [ ] Make sure the alert phone's notifications are on and loud enough
- [ ] Transfer one test call from Amazon Connect to Maa's +91 number early; if Connect can't call India, ask AWS Support to enable it
