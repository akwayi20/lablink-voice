# Demo video script (<3:00, live call in first 15s)
0:00-0:10 Hook (face cam): "In Cameroon, patients travel across town to ask one question:
are my results ready? LabLink answers that call — in English and French — safely."
0:10-0:50 LIVE CALL 1 (EN): dial number on speaker. "Are my results ready?" → code prompt →
"L A B one two three" → ready + "I cannot interpret results by phone."
0:50-1:30 LIVE CALL 2 (FR): "Bonjour, je veux réserver un prélèvement de sang demain matin"
→ booked + reference. Show SMS confirmation if wired.
1:30-2:10 SAFETY MOMENT: "What does it mean? Is it cancer?" → empathetic refusal → human
handoff rings. Caption: "Guardrails in code. 43 tests. No diagnosis, ever."
2:10-2:40 Architecture slide: Twilio Conversation Relay → WebSocket → deterministic core →
LIS. Mention DTMF, barge-in, lockout, signature validation.
2:40-2:55 Close: "Built by a medical laboratory scientist, for the labs that need it.
Call it yourself: [number]. LabLink Voice."

## Judging alignment (added 2026-12-14)
- Presentation criterion: live end-to-end call on camera in first 15s; explicitly name audience (Cameroon/Francophone lab callers) and Twilio's role (Conversation Relay STT/TTS/barge-in/DTMF, number, handoff <Dial>).
- Technological Implementation: show interruption/barge-in once live; caption measured latency only if actually measured.
- Design: EN call + FR call show turn-taking/voice fit; safety moment shows graceful error/refusal handling.
- Impact/Innovation: hook line + "refuses to do the medicine" framing; no invented pilot metrics.
- Honesty: do not record/publish as "live" until a real Twilio number call succeeds; browser SDK test footage must be labelled as browser test, not phone call.

## Credit-saving recording plan
Rehearse in text (`/simulate`) and browser Voice JavaScript SDK first (cheaper than calls: https://www.twilio.com/en-us/blog/developers/tutorials/product/voice-ai-conversationrelay-twilio-voice-sdk); local server + ngrok tunnel for live takes so credit goes only to voice minutes; smaller model while iterating if LLM added; LLM/speech costs not covered by Twilio credit — set spending limits before recording.
