# Devpost draft — LabLink Voice (Track 1: The Voice AI Agent)
Deadline: 25 Jan 2027, 17:00 PT (26 Jan 02:00 WAT). $30,000 pool; Track 1: $7,500 / $3,000.
Approved by Daba 2026-12-17 as submission base (v2.4 worldwide). Not submitted.
Live test: https://lablink-voice.onrender.com/test (v2.4.0)
Repo: https://github.com/akwayi20/lablink-voice
Pending, do not claim as done: Twilio $25 balance landing, account upgrade,
US +1 judge number, live Conversation Relay phone call, demo video.

**Tagline:** A worldwide voice agent for medical laboratories that does the
logistics in 12 languages — and refuses, in code, to do the medicine.

## Inspiration
I work in Medical Laboratory Sciences in Cameroon. Every day patients travel
across town just to ask if results are ready, phone lines go unanswered, and
frightened callers beg staff to interpret results by phone. Labs need an agent
that answers every call, handles status, booking and preparation, and
escalates anything clinical to a human — safely, every time.

## What it does
LabLink discloses it is AI in the first sentence. It checks result-ready
status (ready / pending / in analysis) behind a reference code spoken aloud
or entered by keypad, with a 3-attempt lockout to a human. It books sample
collection — name, phone, test, date/time, lab or home-collection address,
explicit consent — and returns a booking reference plus an .ics file and an
Add-to-Google-Calendar link that contain no patient details. It explains
preparation for 100 lab tests across 11 categories and 15 condition
preparation guides (CBC, HbA1c, HIV, hepatitis, TB, thyroid, PSA, pregnancy,
cultures, Pap, sickle cell, malaria and more). Urgent, distressed or
diagnosis-seeking callers get an empathetic refusal and a human handoff.
It never speaks result values. It never diagnoses.

Testers anywhere can try it free in the browser today:
https://lablink-voice.onrender.com/test — 249 countries and 85 speech locales
selectable, full agent replies in English, French, Spanish, Portuguese,
Arabic, Swahili, Hausa, German, Italian, Chinese, Hindi and Cameroonian
Pidgin. Demo codes: LAB123 ready, LAB456 pending, LAB789 in analysis.
Judge phone number: [fill after provisioning — one US +1 number, dialable
from Cameroon and the US].
Video: [YouTube <3min — fill after recording live call]

## How we built it
Twilio Conversation Relay (speech-to-text, text-to-speech, barge-in, DTMF)
over WebSocket to a zero-dependency Python server, deployed live on Render.
The dialogue core is deterministic and safety-first: the guardrails are code,
not prompt text a caller can jailbreak. Accent-insensitive intent matching,
spoken-code parsing ("L A B one two three", "my code is LAB123"), DTMF entry,
X-Twilio-Signature validation, and human handoff via the Connect action.
Bring-your-own-LLM, safely: an optional LLM adapter (OpenAI / Anthropic /
Gemini via env key) classifies only free text the deterministic matcher
cannot place, into a logistics intent allowlist; the model's text is never
spoken, codes and numbers are redacted, and every safety check runs before
the model is consulted. It is included and mock-tested; it is not live on
the public demo, where no provider key is configured.
Booking personal details are encrypted at rest when the lab configures its
key; the public demo runs memory-only with 24-hour auto-expiry, masked admin
views, delete-my-booking by reference plus verification code, and calendar
events with zero patient details.

Verification: 82 unit tests, 12 regression evals, and a 1000-case automated
run covering the 100-test catalog in English and French, all 12 agent
languages, result codes, booking and privacy, safety refusals and prompt
injection, all 249 countries and 85 locales — 1000/1000 after fixing two
real bugs the run found (natural spoken-code parsing, short test aliases
like TB and LH). The live synthetic booking was verified end to end:
create, calendar file with no name or phone, wrong-code delete rejected,
correct delete accepted, record gone.

AI disclosure: LabLink is an AI assistant and discloses this in its first
sentence on every call and test session. Demo data is synthetic; no real
patient data is used.

## Challenges
Twilio trials are unavailable in Cameroon, so the hackathon credit path was
essential. Designing refusal that is empathetic, not robotic. Parsing
reference codes reliably from natural speech. Adding worldwide countries,
languages and a full lab catalog without inventing unsafe medical
translations — languages without verified safety strings get a greeting plus
the English agent, clearly labelled, never garbled medical advice.

## Accomplishments and what's next
A live, worldwide, multilingual lab agent with tested safety invariants and
privacy-first booking. Next: live judge number on the approved Twilio credit,
real laboratory-system integration replacing demo codes, SMS confirmations,
and a pilot with a real lab. No pilot metrics are claimed yet.

## Judging criteria map (internal — weave into final text, do not paste table verbatim)
| Criterion | Judges look for | Our proof today | Still to prove live |
|---|---|---|---|
| Technological Implementation | Twilio products, real-time speech/interruptions/latency, AI model | Conversation Relay-ready WS server deployed on Render, interrupt/DTMF handling, signature validation, deterministic safety core, 70 tests + 12 evals + 1000-case run | Live number + Relay call, measured latency/barge-in ($25 credit pending) |
| Design | Natural turn-taking, fitting voice, graceful errors | AI disclosure first, 12 full agent languages, spoken/DTMF codes, lockout→human, empathetic refusal, browser test worldwide | Live voice/turn-taking tuning, caller testing |
| Potential Impact | Real problem, specific audience | Lab callers worldwide, starting Cameroon: status/booking/prep without travel; no values/diagnosis by phone; privacy-first booking | Pilot metrics — none claimed yet |
| Innovation/Idea | Beyond support bot | Refusal-to-do-medicine in code, 249 countries/85 locales, 100-test catalog, calendar with zero patient PII | Live safety-moment demo |
| Presentation | Live end-to-end call video, audience + Twilio role clear | Demo script ready (<3min), live browser test link | Record after provisioning; judge number |

## Remaining gates before submission
1. $25 Twilio balance lands (daily watch running) → Daba approves upgrade
   and US +1 number at $1.15/month from credit.
2. Webhook to https://lablink-voice.onrender.com/voice, live EN/FR test
   calls from Cameroon, US tester dials local.
3. Record demo, upload YouTube (<3 min).
4. Daba approves final Devpost text with number and video filled in.
