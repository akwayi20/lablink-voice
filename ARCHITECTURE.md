# LabLink Voice — architecture (Twilio Voice AI Hackathon, Track 1)

Optional architecture write-up for the Devpost submission. Everything marked
*live* is deployed at https://lablink-voice.onrender.com today; the Twilio
phone number is pending the approved $25 hackathon credit (see
`SUBMISSION-CHECKLIST.md`) — no live phone call is claimed yet.

## Call flow

```mermaid
flowchart LR
  Caller[Any basic phone<br/>Cameroon / US / worldwide] -->|PSTN| Num[Twilio number<br/>pending credit]
  Num -->|POST /voice<br/>X-Twilio-Signature validated| TwiML[TwiML Connect<br/>ConversationRelay]
  TwiML <-->|WebSocket /relay<br/>setup / prompt / dtmf / interrupt| Core[Deterministic dialogue core<br/>12 agent languages]
  Core -->|only unplaced free text| LLM[Optional LLM intent adapter<br/>OpenAI / Anthropic / Gemini<br/>allowlist output, never spoken]
  Core -->|status / booking| LIS[(Lab system<br/>demo codes today)]
  Core -->|handoff + warm summary| Human[Lab team<br/>Dial via /handoff]
  Core --> Booking[Privacy-first booking<br/>encrypted PII, consent,<br/>delete-my-booking]
  Booking --> Cal[Google Calendar link / .ics<br/>zero patient details]
  Browser[Browser test /test<br/>249 countries, 85 locales] -->|POST /simulate| Core
  WP[WordPress plugin<br/>shortcodes] -->|WP REST proxy| Core
```

## How Twilio is used

- **Conversation Relay** carries the live call: Twilio does speech-to-text,
  text-to-speech, turn-taking and barge-in (`interruptible="any"`), DTMF
  detection, and language switching EN/FR mid-call. Our server speaks the
  Relay WebSocket protocol directly (`setup`, `prompt`, `dtmf`, `interrupt`,
  `error` in; `text` / `end` + `handoffData` out) — zero dependencies,
  stdlib Python including a minimal RFC 6455 WebSocket server.
- **TwiML** at `POST /voice` returns `<Connect action="/handoff">` so a
  safety handoff ends the Relay session and dials the lab team.
- **Signature validation**: `X-Twilio-Signature` is verified when
  `TWILIO_AUTH_TOKEN` is configured.
- **Messaging / Verify** abstractions are included (SMS/WhatsApp templates,
  OTP gate) with fake providers for local testing; they refuse to pretend
  to be live without real credentials.

## Where the AI model fits — and where it does not

The hackathon brief is "bring your own LLM; Twilio handles the voice."
LabLink inverts the usual risk: **safety invariants are deterministic code,
not prompt text.** Urgent, distress, diagnosis, result-interpretation and
prompt-injection checks run first, in code, in every language. Result
*values* are never spoken; status is gated by reference code with lockout.

An **optional LLM adapter** (`llm_adapter.py`, OpenAI / Anthropic / Gemini
via env key) classifies only free-text utterances the deterministic matcher
could not place, into a six-intent logistics allowlist
(results / booking / preparation / hours / agent / unknown). The model's
free text is never spoken; reference codes and phone numbers are redacted
before anything leaves the server; any error or missing key falls back to
the deterministic reply. The adapter is implemented and mock-tested
(`tests/test_llm_adapter.py`); it is **not live** on the public demo because
no provider key is configured there, and the submission claims it only as
an included, tested module.

## Privacy design

Booking collects the minimum (name, phone, test, date/time, lab or
home-collection address) behind explicit consent. Personal details are
encrypted at rest when the lab sets `LABLINK_PII_KEY`; the public demo is
memory-only with 24-hour auto-expiry and a synthetic-data banner. Admin
views are masked and key-gated, deletion is by booking reference +
verification code, and calendar events carry a generic title and test
category only — never name, phone, address or specific test. See
`PRIVACY.md` (GDPR / Cameroon Law 2010/012 / HIPAA-aligned practices,
not a certification claim).

## Worldwide layer

249 ISO countries with dial codes, 85 browser speech locales, full agent
replies in 12 languages (EN, FR, ES, PT, AR, SW, HA, DE, IT, ZH, HI,
Cameroonian Pidgin); other languages get a verified greeting plus the
English agent, labelled in the UI. A 100-test catalog (11 categories) and
15 condition preparation guides give preparation information only — never
diagnosis or interpretation. Phone voice is EN/FR Conversation Relay until
each additional language is voice-tested live. See `WORLDWIDE.md`,
`CATALOG.md`.

## Verification

82 unit tests, 12 regression evals, and a 1000-case automated run
(`TEST-REPORT-1000.md`) covering catalog EN/FR, 12 languages, result
codes, booking/privacy, safety refusals and prompt injection, all 249
countries and 85 locales — local in-process cases, not live calls. Live
sample verified on Render: `/health`, `/test`, catalog, booking-config,
simulate EN/FR/ES, synthetic booking create, calendar file with no PII,
wrong-code delete rejected, correct delete, record gone.
