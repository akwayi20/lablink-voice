# LabLink Voice Engineering
Twilio Programmable Voice/TwiML/webhooks/signature validation; ConversationRelay/Media Streams WebSocket; Verify OTP before result release; SMS/WhatsApp follow-ups; human transfer Dial/Conference when unsure.
Voice: <1.5s end-of-speech to first audio, barge-in, silence timeouts, turn-taking, STT/TTS fallback EN/FR Cameroon, any basic phone.
LLM safety: tool calling structured outputs, no diagnosis/advice beyond report, escalate unsure, call-simulation tests, regression evals, prompt versioning.
Health data: identity check, minimisation, encryption, audit logs, recording consent, honest wording "built with privacy practices in mind" not HIPAA compliant.
Backend: Python/FastAPI or Node/TS, WebSockets, Postgres/Supabase, Redis sessions, idempotent webhooks, Fly/Render/Railway, secrets, ngrok, latency/error/cost logging.
Submission: Devpost mapped to criteria, 3-min demo real call, architecture diagram, public repo, README <5min setup, licence, live judge number.

## Advanced
Warm handoff with SMS summary; distress/urgency detection+escalation; language auto-detect EN/FR/Cameroonian Pidgin mid-call; AMD outbound results-ready alerts, retries, quiet hours, SMS fallback; plain-language reference-range explanation with confidence threshold handoff; DTMF fallback.
MCP server lab-lookup tools; STT/TTS/LLM failover; idempotent webhooks, retry queues, graceful degradation.
Transcript eval LLM-as-judge + regression; voice prompt-injection red-team; PII redaction; STRIDE threat model; rate limiting, signature checks, per-caller lockout.
Dashboard p50/p95 latency, cost/call, resolution/escalation rate, language mix; load test 20+ concurrent calls.
