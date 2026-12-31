# LabLink Voice — privacy-first laboratory phone agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-82%20unit%20%2B%2012%20evals%20%2B%201000--case-brightgreen.svg)](TEST-REPORT-1000.md)
[![Live demo](https://img.shields.io/badge/live%20demo-lablink--voice.onrender.com-blue.svg)](https://lablink-voice.onrender.com/test)
[![CI](https://github.com/akwayi20/lablink-voice/actions/workflows/ci.yml/badge.svg)](https://github.com/akwayi20/lablink-voice/actions/workflows/ci.yml)

**License: [MIT](LICENSE)** · Live browser test: https://lablink-voice.onrender.com/test ·
Architecture: [`ARCHITECTURE.md`](ARCHITECTURE.md) · Roadmap: [`ROADMAP.md`](ROADMAP.md) · Security: [`SECURITY.md`](SECURITY.md) · Contributing: [`CONTRIBUTING.md`](CONTRIBUTING.md)

**Problem.** In Cameroon and much of Francophone Africa, patients travel to the lab just to ask
"are my results ready?", phone lines go unanswered, and anxious callers ask staff to interpret
results by phone — unsafe and unscalable. LabLink answers calls with full agent replies in **12 languages** (EN, FR, ES, PT, AR, SW, HA, DE, IT, ZH, HI, Cameroonian Pidgin), **249 countries** and **85 browser speech locales** selectable for worldwide testing (see `WORLDWIDE.md`),
does the logistics, and refuses — by design, in code — to do the medicine.

**What it does (designed for a live phone call via Twilio Conversation Relay; live Twilio proof pending — see judging map below)**
- AI disclosure in the first sentence, every call.
- Result-ready status (ready / pending / in-analysis), gated by reference code
  (spoken "L A B one two three" or keypad DTMF), 3-attempt lockout → human.
- Sample-collection booking (multi-turn or one-shot, EN/FR) with booking reference.
- Test preparation per test type (blood, lipid, urine, malaria).
- Opening hours; urgent/distress/diagnosis/"is it positive?" → empathetic refusal + human handoff (`<Dial>`).
- **Never speaks result values. Never diagnoses.** Safety invariants are deterministic code
  (`lablink_core.py`), unit-tested — not an LLM prompt that can be jailbroken by a caller.

## Architecture
Caller → Twilio number → `POST /voice` (TwiML `<Connect><ConversationRelay>`, signature-validated)
→ `WS /relay` (setup/prompt/dtmf/interrupt/error → text/end+handoffData)
→ deterministic dialogue core → (production) LIS API for status/booking, SMS confirmation.
`/handoff` Connect-action callback dials the lab team. `/simulate` mirrors the core over HTTP
for demos and automated testing. **Zero dependencies** — Python 3.11+ stdlib only, including a
minimal RFC6455 WebSocket server, so it deploys anywhere in seconds.
Optional LLM intent adapter (`llm_adapter.py`, OpenAI/Anthropic/Gemini via env key): classifies
only free text the deterministic matcher cannot place, into a logistics allowlist; model text is
never spoken, codes/numbers are redacted, guardrails run first, no key = disabled. Included and
mock-tested, not live on the public demo. Full diagram: `ARCHITECTURE.md`.

## Run
```bash
python3 server.py            # PORT=8080 default; GET /health
python3 -m unittest discover -s tests -v   # 82 tests
python3 evals/run_evals.py                  # 12 regression evals
python3 load_test.py http://localhost:8080 20  # 20 concurrent simulated calls
curl -X POST localhost:8080/simulate -H 'Content-Type: application/json' \
  -d '{"session_id":"demo","text":"hello"}'
```
Demo codes: `LAB123` ready · `LAB456` pending · `LAB789` in analysis.

## Deploy + connect Twilio (after $25 promo upgrade; Conversation Relay is not on trial)
1. Deploy this folder to any HTTPS host (Render/Railway/Fly/VPS) — see `Dockerfile`/`render.yaml`.
2. Set env: `PUBLIC_HOST=<your-host>`, `TWILIO_AUTH_TOKEN=<from console>`,
   `LAB_HUMAN_NUMBER=<lab team number>`, optional `LABLINK_LANG=fr-FR`, `TTS_VOICE=`.
3. Twilio Console → your voice number → Voice webhook: `POST https://<your-host>/voice`.
4. Call the number. Judges get this number on Devpost.

## v2.1 platform layer (no Twilio credentials needed to test)
- Verify OTP gate abstraction (`FakeVerify` demo OTP 123456; `TwilioVerify` refuses without live creds), enable with `LABLINK_REQUIRE_OTP=1`.
- SMS/WhatsApp templates EN/FR/Pidgin + `/webhooks/sms|whatsapp` (idempotent by MessageSid), warm-handoff SMS summary in handoffData.
- EN/FR/Cameroonian Pidgin auto-detect mid-call, distress + prompt-injection -> handoff, DTMF menu fallback, generic reference-range explanation (never personal values).
- Metrics `/dashboard` (p50/p95 latency vs 1.5s target, cost/turn, escalation/resolution, language mix), structured JSON logging, PII redaction.
- Session-store + provider-failover + retry-queue abstractions, rate limiting/per-caller lockout, AMD outbound logic (quiet hours, retries, SMS fallback), MCP lab-tools stub (`/mcp/tools`, `/mcp/call`).
- Docs: `ARCHITECTURE.md` (Mermaid), `PROMPTS.md` (script versioning), `PRIVACY_AND_THREATS.md` (privacy + STRIDE). Built with privacy practices in mind — not claimed HIPAA compliant.

## Project status and maintenance

LabLink Voice is an actively maintained, emerging open-source project. It is not yet widely adopted and it is not a substitute for a laboratory information system, clinical advice, or a production deployment review. The public demo uses synthetic data. Live Twilio phone proof and pilot feedback from a real laboratory remain roadmap items.

Primary maintainer: **Akwayi Mpah** ([@akwayi20](https://github.com/akwayi20)), working in English and French from Cameroon. Maintenance covers the deterministic safety core, privacy controls, tests and evals, documentation, releases, and deployment.

- Bugs and feature requests: [GitHub Issues](https://github.com/akwayi20/lablink-voice/issues)
- Contribution guide: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Security reports: [`SECURITY.md`](SECURITY.md). Do not post patient data, secrets, or vulnerability details in a public issue.
- Support boundaries: [`SUPPORT.md`](SUPPORT.md)
- Release history: [`CHANGELOG.md`](CHANGELOG.md)
- Roadmap: [`ROADMAP.md`](ROADMAP.md)

Built by Akwayi Mpah (Medical Laboratory Sciences, Cameroon) — domain-built, not demo-built. The project is also entered in the Twilio Voice AI Hackathon, Track 1.

## Contact
GitHub: [@akwayi20](https://github.com/akwayi20) · Discord: akwayi20

## Judging criteria map (Twilio guidance, added 2026-12-14)
| Criterion | What judges look for | LabLink evidence today (honest state) | Remaining live proof |
|---|---|---|---|
| Technological Implementation | Required Twilio products; real-time speech, interruptions, latency; AI model integration | Conversation Relay-ready WebSocket server (setup/prompt/dtmf/interrupt/error), signature validation, DTMF, deterministic dialogue core + safety guardrails in code; 82 unit tests, 12 evals, local 20-call load test; latency metrics vs 1.5s target in `/dashboard` | Live Twilio number + Conversation Relay call (account upgrade/$25 credit pending — trials unavailable in Cameroon); measured live latency/barge-in; any LLM layer kept behind deterministic safety core |
| Design | Natural caller experience: clear turn-taking, fitting voice, graceful error handling | AI disclosure first sentence; EN/FR/Pidgin auto-detect; spoken-code + DTMF entry; 3-attempt lockout → human; empathetic refusal + warm handoff; error/empty states in core tests | Live voice selection per language and turn-taking tuning on real calls; caller testing with EN/FR/Pidgin speakers |
| Potential Impact | Real problem, specific audience, call-back value | Cameroon/Francophone labs: result-ready status without travel, booking, test prep, opening hours; never speaks values/diagnoses | Pilot feedback from a real lab; call-volume/time-saved metrics (not yet collected — do not claim) |
| Innovation/Idea | Beyond a standard support bot | Safety-by-code refusal to do medicine; bilingual + Pidgin lab logistics; reference-code gate; warm handoff with summary; MCP lab-tools stub | Live end-to-end demonstration of the safety moment + handoff |
| Presentation | Video of live end-to-end call; clear agent, audience, Twilio role | `DEMO_SCRIPT.md` (<3min, live call first 15s); Devpost draft | Record live-call video once number is provisioned; judge-callable number on Devpost |

## Credit-saving plan (Twilio guidance, 2026-12-14)
- **Develop locally + tunnel:** run `python3 server.py` locally and expose with a tunnel such as ngrok, so Twilio credit is spent only on voice minutes during actual calls — not on hosting iteration. (Not yet done live; planned once account upgrade/credit lands.)
- **Browser testing first:** test with the Twilio Voice JavaScript SDK in the browser — cheaper than phone calls: https://www.twilio.com/en-us/blog/developers/tutorials/product/voice-ai-conversationrelay-twilio-voice-sdk (not yet run; planned before PSTN judge-number testing).
- **Text-first:** test logic and prompts in text before placing calls — `/simulate` endpoint, 82 unit tests, 12 evals already do this locally at $0.
- **Smaller model while iterating:** if/when an LLM layer is added behind the deterministic core, iterate on a smaller/cheaper model and reserve larger models for final evaluation.
- **Costs not covered:** LLM and speech-provider costs are **not** covered by Twilio credit. Set spending limits/alerts with those providers before any live test; no spending without explicit approval of exact price.

## v2.4 — Client booking + privacy + Google Calendar

Booking form on `/test`: name, phone (dial code prefilled from country),
test picker (100 catalog tests), date/time, lab or home collection,
explicit consent (EN/FR). Personal details encrypted at rest
(`LABLINK_PII_KEY`); without a key, demo mode: memory only, 24h expiry,
"do not enter real patient details" banner. Masked admin list, delete-my-
booking by reference + verification code, retention auto-purge, audit log
without PII. Every booking returns a reference, confirmation/reminder
message templates, .ics download and Add-to-Google-Calendar link with no
patient PII; automatic Google Calendar event creation when the lab
configures it. See `PRIVACY.md` and `GOOGLE-CALENDAR.md`.
API: `POST /api/bookings`, `POST /api/bookings/delete`,
`GET /api/bookings/<ref>.ics`, `GET /api/bookings` (admin key, masked),
`GET /api/booking-config`.
