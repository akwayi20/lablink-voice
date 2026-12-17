# LabLink Voice — Privacy & Patient Confidentiality (v2.4)

Patient privacy is a core feature, not an afterthought. LabLink is designed so
that the most sensitive information — diagnoses and result values — is **never
collected, stored, spoken, or put in a calendar event** at all.

## Data map (what we collect, and only this)

| Data | Why | Where it goes |
|---|---|---|
| Full name | Identify the booking at reception | Encrypted booking record only |
| Phone (international format) | Confirmation / reminder / reschedule | Encrypted booking record only |
| Email (optional) | Confirmation if the client prefers | Encrypted booking record only |
| Test + date/time | The appointment itself | Booking record; calendar shows **category only** |
| Lab address | Where to come | Booking + calendar location |
| Home address | **Only if home collection is chosen** | Encrypted booking record only — never in calendar |
| Consent timestamp | Proof of consent | Booking record |

Never collected: diagnosis, symptoms detail, result values, national ID,
payment card, date of birth.

## Protections

- **Explicit consent first.** No booking is saved until the client ticks the
  consent box (purpose, retention, right to delete, EN/FR plain language).
- **Encryption at rest.** Name/phone/email/home address are encrypted with
  authenticated encryption (HMAC-SHA256 keystream + encrypt-then-MAC,
  Fernet-style) keyed by the `LABLINK_PII_KEY` environment secret.
- **Demo mode by default.** If `LABLINK_PII_KEY` is unset, bookings are held
  in memory only with an ephemeral key, **auto-expire in 24 hours**, and the
  page shows: "Demo mode — do not enter real patient details."
- **Masking.** Admin views show `T*** C***` and `+237*****00` only. Full
  personal details are never written to logs; the audit log records event +
  booking reference only.
- **Access control.** The booking list requires the `LABLINK_ADMIN_KEY`
  (or `LABLINK_DEMO_KEY`) header; without a configured key it is disabled.
- **Delete my booking.** The client can delete their booking and personal
  details at any time with the booking reference + 6-digit verification code.
  Deletion is immediate and permanent.
- **Retention.** Bookings auto-purge after `LABLINK_RETENTION_DAYS`
  (default 90 days; 24 hours in demo mode).
- **Calendar privacy.** Google Calendar / .ics events are titled
  "LabLink booking LL-XXXXXX" and contain only the test **category**, time,
  and lab address (or "Home collection"). No name, no phone, no home address,
  no specific test, no attendees by default.
- **Voice privacy.** The voice agent never asks clients to speak their full
  phone number or address aloud; it directs them to the secure booking form.
- **Messages.** Confirmation/reminder SMS/WhatsApp templates contain only
  reference, date/time, and place — never results or diagnosis.

## Commitments

- Personal details are used **only** to manage the booking. Never sold,
  never shared for marketing, never used to train models.
- Subprocessors in a production deployment: Render (hosting), Twilio
  (voice/SMS/WhatsApp), Google (Calendar, only if the lab enables it).
- Practices are aligned with GDPR principles (minimisation, purpose
  limitation, storage limitation, right to erasure), Cameroon Law No.
  2010/012 on cybersecurity and cybercrime / personal-data protection
  expectations, and HIPAA-aligned safeguards (access control, audit,
  encryption, minimum-necessary). **This is aligned practice, not a
  certification** — a production lab must complete its own legal review,
  data-processing agreements, and breach-response plan.
- Breach note: if a breach is suspected, revoke `LABLINK_PII_KEY` and admin
  keys, purge bookings, and notify affected clients and the competent
  authority as local law requires.

## Production checklist for a real laboratory

1. Set `LABLINK_PII_KEY` (32+ random bytes, base64) and `LABLINK_ADMIN_KEY`
   in the host's secret store — never in git or chat.
2. Serve only over HTTPS; restrict admin access; review retention period.
3. Replace in-memory storage with an encrypted database + backups policy.
4. Sign DPAs with Render/Twilio/Google; publish a lab-specific privacy notice
   with a contact for data requests.
