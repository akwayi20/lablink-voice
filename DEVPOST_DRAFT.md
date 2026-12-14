# Devpost draft — LabLink Voice (Track 1: The Voice AI Agent)
Deadline: 25 Jan 2027, 17:00 PT (26 Jan 02:00 WAT). $30,000 pool; Track 1: $7,500 / $3,000.

**Tagline:** A bilingual EN/FR phone agent for medical laboratories that does the logistics —
and refuses, in code, to do the medicine.

## Inspiration
I work in Medical Laboratory Sciences in Cameroon. Every day patients travel across town just to
ask if results are ready, and frightened callers beg staff to interpret results by phone. Labs
need an agent that answers every call in English and French, handles status/booking/preparation,
and escalates anything clinical to a human — safely, every time.

## What it does
Call the number: LabLink discloses it is AI, then checks result-ready status behind a reference
code (spoken or keypad), books sample collections with a reference, explains test preparation
per test type, gives opening hours, and hands urgent, distressed, or diagnosis-seeking callers
to the lab team. It never speaks result values and never diagnoses.

## How we built it
Twilio Conversation Relay (STT/TTS, barge-in, DTMF) over WebSocket to a zero-dependency Python
server. The dialogue core is deterministic and safety-first: guardrails are code with 43 unit tests + 12 regression evals, not prompt text. Accent-insensitive EN/FR intent matching, spoken-code parsing
("L A B one two three"), DTMF code entry, 3-attempt lockout, redacted audit events,
X-Twilio-Signature validation, Connect-action human handoff via <Dial>.

## Challenges
Trials are unavailable in Cameroon and Conversation Relay is not on trial accounts, so the
$25 promo-code upgrade path is essential. Designing refusal that is empathetic, not robotic.
Parsing reference codes reliably from speech and keypad in two languages.

## Accomplishments / What's next
Working bilingual agent with tested safety invariants. v2.1 adds Pidgin auto-detect, Verify OTP gate, SMS/WhatsApp templates, warm-handoff summaries, metrics dashboard, MCP lab tools, red-team injection tests. Next: real LIS integration, live Verify/Messaging once upgraded, multi-lab rollout across Francophone Africa.

**Try it:** call [NUMBER — fill after provisioning]. Demo codes LAB123 / LAB456 / LAB789.
**Repo:** [public GitHub URL] · **Video:** [YouTube <3min]

## Judging criteria map (internal — weave into final text, do not paste table verbatim)
| Criterion | Judges look for | Our proof today | Still to prove live |
|---|---|---|---|
| Technological Implementation | Twilio products, real-time speech/interruptions/latency, AI model | Conversation Relay-ready WS server, interrupt/DTMF handling, signature validation, deterministic safety core, 43 tests + 12 evals + local load test, latency dashboard | Live number + Relay call, measured latency/barge-in (upgrade/$25 credit pending) |
| Design | Natural turn-taking, fitting voice, graceful errors | AI disclosure first, EN/FR/Pidgin, spoken/DTMF codes, lockout→human, empathetic refusal | Live voice/turn-taking tuning, caller testing |
| Potential Impact | Real problem, specific audience | Cameroon/Francophone lab callers: status/booking/prep without travel; no values/diagnosis by phone | Pilot metrics — none claimed yet |
| Innovation/Idea | Beyond support bot | Refusal-to-do-medicine in code, Pidgin, warm handoff summary, MCP lab tools | Live safety-moment demo |
| Presentation | Live end-to-end call video, audience + Twilio role clear | Demo script ready (<3min) | Record after provisioning; judge number |

## Credit-saving plan (internal)
Local dev + ngrok tunnel (pay only voice minutes); Voice JavaScript SDK browser testing before PSTN calls (https://www.twilio.com/en-us/blog/developers/tutorials/product/voice-ai-conversationrelay-twilio-voice-sdk); text-first via `/simulate` + tests/evals; smaller model while iterating if LLM added; LLM/speech costs NOT covered by Twilio credit — set provider spending limits first. None of ngrok/SDK/live-call testing claimed as done yet.
