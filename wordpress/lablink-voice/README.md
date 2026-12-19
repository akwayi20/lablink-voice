# LabLink Voice — WordPress plugin

WordPress front-end for LabLink Voice. The backend stays on Render
(`https://lablink-voice.onrender.com`): chat core, 100-test catalog,
249 countries / 85 speech locales / 12 full agent languages, privacy-first
booking, and the Twilio voice webhook (WebSocket ConversationRelay —
WordPress hosting cannot serve that, so calls never route through WP).

## Install

1. WordPress Admin → Plugins → Add New → Upload Plugin →
   choose `lablink-voice-wordpress.zip` → Install Now → Activate.
2. Settings → LabLink Voice: confirm API base URL
   (default `https://lablink-voice.onrender.com`), lab name/address,
   demo banner on/off.
3. Put a shortcode on any page:
   - `[lablink]` — full widget (chat test + catalog + booking tabs)
   - `[lablink_booking]` — booking + delete-my-booking only
   - `[lablink_catalog]` — searchable 100-test catalog only

Requirements: WordPress 6.0+, PHP 7.4+. No external CDN, no build step.

## How it works

Browser → WP REST proxy (`/wp-json/lablink/v1/...`, nonce-checked,
rate-limited by IP transient) → LabLink backend server-side
(`wp_remote_post`). Catalog/worldwide responses are cached 1 hour in
transients. Chat supports text always, plus Web Speech mic/TTS where the
browser supports it (Chrome Android best; iPhone Safari falls back to typing).

## Privacy

- Personal booking details (name, phone, address) are forwarded only to the
  configured LabLink backend. They are **never stored in WordPress and
  never logged by this plugin**.
- Explicit consent required; minimum fields only; no diagnosis, no result
  values collected.
- Calendar (.ics / Google Calendar link) contains no name, phone or address.
- Demo mode on the backend: memory-only, auto-expire 24h, synthetic details
  only — keep the demo banner on until the backend is configured for real
  patients (`LABLINK_PII_KEY` + `LABLINK_ADMIN_KEY` on Render).
- Delete-my-booking by reference + verification code.
- Uninstall removes plugin options/transients only (nothing else is stored).

## Notes / limits

- First chat reply may take up to ~1 minute while the free Render backend
  wakes; the widget says so.
- Full agent languages: EN FR ES PT AR SW HA DE IT ZH HI Pidgin. Other
  locales: greeting + English agent, labelled in the picker.
- Phone calls still need the Twilio number on the backend; this plugin is
  the web front-end, not a telephony replacement.

License: GPL-2.0-or-later.
