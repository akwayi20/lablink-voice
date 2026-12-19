# Demo video script (<3:00, live call in first 15s)
Approved by Daba 2026-12-17 (v2.4 worldwide).
Record only after the Twilio number is live. Do not label browser footage
as a phone call. Judge number: [fill after provisioning]. Video: [YouTube link after upload]

- 0:00-0:15 LIVE CALL HOOK (no face cam, no setup): phone on speaker
  already dialing the judge number at frame one; agent answers with AI
  disclosure, caller asks "Are my results ready?" Caption: "Live call.
  LabLink answers — in 12 languages — safely." (Rules: live call working
  in the first 10-15 seconds; team story stays in the written description.)
- 0:15-0:50 LIVE CALL 1 continues (EN): "My code is L A B one two three"
  → ready, plus "I cannot interpret results by phone." Interrupt the agent
  once mid-sentence to show barge-in.
- 0:50-1:20 LIVE CALL 2 (FR): "Bonjour, comment préparer un test HbA1c ?"
  then book a blood test tomorrow morning → booking reference. Cut to the
  browser test page showing the calendar link with no patient details.
- 1:20-1:50 WORLDWIDE (browser, labelled on screen): switch country and
  language — Spanish status check LAB789, country picker, 100-test catalog.
  Caption: "249 countries · 85 speech locales · 100 lab tests."
- 1:50-2:25 SAFETY MOMENT (live call): "Is it positive? What does it mean?"
  → empathetic refusal → human handoff. Caption: "Guardrails in code.
  1000 automated tests. No diagnosis, ever."
- 2:25-2:45 Architecture: Twilio Conversation Relay → WebSocket →
  deterministic safety core → lab system. DTMF, barge-in, lockout,
  signature validation, encrypted booking details.
- 2:45-2:58 Close: "Built by a medical laboratory scientist, for the labs
  that need it. Call it yourself: [number]. LabLink Voice."

## Judging alignment
- Presentation: live end-to-end call on camera in first 15s; name audience
  (lab callers worldwide, starting Cameroon) and Twilio's role
  (Conversation Relay STT/TTS/barge-in/DTMF, number, handoff).
- Technological Implementation: show interruption/barge-in once live;
  caption measured latency only if actually measured.
- Design: EN call + FR call + Spanish browser segment show language range;
  safety moment shows graceful refusal handling.
- Impact/Innovation: hook line + "refuses to do the medicine" framing;
  privacy-first booking, calendar with zero patient details;
  no invented pilot metrics.
- Honesty: do not record/publish as "live" until a real Twilio number call
  succeeds; browser footage labelled on screen as browser test.
  AI disclosure in first sentence of every call; synthetic demo codes only
  (LAB123 ready / LAB456 pending / LAB789 in analysis).

## Credit-saving recording plan
Rehearse in text (`/simulate`) and browser test page
https://lablink-voice.onrender.com/test first; live takes only after number
provisioned so credit goes to voice minutes; LLM/speech costs not covered
by Twilio credit — set spending limits before recording.
