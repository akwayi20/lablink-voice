# Security policy

LabLink Voice handles laboratory logistics, not diagnosis or result values. Security and privacy reports are welcome, especially reports that could expose personal data, bypass the reference-code or OTP gate, weaken human handoff, or make the agent speak a result value or clinical interpretation.

## Report a vulnerability

Do not open a public issue with vulnerability details, patient data, phone numbers, reference codes, credentials, or production logs.

Email **akwayi20@gmail.com** with the subject `[LabLink Security]` and include:

- the affected version or commit;
- a short description of the issue and its impact;
- reproduction steps using synthetic data only;
- any suggested fix, if you have one.

Please allow the maintainer a reasonable opportunity to investigate and fix the issue before public disclosure. This is a volunteer-maintained open-source project, so response times are best effort and no bug bounty is offered unless a separate written programme says otherwise.

## Supported versions

Security fixes are made on the `main` branch and in the latest tagged release. Older releases are not maintained separately.

## Safety invariants

Contributions and deployments must preserve these rules:

- AI disclosure is the first sentence of every call.
- The agent never speaks result values.
- The agent never diagnoses or interprets a result.
- Result status requires the configured reference-code or OTP gate.
- Urgent, distress, diagnosis-seeking, and prompt-injection cases go to a human.
- Real patient data must not be used in issues, tests, screenshots, or public demos.

See `PRIVACY.md` and `PRIVACY_AND_THREATS.md` for the current privacy model and threat analysis. LabLink is not claimed to be HIPAA or GDPR compliant; any production deployment needs its own legal, clinical-safety, and security review.
