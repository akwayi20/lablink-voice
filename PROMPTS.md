# Prompt / script versioning
Safety invariants are code, not prompt text. Spoken scripts live in
`lablink_core.py:S` (en/fr/pcm). Version: scripts v2.1.0 (2026-12-13).
Change rule: bump version, add/adjust a regression eval in
`evals/regression.jsonl`, run tests+evals, note change here.
- v2.1.0: Pidgin scripts, OTP challenge, reference-range generic explanation,
  distress + prompt-injection handoff wording (reuses no_diagnosis).
- v2.0.0: EN/FR greeting with AI disclosure, status/booking/prep/handoff.
Welcome greeting override: WELCOME_GREETING env (must keep AI disclosure).
