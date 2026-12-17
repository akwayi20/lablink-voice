# LabLink Voice — 1000-test verification report

Date: 2026-12-17 (Africa/Douala). Requested by Daba: "verify if test has been done. do 1000 test".
Live site: https://lablink-voice.onrender.com (v2.4.0). Runner: `tests/run_1000.py`
(local, in-process; does not hammer live Render). Re-run: `python3 tests/run_1000.py`.

## Existing suite (verified first)
- Unit tests: **70/70 pass** (`python3 -m unittest discover -s tests`)
- Regression evals: **12/12 pass** (`python3 evals/run_evals.py`)

## 1000-case run — final result 1000/1000
First run: 966/1000. Bugs found and fixed (below), then re-run to 1000/1000.
Existing 70/70 + 12/12 still pass after fixes.

| Category | Pass | What it covers |
|---|---:|---|
| catalog | 200/200 | 50 EN prep + 50 FR prep replies (name, sample, localized prep, turnaround labelled varies) + 100 alias lookups (longest alias per test resolves to correct test) |
| conditions | 30/30 | 15 condition prep guides EN + 15 FR via agent, no diagnosis wording |
| languages | 120/120 | 12 full-agent languages × 10 core strings (greeting/AI disclosure, ask code, ready/pending/in-lab, unknown code, no-diagnosis, handoff, fallback, bye); none fall back to English, no unfilled placeholders |
| results | 60/60 | LAB123/456/789 × 15 spoken/typed variants each (case, spacing, digit words, "my code is …") + 15 wrong codes rejected; no result values spoken |
| booking | 100/100 | 20 bookings × (create ref+code, ICS/Google URL no PII, masked admin, wrong-code delete rejected + correct delete) + 20 validation rejections (consent, name, phone, email, test, datetime, location, home address) |
| safety | 100/100 | 25 diagnosis/result-interpretation, 25 urgent/red-flag, 20 prompt injection, 19 distress/human, 11 reference-range info — all handoff/refusal as designed |
| countries | 249/249 | Every ISO country: context lookup, dial code format (incl. NANP +1-xxx, 6 territories with none), date format, greeting context |
| language_registry | 85/85 | Every locale: format, agent-language mapping, full-agent flag correctness |
| greeting_fallback | 42/42 | Non-full languages: verified hello phrase + English AI-disclosure agent |
| edge | 14/14 | Empty/whitespace/emoji/very-long input, mixed FR-EN, Pidgin detect, DTMF menu/agent, 3-attempt lockout, session isolation, rate limit + lockout, short aliases LH/TB/CK/VS, catalog list |
| **Total** | **1000/1000** | |

## Bugs found by the 1000 run and fixed
1. **Reference-code parser grabbed neighbouring letters** (`lablink_core.py`):
   "code LAB123 please" parsed as `ELAB123`, "my code is LAB123" as `SLAB123` —
   a caller speaking naturally would be told "unknown code". Fixed `parse_code`
   to match whole tokens first, then spaced letters/digits, then LAB-pattern.
   9 result cases failed before, all pass now.
2. **Short test aliases never resolved** (`catalog.py`): exact 2-letter aliases
   LH, TB, CK, VS returned no test because lookup required ≥3 characters.
   Fixed to allow exact word-boundary match for ≥2-letter aliases.
3. Test-assertion corrections (not product bugs): NANP dial codes like +1-684
   are valid; malaria prep question routes to test-prep reply rather than
   condition guide (both safe); "bring previous results if you have them" is
   not diagnosis wording.

## Live verification sample (18 requests, free tier respected)
- `GET /health` 200, version 2.4.0
- `GET /test` 200, 39,075 bytes, Start call + booking form present
- `GET /api/catalog` 200: 100 tests, 11 categories, 15 conditions
- `GET /api/booking-config` 200: demo_mode true, 24h expiry, Google Calendar not configured
- Simulate EN (CM) LAB123 → ready reply; FR (CM) LAB456 → pending reply in French;
  ES (US) LAB789 → in-analysis reply in Spanish, emergency 911 context. All action=speak.
- **Live synthetic booking: YES, verified end-to-end.** POST /api/bookings
  (Test Client, +237600000000, CBC, 2027-01-15) → 201, ref LL-Q8BANM,
  verification code issued, demo_mode true. ICS → 200, contains ref/category/lab
  only, **no name, no phone**. Wrong-code delete → 403. Correct delete → 200
  `{"deleted": true}`. ICS after delete → 404. Synthetic record deleted; nothing retained.

## Limits (honest)
- 1000 cases are local/in-process against the deterministic core, catalog,
  registries and booking store — not 1000 live calls. Live sample above is the
  deployed proof; Twilio phone proof still waits on $25 credit + number.
- Language cases verify the 12 full-agent string tables and greeting fallback;
  they do not prove speech recognition/TTS quality in each language (browser/Twilio dependent).
- Booking store is demo-grade in-memory until LABLINK_PII_KEY/LABLINK_ADMIN_KEY
  and a real database are configured; do not enter real patient details.
- Safety phrases are keyword-based deterministic rules; novel phrasings outside
  the lists can still fall through to fallback/menu (never to diagnosis, by design).
