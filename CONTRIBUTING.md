# Contributing to LabLink Voice

Thanks for your interest. LabLink Voice is a privacy-first laboratory phone agent maintained by Akwayi Mpah. Contributions in English or French are welcome.

## Safety invariants

These rules are not optional and must not be weakened:

- AI disclosure is the first sentence of every call.
- The agent must never speak result values.
- The agent must never diagnose or interpret results.
- Result status is gated by reference code or OTP, with lockout to a human after failed attempts.
- Urgent, distress, diagnosis-seeking, or prompt-injection callers are handed to a human.
- Real patient data, credentials, and production logs must never appear in code, tests, issues, screenshots, or pull requests.

Safety behaviour belongs in deterministic code and tests, not only in a model prompt.

## Development setup

LabLink uses Python 3.11 or newer and the standard library only. Keep the zero-dependency design unless a dependency is clearly justified and approved by the maintainer.

```bash
python3 server.py
python3 -m unittest discover -s tests -v
python3 evals/run_evals.py
```

The server listens on port 8080 by default. Use `.env.example` for configuration names and keep real values in environment variables only.

## Issues

Use the issue templates. Include the version or commit, language, synthetic input, expected behaviour, actual behaviour, and relevant test output. For security or privacy issues, follow `SECURITY.md` instead of opening a public issue.

## Pull requests

- Keep each pull request focused on one change.
- Add or update tests for behaviour changes.
- Run all unit tests and regression evals before requesting review.
- Update documentation and `CHANGELOG.md` when user-visible behaviour changes.
- Explain the safety and privacy impact in the pull-request template.
- Do not add secrets, real patient data, generated credentials, or production configuration.
- Use a clear commit message that states what changed and why.

The maintainer may request changes, split a pull request, or decline work that conflicts with the roadmap or safety model.

## Releases

Tagged releases use semantic versioning. A release should include updated changelog notes, passing CI, a verified public demo health check, and no claim of adoption, clinical validation, or compliance that the evidence does not support.
