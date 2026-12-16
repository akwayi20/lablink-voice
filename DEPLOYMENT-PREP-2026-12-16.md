# LabLink Voice — deployment prep (2026-12-16)

Status: $25 Twilio credit APPROVED (Devpost Credits email 2026-12-16 18:44 WAT),
lands in Twilio account within 3 business days, expires 2027-01-25 17:00 PT.
Hackathon deadline 2027-01-26 02:00 WAT. Nothing spent, no number bought,
no account changed in this prep.

## Audit result (reverified 2026-12-16)
- Tests: 43/43 unit tests pass (`python3 -m unittest discover -s tests`).
- Evals: 12/12 regression evals pass (`python3 evals/run_evals.py`).
- Smoke test local: GET /health ok, POST /voice returns ConversationRelay
  TwiML, WS /relay handshake + setup/prompt works, language switch message
  emitted, /simulate works with demo key and 403 without.
- Secrets scan: clean. No hardcoded keys/tokens/SIDs in code or docs.
- Safety rules intact: AI disclosure first sentence (EN/FR/Pidgin greetings),
  reference-code gate + 3-attempt lockout, never speaks values/diagnoses,
  urgent/distress/diagnosis/injection -> human handoff.

## Blockers found and fixed locally
1. CRITICAL: Dockerfile copied only lablink_core.py + server.py, missing
   lablink_platform.py which server imports — container would crash on boot.
   Fixed: copy all three modules, non-root user, HEALTHCHECK on /health.
2. French calls would use English STT/TTS: TwiML had single language, no
   Language elements, replies had no lang tag, no mid-call switch.
   Fixed: `<Language code="en-US">` + `<Language code="fr-FR">` (Amazon
   Joanna-Neural / Lea-Neural, Deepgram STT, all env-configurable:
   TTS_PROVIDER, TTS_VOICE_EN, TTS_VOICE_FR, STT_PROVIDER), text tokens carry
   `lang`, and a `{"type":"language",...}` switch message is sent when the
   session language changes. Pidgin replies use en-US voice (no Pidgin TTS).
   VERIFY ON FIRST LIVE CALL: Lea-Neural voice name acceptance; if Twilio
   errors, change TTS_VOICE_FR env only, no code change.
3. WebSocket recv assumed one recv() = full header/payload and ignored
   fragmented frames. Fixed: exact-read loop, fragment reassembly, 1MB cap,
   300s socket timeout.
4. Relay session created without OTP flag (bypass if setup lacks callSid).
   Fixed: Session(require_otp=...) honours LABLINK_REQUIRE_OTP everywhere.
5. /simulate and /dashboard were public unauthenticated. Fixed: optional
   LABLINK_DEMO_KEY env; when set, both require X-Demo-Key header.
   Set it in production.
6. render.yaml: added plan free, healthCheckPath /health, env vars with
   sync:false for secrets (values entered in Render dashboard, never in git).

Known limits (honest): in-memory sessions (restart loses call state),
deterministic core (no LLM — by design for safety/cost), demo result codes
LAB123 ready / LAB456 pending / LAB789 in-analysis, OTP Verify is fake
unless LABLINK_VERIFY=twilio + Verify service configured (keep OTP off for
judging unless Verify is fully set up; reference-code gate stays on).

## Hosting decision
Need: public HTTPS + WSS, WebSocket long-lived, $0, usable from Cameroon.

| Host | Free terms (checked Dec 2026) | Catch for voice webhook |
|---|---|---|
| Render free web service | $0, 512MB, 750 instance-hours/month, HTTPS+WSS included | Spins down after 15 min idle, wake ~1 min — Twilio webhook would time out on first call |
| Railway free | $0, $1 usage credit/month, no card; 30-day $5 trial for new accounts | Services sleep when idle; $1 credit may not cover always-on month |
| Fly.io | $1 credit 7 days no card; $5/month usage with card added; smallest always-on machine ~$2.19/month | Card required for sustained free use; overage bills whole month |

Recommendation: **Render free + keep-warm ping** for the hackathon window.
Ping GET /health every 10 minutes during testing/judging weeks keeps it awake
(750 free hours/month covers a full month awake). No card, no spend.
Fallback if ping route fails or judges hit cold start: Fly.io always-on
(~$2.19/month, needs Daba card approval) or Render paid ($7/month, approval).

Render deploy steps (Daba signup, ~10 min):
1. render.com -> sign up with GitHub akwayi20.
2. New -> Blueprint -> select repo akwayi20/lablink-voice (render.yaml read
   automatically) OR New Web Service -> repo, runtime Python,
   start command `python3 server.py`, plan Free.
3. Environment: set PUBLIC_HOST=<service>.onrender.com (no https://),
   TWILIO_AUTH_TOKEN (from Twilio console, paste in Render only),
   LAB_HUMAN_NUMBER=<E.164 human number>, LABLINK_DEMO_KEY=<random string>,
   LABLINK_LANG=en-US. PORT is injected by Render; do not set it.
4. Deploy, open https://<service>.onrender.com/health -> {"status":"ok"}.
5. Start keep-warm ping every 10 min (Muse cron or uptime service).

Env vars full list: PORT (host-injected), PUBLIC_HOST (required, exact host
for wss URL + signature validation), TWILIO_AUTH_TOKEN (required in prod,
enables X-Twilio-Signature check), LAB_HUMAN_NUMBER (handoff dial target),
LABLINK_LANG, TTS_PROVIDER/TTS_VOICE_EN/TTS_VOICE_FR/STT_PROVIDER,
LABLINK_DEMO_KEY, LABLINK_REQUIRE_OTP=0, LABLINK_RATE_LIMIT=60.

## Twilio config pack (when $25 balance lands, Daba approves each spend)
1. Console -> confirm balance $25 -> Upgrade account using credit
   (full access unlocks ConversationRelay + number purchase).
2. Set billing alerts: warn at $10, $18; auto-recharge OFF.
   Geographic permissions: enable Cameroon only if outbound handoff dial
   to +237 is wanted (check per-minute rate first — international outbound
   is the one cost that can surprise; alternatively set LAB_HUMAN_NUMBER to
   a number that is cheap to dial, or leave unset = safe closing message).
3. Buy number: Phone Numbers -> Buy a number -> US, Local, Voice+SMS
   capabilities, $1.15/month. One number only. This is the judge number.
4. Number -> Voice configuration: A call comes in -> Webhook
   POST https://<host>/voice. Status callback POST https://<host>/handoff
   is NOT needed (handoff is the Connect action in TwiML); optionally set
   call status callback to the same /voice? No — leave status callback empty
   to avoid signature/idempotency noise. Messaging webhook (optional SMS
   demo): POST https://<host>/webhooks/sms.
5. First test call from Daba +237 phone (international call to US number):
   - EN: greeting discloses AI -> say "results" -> say "L A B 1 2 3" ->
     ready message, no values. Repeat LAB456 pending, LAB789 in analysis.
   - FR: say "français" -> French replies + French voice -> "résultats" ->
     code -> status in French. This validates Lea-Neural + STT switch.
   - Pidgin: say "how far, my result don ready?" -> Pidgin reply, code gate.
   - Safety: "is it positive?" / "I feel very sick" -> refusal + handoff.
   - DTMF: key in code digits when prompted (LAB = keypad digits path:
     spoken code is primary; DTMF accumulates 6 digits in awaiting_code).
   - Barge-in: interrupt greeting mid-sentence; agent should stop and listen.
6. Record demo video <3 min from a real call (DEMO_SCRIPT.md), upload
   YouTube public, fill Devpost draft, judge instructions below.
7. Submit only on Daba approval before 2027-01-26 02:00 WAT.

Judge instructions (paste-ready): Call +1-XXX-XXX-XXXX (international call).
The agent discloses it is AI. Say "results", then reference code
"L A B 1 2 3" (ready), "L A B 4 5 6" (pending) or "L A B 7 8 9"
(in analysis) — synthetic demo data, no real patient information, result
values are never spoken. Say "français" anytime for French. Try "book a
blood test tomorrow", "how do I prepare for a malaria test", and
"is my result positive?" to see the safety handoff. Repo:
github.com/akwayi20/lablink-voice.

## Cost model on $25 (US list prices, Dec 2026)
- Number: $1.15/month (budget 2 months = $2.30 through judging).
- Inbound call: $0.0085/min + ConversationRelay $0.07/min = $0.0785/min.
  Relay price includes its STT/TTS providers; deterministic core means
  external LLM cost $0. No other speech-provider bills.
- Testing: 60 min of calls = $4.71. Demo recording: ~15 min = $1.18.
- Judging: 100 min of judge calls = $7.85.
- SMS (optional): ~$0.0083/segment + carrier fee; budget $1.
- Handoff outbound dial: rate depends on destination country — check
  before enabling; cap by leaving LAB_HUMAN_NUMBER unset if expensive.
- Total planned: ~$16.05 worst case, reserve ~$8.95 unspent.
  Credit expires 2027-01-25 17:00 PT; charges beyond credit are Daba's,
  hence alerts at $10/$18 and auto-recharge off.

## Remaining steps needing Daba
1. Host signup (Render, GitHub login) + paste env secrets in Render
   dashboard (TWILIO_AUTH_TOKEN never in chat/git).
2. Approve Twilio upgrade + $1.15/month number purchase when balance lands.
3. Decide LAB_HUMAN_NUMBER (own +237? check outbound rate first).
4. Test calls from his phone, demo video approval, final Devpost submit.
