# Privacy + STRIDE (honest wording)
LabLink is built with privacy practices in mind. It is NOT claimed HIPAA/GDPR
compliant. Data minimisation: result values are never spoken, messaged, or
logged; audit events and metrics carry intent/action/language only; PII
redaction (`lablink_platform.redact`) scrubs phone/email/reference/OTP from
logs. Identity: reference code + optional Twilio Verify OTP gate
(LABLINK_REQUIRE_OTP=1) before status release; 3-attempt lockout.
Recording: off by default; enable only with caller consent announcement.
Secrets via env only. Signature validation when TWILIO_AUTH_TOKEN is set.

## STRIDE
| Threat | Mitigation in code | Residual / production |
|---|---|---|
| Spoofing caller | code + OTP gate, lockout, rate limit | caller-ID attestation via Twilio |
| Tampering webhooks | X-Twilio-Signature, idempotency keys | rotate auth token |
| Repudiation | redacted audit events, metrics | ship logs to SIEM |
| Info disclosure | status-only, no values, redaction | LIS authZ, TLS, encryption at rest |
| DoS | rate limiter, per-caller lockout, zero-dep server | CDN/WAF, autoscale |
| Elevation / injection | injection patterns -> handoff, deterministic core, MCP tools status-only | red-team evals each release |
