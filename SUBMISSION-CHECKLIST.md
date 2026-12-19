# LabLink Voice — Twilio Voice AI Hackathon submission checklist

Track 1: The Voice AI Agent. Deadline **2027-01-26 02:00 WAT**
(2027-01-25 17:00 PT). Winners announced **2027-02-19 14:00 PT** by
Devpost email; selected winners must respond and claim within **10
business days** or the prize may be forfeited. Prizes Track 1: $7,500 /
$3,000, plus 6 x $1,500 honorable mentions across tracks ($30,000 total).

## Gap audit vs the rules (2026-12-19)

| Requirement / criterion | Status | Evidence / gap |
|---|---|---|
| Conversation Relay / Agent Connect / Media Streams / SIP | Built, not yet live on a number | `/voice` TwiML + WS `/relay`, interrupt/DTMF, signature validation; live proof waits on credit + number |
| Bring your own LLM | Optional adapter included, mock-tested, NOT live | `llm_adapter.py` OpenAI/Anthropic/Gemini intent allowlist, guardrails first, fallback deterministic; claim only as included module until a key is configured and tested |
| Text description | Draft approved 2026-12-17, updated 2026-12-19 | `DEVPOST_DRAFT.md`; final text needs Daba approval with number + video filled |
| Public repo, open-source license visible at top | Done | https://github.com/akwayi20/lablink-voice, MIT `LICENSE` at repo root, README license badge |
| Demo video <3 min, public YouTube, live call in first 10-15s | Script ready, not recorded | `DEMO_SCRIPT.md` opens dialing live; record only after number live |
| Testing phone number for judges | Pending | US +1 number $1.15/mo from $25 credit, Daba approval gate |
| Optional architecture write-up | Done | `ARCHITECTURE.md` |
| Tech implementation: real-time, interruptions, latency, AI model | Partial | Barge-in/DTMF handled in protocol; latency unmeasured live; LLM adapter included not live |
| Design: natural call, turn-taking, graceful errors | Partial | Browser test worldwide, 12 languages, empathetic refusal; live voice tuning pending number |
| Impact | Strong, honest | Lab callers Cameroon/worldwide, no pilot metrics claimed |
| Innovation | Strong | Refusal-to-do-medicine in code, 249/85/12 coverage, 100-test catalog, zero-PII calendar |
| Presentation | Script ready | Live-call-first hook; video pending |

## Remaining gates, in order

1. [ ] $25 Twilio credit lands (approved 2026-12-16, within 3 business
       days, latest 2026-12-21; no credits added 2026-12-23 to 2027-01-03).
       Daily watch running.
2. [ ] Daba approves account upgrade using credit + US +1 Voice/SMS number
       at $1.15/month. Billing alerts $10/$18, auto-recharge off.
3. [ ] Set Render env secrets in dashboard only (never chat/git):
       `TWILIO_AUTH_TOKEN`, `LABLINK_DEMO_KEY`; decide `LAB_HUMAN_NUMBER`
       after checking outbound rate to +237. Optional LLM key only if Daba
       approves provider + spend; then live-test adapter before claiming.
4. [ ] Webhook `POST https://lablink-voice.onrender.com/voice`; keep-warm
       ping every 10 min during testing and judging (free tier sleeps).
5. [ ] Live test calls: Cameroon +237 dials +1 international, US tester
       local; EN/FR, LAB123/456/789, DTMF, barge-in, safety handoff,
       booking. Measure latency honestly before captioning it.
6. [ ] Record demo per `DEMO_SCRIPT.md` (<3:00, live call first 15s),
       upload public YouTube, verify plays with sound.
7. [ ] Fill Devpost draft placeholders (judge number, video), Daba
       approves exact final text, submit before 2027-01-26 02:00 WAT.
       Capture confirmation + submission link.
8. [ ] Keep number, Render service, repo and video live and public through
       judging and winner announcement 2027-02-19 14:00 PT. Watch Devpost
       email; if selected, claim within 10 business days. Do not cancel
       number or let credit/hosting lapse before then.
