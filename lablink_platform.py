"""LabLink platform layer — abstractions that run without Twilio credentials.

Live Twilio Verify/Messaging/AMD need an upgraded account + env vars; every
provider here has a deterministic fake so tests/demo never fake a live result.
"""
from __future__ import annotations
import hashlib, json, os, re, threading, time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo

# ---------- PII redaction ----------
_PATTERNS = [
 (re.compile(r"\+?\d[\d\s-]{7,}\d"), "[PHONE]"),
 (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[EMAIL]"),
 (re.compile(r"\b[A-Z]{2,4}\d{2,6}\b"), "[REF]"),
 (re.compile(r"\b\d{6}\b"), "[OTP]"),
]
def redact(text: str) -> str:
    out = text or ""
    for pat, rep in _PATTERNS: out = pat.sub(rep, out)
    return out

# ---------- Metrics: latency / cost / error / outcome ----------
@dataclass
class Metrics:
    events: deque = field(default_factory=lambda: deque(maxlen=5000))
    lock: threading.Lock = field(default_factory=threading.Lock)
    def record(self, kind, latency_ms=None, cost_usd=0.0, lang="en", outcome="", error=""):
        e = {"ts": time.time(), "kind": kind, "latency_ms": latency_ms,
             "cost_usd": cost_usd, "lang": lang, "outcome": outcome,
             "error": redact(error)[:120]}
        with self.lock: self.events.append(e)
        if os.getenv("LABLINK_LOG_JSON") == "1": print(json.dumps(e), flush=True)
        return e
    def dashboard(self) -> dict:
        with self.lock: ev = list(self.events)
        lat = sorted(e["latency_ms"] for e in ev if e["latency_ms"] is not None)
        def pct(p): return round(lat[min(len(lat)-1, int(p*len(lat)))],1) if lat else None
        calls = [e for e in ev if e["kind"] == "turn"]
        esc = sum(1 for e in calls if e["outcome"] == "handoff")
        langs = {}
        for e in calls: langs[e["lang"]] = langs.get(e["lang"], 0) + 1
        return {"turns": len(calls), "p50_latency_ms": pct(.5), "p95_latency_ms": pct(.95),
                "latency_target_ms": 1500,
                "total_cost_usd": round(sum(e["cost_usd"] for e in ev), 4),
                "cost_per_turn_usd": round(sum(e["cost_usd"] for e in ev)/len(calls),4) if calls else 0,
                "escalation_rate": round(esc/len(calls),3) if calls else 0,
                "resolution_rate": round(1-esc/len(calls),3) if calls else 0,
                "language_mix": langs,
                "errors": sum(1 for e in ev if e["error"])}
METRICS = Metrics()

# ---------- Session store abstraction ----------
class InMemorySessionStore:
    """Default. Production: swap RedisSessionStore (same interface)."""
    def __init__(self, factory): self.factory, self._d, self._l = factory, {}, threading.Lock()
    def get(self, sid):
        with self._l: return self._d.setdefault(sid or "default", self.factory())
    def delete(self, sid):
        with self._l: self._d.pop(sid, None)
    def __len__(self): return len(self._d)
class RedisSessionStore:  # stub: needs redis package + REDIS_URL in production
    def __init__(self, factory, url=None):
        self.factory, self.url = factory, url or os.getenv("REDIS_URL","")
        if not self.url: raise RuntimeError("REDIS_URL not set — use InMemorySessionStore locally")
    def get(self, sid): raise NotImplementedError("wire redis client in production deploy")

# ---------- Idempotent webhooks + rate limit / lockout ----------
class IdempotencyStore:
    def __init__(self, ttl=86400): self.ttl, self._d, self._l = ttl, {}, threading.Lock()
    def seen(self, key: str) -> bool:
        if not key: return False
        now = time.time()
        with self._l:
            self._d = {k:v for k,v in self._d.items() if now-v < self.ttl}
            if key in self._d: return True
            self._d[key] = now; return False
class RateLimiter:
    def __init__(self, limit=30, window=60, lockout_after=5, lockout_s=900):
        self.limit, self.window, self.lockout_after, self.lockout_s = limit, window, lockout_after, lockout_s
        self._hits, self._fails, self._locked, self._l = {}, {}, {}, threading.Lock()
    def allow(self, key) -> bool:
        now = time.time()
        with self._l:
            if self._locked.get(key, 0) > now: return False
            hits = [t for t in self._hits.get(key, []) if now-t < self.window]
            hits.append(now); self._hits[key] = hits
            return len(hits) <= self.limit
    def record_failure(self, key) -> bool:
        with self._l:
            self._fails[key] = self._fails.get(key, 0) + 1
            if self._fails[key] >= self.lockout_after:
                self._locked[key] = time.time() + self.lockout_s; return True
            return False
    def record_success(self, key):
        with self._l: self._fails.pop(key, None)

# ---------- Verify OTP abstraction ----------
class FakeVerify:
    """Demo/test only. Demo OTP from LABLINK_DEMO_OTP (default 123456)."""
    name = "fake-verify"
    def start(self, phone): return {"status": "pending", "channel": "sms", "provider": self.name}
    def check(self, phone, code):
        ok = bool(code) and code == os.getenv("LABLINK_DEMO_OTP", "123456")
        return {"status": "approved" if ok else "denied", "provider": self.name}
class TwilioVerify:
    """Live stub: requires TWILIO_ACCOUNT_SID/AUTH_TOKEN/VERIFY_SERVICE_SID.
    Deliberately refuses to pretend success without credentials."""
    name = "twilio-verify"
    def __init__(self):
        self.sid = os.getenv("TWILIO_VERIFY_SERVICE_SID", "")
        self.ready = bool(self.sid and os.getenv("TWILIO_ACCOUNT_SID") and os.getenv("TWILIO_AUTH_TOKEN"))
    def start(self, phone):
        if not self.ready: raise RuntimeError("Twilio Verify not configured (upgraded account + env vars required)")
        raise NotImplementedError("POST /v2/Services/{sid}/Verifications with live credentials")
    def check(self, phone, code):
        if not self.ready: raise RuntimeError("Twilio Verify not configured")
        raise NotImplementedError("POST /v2/Services/{sid}/VerificationCheck with live credentials")
def get_verify():
    return TwilioVerify() if os.getenv("LABLINK_VERIFY") == "twilio" else FakeVerify()

# ---------- SMS / WhatsApp templates (EN/FR/Pidgin) ----------
TEMPLATES = {
 "booking_confirmation": {
  "en": "LabLink: {test} collection booked {day}. Ref {ref}. Arrive 10 min early with request form + ID.",
  "fr": "LabLink : prélèvement {test} réservé {day}. Réf {ref}. Arrivez 10 min en avance avec ordonnance + pièce d'identité.",
  "pcm": "LabLink: we don book your {test} test {day}. Ref {ref}. Come 10 min early with your form + ID."},
 "results_ready": {
  "en": "LabLink: your laboratory results are ready for collection. Please bring your ID. We never send result values by message.",
  "fr": "LabLink : vos résultats sont prêts à retirer. Apportez votre pièce d'identité. Nous n'envoyons jamais les valeurs par message.",
  "pcm": "LabLink: your result don ready for collect. Bring your ID. We no dey send result value for message."},
 "handoff_summary": {  # warm handoff to lab team (no values, no diagnosis)
  "en": "LabLink handoff: caller lang={lang}, reason={reason}, state={state}. Please call back / pick up. No result values shared.",
  "fr": "LabLink transfert : langue={lang}, motif={reason}, état={state}. Merci de rappeler. Aucune valeur partagée.",
  "pcm": "LabLink handoff: lang={lang}, reason={reason}, state={state}. Abeg call back. No result value shared."},
}
def render_template(name, language="en", **kw):
    tpl = TEMPLATES[name].get(language) or TEMPLATES[name]["en"]
    return tpl.format(**kw)
def messaging_payload(channel, to, body):
    """Twilio Messaging API shape; sending needs live account + sender."""
    if channel == "whatsapp" and not to.startswith("whatsapp:"): to = "whatsapp:" + to
    return {"To": to, "Body": body, "channel": channel,
            "status": "queued_stub", "note": "send via Twilio Messaging once upgraded"}

# ---------- AMD outbound: quiet hours / retries / SMS fallback ----------
def in_quiet_hours(now: datetime | None = None, tz="Africa/Douala",
                   start=dtime(21,0), end=dtime(7,0)) -> bool:
    now = now or datetime.now(ZoneInfo(tz))
    t = now.astimezone(ZoneInfo(tz)).time()
    return t >= start or t < end
def outbound_plan(amd_result: str, attempts: int = 0, now=None) -> dict:
    """amd_result: human|machine|unknown. Pure decision logic, unit-tested."""
    if in_quiet_hours(now):
        return {"action": "sms_fallback", "reason": "quiet_hours"}
    if amd_result == "human": return {"action": "speak_alert", "reason": "human_answered"}
    if amd_result == "machine":
        return ({"action": "retry_later", "delay_min": 60*(attempts+1)} if attempts < 2
                else {"action": "sms_fallback", "reason": "machine_max_retries"})
    return {"action": "sms_fallback", "reason": "amd_unknown"}

# ---------- Provider failover (STT/TTS/LLM) ----------
class ProviderChain:
    def __init__(self, providers): self.providers = providers  # [(name, callable)]
    def run(self, *args, **kw):
        errors = []
        for name, fn in self.providers:
            try: return {"provider": name, "result": fn(*args, **kw), "failures": errors}
            except Exception as e: errors.append({"provider": name, "error": redact(str(e))[:80]})
        raise RuntimeError(f"all providers failed: {errors}")

# ---------- Retry queue (graceful degradation) ----------
class RetryQueue:
    def __init__(self, max_attempts=3): self.q, self.max_attempts = deque(), max_attempts
    def enqueue(self, job): self.q.append({"job": job, "attempts": 0})
    def drain(self, handler):
        done = failed = 0
        while self.q:
            item = self.q.popleft()
            try: handler(item["job"]); done += 1
            except Exception:
                item["attempts"] += 1
                if item["attempts"] < self.max_attempts: self.q.append(item)
                else: failed += 1
        return {"done": done, "failed": failed}
