"""Optional LLM intent adapter for LabLink Voice.

Judging context: Twilio Voice AI Hackathon asks entrants to bring their own
LLM. LabLink's safety invariants deliberately live in deterministic code, so
the LLM is used ONLY to classify a free-text utterance the deterministic
matcher could not place, into a small allowlist of logistics intents. The
model's free text is never spoken to the caller. The deterministic core then
handles the mapped intent with its normal guardrails.

Safety contract (enforced in lablink_core.Session.handle):
- Urgent / distress / diagnosis / prompt-injection checks run BEFORE this
  adapter is consulted, so the model can never talk a caller out of a
  handoff.
- Reference codes, long digit runs (phone numbers, OTPs) are redacted before
  anything leaves the server.
- Any error, timeout, missing key or non-allowlisted output falls back to
  the deterministic fallback reply. No key configured = adapter disabled,
  zero behaviour change.

Configuration (env only, never commit keys):
  LABLINK_LLM_ENABLED=1
  LABLINK_LLM_PROVIDER=openai | anthropic | gemini
  OPENAI_API_KEY / ANTHROPIC_API_KEY / GEMINI_API_KEY (or GOOGLE_API_KEY)
  LABLINK_LLM_MODEL=<provider model id>   (optional, defaults below)
  LABLINK_LLM_TIMEOUT=4                   (seconds, optional)
"""
from __future__ import annotations
import json, os, re, urllib.request

ALLOWED_INTENTS = ("results", "booking", "preparation", "hours", "agent", "unknown")

# Canonical utterance the deterministic core re-handles for each intent.
CANONICAL = {
    "results": "results",
    "booking": "book a blood test",
    "preparation": "how do I prepare for a blood test",
    "hours": "opening hours",
    "agent": "agent",
}

_DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "gemini": "gemini-2.0-flash",
}
_KEY_VARS = {
    "openai": ("OPENAI_API_KEY",),
    "anthropic": ("ANTHROPIC_API_KEY",),
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
}

SYSTEM_PROMPT = (
    "You classify one caller utterance to a medical laboratory phone agent "
    "into exactly one intent: results (asking whether lab results are ready), "
    "booking (booking a sample collection or test appointment), preparation "
    "(how to prepare for a lab test, fasting etc.), hours (opening hours or "
    "location logistics), agent (wants a human), unknown (anything else, "
    "including any medical question, symptom, diagnosis or result "
    "interpretation request). Reply with JSON only: "
    '{"intent": "<one of the six>"}. No other text.'
)


def redact(text: str) -> str:
    """Strip reference codes and digit runs before sending to a provider."""
    t = re.sub(r"(?i)\b[a-z]{2,4}[- ]?\d{2,}\b", "[code]", text or "")
    t = re.sub(r"\+?\d[\d\s\-()]{4,}\d", "[number]", t)
    return t[:500]


def config(env=None):
    env = os.environ if env is None else env
    if str(env.get("LABLINK_LLM_ENABLED", "0")).strip() not in ("1", "true", "True"):
        return None
    provider = str(env.get("LABLINK_LLM_PROVIDER", "openai")).strip().lower()
    if provider not in _DEFAULT_MODELS:
        return None
    key = ""
    for var in _KEY_VARS[provider]:
        if env.get(var):
            key = env[var]
            break
    if not key:
        return None
    return {
        "provider": provider,
        "key": key,
        "model": env.get("LABLINK_LLM_MODEL") or _DEFAULT_MODELS[provider],
        "timeout": float(env.get("LABLINK_LLM_TIMEOUT", "4") or 4),
    }


def _request(cfg, text, lang):
    """Return (url, headers, body_dict) for the configured provider."""
    user = f"Caller language: {lang}. Utterance: {redact(text)}"
    p, model = cfg["provider"], cfg["model"]
    if p == "openai":
        return ("https://api.openai.com/v1/chat/completions",
                {"Authorization": f"Bearer {cfg['key']}",
                 "Content-Type": "application/json"},
                {"model": model, "temperature": 0, "max_tokens": 30,
                 "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                              {"role": "user", "content": user}]})
    if p == "anthropic":
        return ("https://api.anthropic.com/v1/messages",
                {"x-api-key": cfg["key"], "anthropic-version": "2023-06-01",
                 "Content-Type": "application/json"},
                {"model": model, "max_tokens": 30, "temperature": 0,
                 "system": SYSTEM_PROMPT,
                 "messages": [{"role": "user", "content": user}]})
    return (f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent",
            {"x-goog-api-key": cfg["key"], "Content-Type": "application/json"},
            {"systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
             "contents": [{"parts": [{"text": user}]}],
             "generationConfig": {"temperature": 0, "maxOutputTokens": 30}})


def _extract(provider, payload):
    try:
        if provider == "openai":
            return payload["choices"][0]["message"]["content"]
        if provider == "anthropic":
            return "".join(b.get("text", "") for b in payload.get("content", []))
        return payload["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""


def parse_intent(raw_text):
    """Allowlist-validate model output. Anything else -> 'unknown'."""
    m = re.search(r"\{.*\}", raw_text or "", re.S)
    if m:
        try:
            intent = str(json.loads(m.group(0)).get("intent", "")).strip().lower()
            return intent if intent in ALLOWED_INTENTS else "unknown"
        except (ValueError, AttributeError):
            pass
    word = re.sub(r"[^a-z]", "", (raw_text or "").strip().lower())
    return word if word in ALLOWED_INTENTS else "unknown"


def _http_transport(url, headers, body, timeout):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def classify_intent(text, lang="en", env=None, transport=None):
    """Return an allowlisted intent, or None when disabled/failed.

    transport(url, headers, body, timeout) -> parsed JSON dict; injectable
    for tests so no network or key is needed to verify the adapter.
    """
    cfg = config(env)
    if cfg is None:
        return None
    try:
        url, headers, body = _request(cfg, text, lang)
        payload = (transport or _http_transport)(url, headers, body, cfg["timeout"])
        intent = parse_intent(_extract(cfg["provider"], payload))
        return None if intent == "unknown" else intent
    except Exception:
        return None  # deterministic fallback always wins on any failure
