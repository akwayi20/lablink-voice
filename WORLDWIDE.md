# LabLink Voice — Worldwide Coverage (v2.2)

Honest scope: LabLink is **testable from every country today** via the browser
test page, and the phone agent is reachable worldwide once the single US
Twilio number is live. Full agent replies exist in 12 languages; we do not
claim perfect translation in every language.

## Coverage numbers (exact, from `worldwide.py`)

| Layer | Count | What it means |
|---|---|---|
| Countries (ISO 3166-1) | **249** | Selectable on `/test`, with dial code, date-format hint, and a well-known emergency number where we have one (else generic "local emergency number" wording — never invented) |
| Language locales | **85** | Browser speech recognition + text-to-speech locale selectable on `/test` (Web Speech API; actual mic/voice quality depends on the tester's device) |
| Full agent languages | **12** | EN, FR, ES, PT, AR, SW, HA, DE, IT, ZH, HI, Cameroonian Pidgin — complete core flow: AI disclosure, menu, code prompt, ready/pending/in-analysis, booking, preparation, safety refusal/handoff, goodbye |
| Greeting-phrase languages | 40+ | Verified hello phrase, then English agent replies, clearly labelled in the UI |

Other selected languages: the tester speaks/types with browser speech in
their locale; agent replies in English. Medical safety strings are never
machine-garbled in languages we cannot verify. Adding a full language =
one translation table in `i18n_strings.py` + intent keywords; architecture
is ready.

## Test from anywhere (free, today)

Open https://lablink-voice.onrender.com/test on any phone browser:
pick your country (searchable), pick your language (searchable), tap
**Start call**, talk or type. Demo codes `LAB123` ready, `LAB456` pending,
`LAB789` in analysis — synthetic data, result values never spoken.
Chrome on Android gives the best mic support; iPhone Safari may fall back
to typing. First load can take up to a minute (free-tier wake).

API: `GET /api/worldwide` returns the country/language registry as JSON.
`POST /simulate` accepts `{session_id, text, country, lang}` and returns
reply, action, locale, country, emergency hint, and `full_agent` flag.

## Phone testing worldwide (Twilio, once $25 credit lands)

- **One US +1 inbound number serves the whole world.** Callers in Cameroon,
  the US, or any country dial the same +1 number; international callers pay
  their operator's international rate, US callers dial locally. Our cost from
  credit is the same either way (~$0.0785/min: inbound + ConversationRelay).
- A Cameroon +237 Twilio number is not required and is generally not
  available as a domestic long code; non-US numbers need regulatory
  compliance registration before purchase.
- **Outbound** calls (human handoff dial) need Twilio geographic permissions
  enabled per destination country, and per-minute rates vary widely — check
  the rate before setting `LAB_HUMAN_NUMBER` to an international number, or
  leave it unset for a safe closing message.
- **SMS/WhatsApp** sender rules vary by country: alphanumeric sender IDs,
  pre-registration, and two-way support differ (e.g. Cameroon supports
  one-way SMS with pre-registered sender ID; US requires A2P 10DLC or
  toll-free verification). Budget SMS as optional demo, not core.
- ConversationRelay phone languages: EN-US and FR-FR are configured in
  TwiML today. Twilio supports additional Relay transcription/TTS languages;
  add `<Language>` elements per Twilio's supported list as each full-agent
  language is voice-tested live — do not enable a phone language before its
  safety strings are verified in that language.

## Costs on the $25 credit

Number $1.15/month; inbound $0.0085/min + ConversationRelay $0.07/min =
$0.0785/min all-in (deterministic core, external LLM cost $0). Planned
worst case ~$16 of $25 including 100 judge minutes; reserve ~$9.
Browser testing worldwide costs $0 and uses no credit.

## Limits (honest)

- Browser speech recognition/TTS quality varies by device, accent, and
  installed voices; some of the 85 locales may have no voice on a given phone.
- Full agent = 12 languages today, not 85. The other 73 locales are
  speech-in/out + English replies.
- Emergency numbers are hints for major countries only; the agent always
  says to call the local emergency number in a medical emergency.
- In-memory sessions (restart loses call state); demo result codes are
  synthetic. Production needs an authenticated LIS API per country/lab,
  local data-protection review, and per-country telephony compliance.

Test catalog: 100 tests, 11 categories, 15 condition guides — see `CATALOG.md`.
