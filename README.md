# LabLink Voice — bilingual laboratory phone agent (Twilio Voice AI Hackathon, Track 1)

**Problem.** In Cameroon and much of Francophone Africa, patients travel to the lab just to ask
"are my results ready?", phone lines go unanswered, and anxious callers ask staff to interpret
results by phone — unsafe and unscalable. LabLink answers every call in **English or French**,
does the logistics, and refuses — by design, in code — to do the medicine.

**What it does (live phone call, Twilio Conversation Relay)**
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

## Run
```bash
python3 server.py            # PORT=8080 default; GET /health
python3 -m unittest discover -s tests -v   # 43 tests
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

## Roadmap
Real LIS integration (replace `DEMO_RESULTS`), SMS confirmations via Twilio Messaging,
caller-ID + code two-factor for status, WhatsApp channel, multi-lab tenancy.
Built by Akwayi Mpah (Medical Laboratory Sciences, Cameroon) — domain-built, not demo-built.


## Contact
Discord: akwayi20
