# LabLink Voice roadmap

This roadmap records maintainer priorities. It is not a promise of dates, clinical deployment, or regulatory compliance. LabLink is an emerging project; adoption and pilot evidence are still being built.

## Now

- Keep the deterministic safety core, privacy controls, tests, and evals green in CI.
- Complete live Twilio Conversation Relay proof: real number, measured latency, interruption handling, and human handoff.
- Publish tagged maintenance releases with clear notes.
- Collect structured feedback from laboratory staff and English/French callers using synthetic scenarios.
- Improve contributor onboarding, issue templates, and security reporting.

## Next

- Add a documented laboratory information system adapter interface with synthetic fixtures.
- Add deployment hardening guidance for secrets, retention, audit logs, backups, and incident response.
- Expand accessibility and language testing with native speakers.
- Add end-to-end browser tests for booking, deletion, consent, and privacy flows.
- Publish a small pilot evaluation plan that measures call completion, handoff quality, and time saved without collecting result values.

## Later

- Multi-lab tenancy with strict data isolation.
- WhatsApp and SMS channels with the same safety invariants as voice.
- Caller-ID plus reference-code two-factor status checks.
- Independent security review before any production health-data deployment.
- Packaging for low-resource self-hosting.

## Not planned

- Diagnosis, result interpretation, or speaking result values.
- Replacing laboratory staff or a laboratory information system.
- Collecting real patient data in the public demo.
