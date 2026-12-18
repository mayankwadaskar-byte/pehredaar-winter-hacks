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

The idea, research and architecture were planned before the hackathon. The code in this repo was
written from scratch during Winter Hacks.
