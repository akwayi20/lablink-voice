# LabLink — Google Calendar Booking (v2.4)

Every booking produces three calendar options, all **free of patient PII**
(title `LabLink booking LL-XXXXXX`, test category only, lab address or
"Home collection", no name/phone/home address, no attendees):

1. **Add to Google Calendar link** — works immediately, no setup. The client
   or lab clicks it and saves the event to their own calendar.
2. **.ics download** — `GET /api/bookings/<ref>.ics`, works with Google,
   Apple, Outlook calendars. Includes a 2-hour reminder alarm.
3. **Automatic event creation** in the laboratory's Google Calendar via the
   Calendar API — optional, configured below.

## Automatic creation setup (lab administrator)

Minimal scope only: `https://www.googleapis.com/auth/calendar.events`.

Option A — Service account (recommended for a lab):
1. Google Cloud Console → create/select a project → enable **Google Calendar API**.
2. IAM → Service Accounts → create `lablink-calendar` → create a JSON key.
3. In Google Calendar, open the laboratory calendar's settings → "Share with
   specific people" → add the service-account email with
   **"Make changes to events"** permission.
4. Copy the Calendar ID (Calendar settings → Integrate calendar).
5. Set environment secrets on the host (Render dashboard → Environment),
   never in git or chat:
   - `GOOGLE_CALENDAR_ID=<calendar id>`
   - `GOOGLE_SERVICE_ACCOUNT_JSON=<full JSON key contents>`
   - `LABLINK_PII_KEY=<32+ random bytes base64>` and `LABLINK_ADMIN_KEY=<random>`
6. Note: the stdlib-only server exchanges the service-account key only if
   `google-auth` is installed in the deployment; otherwise set
   `GOOGLE_CALENDAR_ACCESS_TOKEN` (Option B) or use the link/.ics routes.

Option B — OAuth access token (quick test):
- Obtain an access token with the `calendar.events` scope for the lab account
  and set `GOOGLE_CALENDAR_ID` + `GOOGLE_CALENDAR_ACCESS_TOKEN`.
  Tokens expire; use Option A for production.

When configured, each booking attempts event creation and reports
`calendar_status: created` in the booking response. Failure never blocks the
booking — the client still gets the reference, .ics, and Google link.

## Privacy rules (enforced in code + tests)

- Event summary/description/location never contain patient name, phone,
  email, home address, specific test name, diagnosis, or results.
- No attendees are invited by default, so no client email is exposed.
- Reminder: popup 2 hours before.
