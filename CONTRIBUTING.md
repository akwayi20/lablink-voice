# Contributing to LabLink Voice

Thanks for your interest. LabLink Voice is a bilingual (EN/FR, plus Cameroonian Pidgin detection) laboratory phone agent built for the Twilio Voice AI Hackathon.

## Ground rules (safety invariants — do not weaken)
- The agent must **never speak result values** and **never diagnose** or interpret results. These are deterministic code paths in `lablink_core.py`, not prompts.
- AI disclosure is the first sentence of every call.
- Result status is gated by reference code / OTP, with lockout to a human after failed attempts.
- Urgent, distress, diagnosis-seeking, or prompt-injection callers are handed to a human.

## Development
```bash
python3 server.py                              # PORT=8080 default
python3 -m unittest discover -s tests -v       # unit tests
python3 evals/run_evals.py                     # regression evals
```
Zero dependencies: Python 3.11+ standard library only. Keep it that way unless a dependency is clearly justified.

## Pull requests
- Add or update tests for any behaviour change; all tests and evals must pass.
- No secrets, credentials, real patient data, or production `.env` files in commits. Use `.env.example` placeholders.
- Use meaningful commit messages describing the change and why.
