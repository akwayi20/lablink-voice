"""LabLink booking + privacy layer v2.4 — stdlib only, privacy-first.

Collects ONLY: full name, phone, test, date/time, lab address OR home
collection address (home only), optional email. Explicit consent required.
No diagnosis, no result values ever in booking or calendar.

Protection:
- PII encrypted at rest with authenticated encryption (HMAC-SHA256 counter
  keystream + encrypt-then-MAC, Fernet-style) keyed by env LABLINK_PII_KEY.
  If the key is unset: DEMO mode — ephemeral key, bookings in memory only,
  auto-expire 24h, UI banner "demo - do not enter real patient details".
- Name/phone masked in admin views; full PII never logged.
- Admin list requires LABLINK_ADMIN_KEY (or LABLINK_DEMO_KEY) header.
- Delete-my-booking: reference + 6-digit verification code (hash stored).
- Retention auto-purge: LABLINK_RETENTION_DAYS (default 90; demo 1 day).
- Audit log records events + reference only, never PII values.
"""
from __future__ import annotations
import base64, hashlib, hmac, json, os, re, secrets, threading, time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

# ---------- authenticated encryption (stdlib, Fernet-style) ----------
def _key_material() -> tuple[bytes, bool]:
    raw = os.getenv("LABLINK_PII_KEY", "").strip()
    if raw:
        try:
            k = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
            if len(k) >= 32:
                return k[:32], False
        except Exception:
            pass
        return hashlib.sha256(raw.encode()).digest(), False
    return _EPHEMERAL_KEY, True

_EPHEMERAL_KEY = secrets.token_bytes(32)

def demo_mode() -> bool:
    return not os.getenv("LABLINK_PII_KEY", "").strip()

def encrypt_pii(plaintext: str) -> str:
    key, _ = _key_material()
    nonce = secrets.token_bytes(16)
    data = plaintext.encode()
    stream, counter = b"", 0
    while len(stream) < len(data):
        stream += hmac.new(key, b"enc" + nonce + counter.to_bytes(4, "big"),
                           hashlib.sha256).digest()
        counter += 1
    cipher = bytes(a ^ b for a, b in zip(data, stream))
    tag = hmac.new(key, b"mac" + nonce + cipher, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + tag + cipher).decode()

def decrypt_pii(token: str) -> str:
    key, _ = _key_material()
    blob = base64.urlsafe_b64decode(token.encode())
    nonce, tag, cipher = blob[:16], blob[16:48], blob[48:]
    expected = hmac.new(key, b"mac" + nonce + cipher, hashlib.sha256).digest()
    if not hmac.compare_digest(expected, tag):
        raise ValueError("ciphertext authentication failed")
    stream, counter = b"", 0
    while len(stream) < len(cipher):
        stream += hmac.new(key, b"enc" + nonce + counter.to_bytes(4, "big"),
                           hashlib.sha256).digest()
        counter += 1
    return bytes(a ^ b for a, b in zip(cipher, stream)).decode()

# ---------- masking ----------
def mask_name(name: str) -> str:
    parts = (name or "").split()
    return " ".join((p[0] + "***") if p else "" for p in parts) or "***"

def mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) <= 4:
        return "***"
    return "+" + digits[:3] + "*****" + digits[-2:]

# ---------- store ----------
class BookingStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._records: dict[str, dict] = {}
        self.audit: list[dict] = []

    def retention_days(self) -> float:
        if demo_mode():
            return 1.0  # 24h demo expiry
        try:
            return max(1.0, float(os.getenv("LABLINK_RETENTION_DAYS", "90")))
        except ValueError:
            return 90.0

    def _audit(self, event: str, ref: str):
        self.audit.append({"ts": int(time.time()), "event": event, "ref": ref})
        self.audit = self.audit[-500:]

    def purge_expired(self, now: float | None = None) -> int:
        now = now or time.time()
        cutoff = now - self.retention_days() * 86400
        with self._lock:
            dead = [r for r, rec in self._records.items() if rec["created"] < cutoff]
            for r in dead:
                del self._records[r]
                self._audit("auto_purge", r)
            return len(dead)

    def create(self, data: dict) -> dict:
        """Validate + store. Raises ValueError with a safe message."""
        self.purge_expired()
        if data.get("consent") is not True:
            raise ValueError("consent_required: explicit consent is required before saving personal details")
        name = str(data.get("full_name", "")).strip()
        if len(name) < 2 or len(name) > 120:
            raise ValueError("full_name required (2-120 characters)")
        phone = re.sub(r"[\s\-()]", "", str(data.get("phone", "")).strip())
        if not re.fullmatch(r"\+\d{7,15}", phone):
            raise ValueError("phone must be international format, e.g. +2376XXXXXXXX")
        email = str(data.get("email", "")).strip()
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("email format invalid")
        from catalog import TEST_BY_ID
        test_id = str(data.get("test_id", "")).strip()
        if test_id not in TEST_BY_ID:
            raise ValueError("test_id must be a catalog test")
        when_raw = str(data.get("datetime", "")).strip()
        try:
            when = datetime.fromisoformat(when_raw.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("datetime must be ISO format, e.g. 2026-12-20T09:00")
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        if when < datetime.now(timezone.utc) - timedelta(hours=1):
            raise ValueError("datetime must be in the future")
        location_type = str(data.get("location_type", "lab")).strip()
        if location_type not in ("lab", "home"):
            raise ValueError("location_type must be lab or home")
        address = str(data.get("address", "")).strip()[:300]
        if location_type == "home" and len(address) < 8:
            raise ValueError("home collection address required")
        lab_address = str(data.get("lab_address", "")).strip()[:300] or "LabLink laboratory"
        country = str(data.get("country", "")).strip()[:2].upper()
        # PII payload encrypted; operational fields kept minimal + non-identifying
        pii = {"full_name": name, "phone": phone, "email": email,
               "address": address if location_type == "home" else ""}
        ref = "LL-" + "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789")
                               for _ in range(6))
        code = f"{secrets.randbelow(1_000_000):06d}"
        test = TEST_BY_ID[test_id]
        rec = {
            "ref": ref, "created": time.time(),
            "pii_encrypted": encrypt_pii(json.dumps(pii)),
            "code_hash": hashlib.sha256((ref + code).encode()).hexdigest(),
            "test_id": test_id, "test_name": test["name_en"],
            "category": test["category"], "when": when.isoformat(),
            "location_type": location_type, "lab_address": lab_address,
            "country": country, "consent_ts": int(time.time()),
            "calendar_status": "not_configured",
        }
        with self._lock:
            self._records[ref] = rec
            self._audit("booking_created", ref)
        return {**self.public_view(rec), "verification_code": code,
                "confirmation_message": confirmation_message(rec),
                "reminder_message": reminder_message(rec),
                "ics_url": f"/api/bookings/{ref}.ics",
                "google_calendar_url": google_calendar_url(rec),
                "demo_mode": demo_mode()}

    def public_view(self, rec: dict) -> dict:
        """No PII: safe for confirmation screens and calendar."""
        return {"ref": rec["ref"], "test_id": rec["test_id"],
                "test_name": rec["test_name"], "category": rec["category"],
                "datetime": rec["when"], "location_type": rec["location_type"],
                "lab_address": rec["lab_address"] if rec["location_type"] == "lab" else "Home collection",
                "calendar_status": rec["calendar_status"]}

    def admin_list(self) -> list[dict]:
        self.purge_expired()
        out = []
        with self._lock:
            for rec in self._records.values():
                try:
                    pii = json.loads(decrypt_pii(rec["pii_encrypted"]))
                except Exception:
                    pii = {}
                out.append({**self.public_view(rec),
                            "client": mask_name(pii.get("full_name", "")),
                            "phone": mask_phone(pii.get("phone", "")),
                            "created": int(rec["created"])})
        return out

    def get(self, ref: str) -> dict | None:
        self.purge_expired()
        with self._lock:
            return self._records.get(ref)

    def delete(self, ref: str, code: str) -> bool:
        with self._lock:
            rec = self._records.get(ref)
            if not rec:
                return False
            expected = hashlib.sha256((ref + str(code).strip()).encode()).hexdigest()
            if not hmac.compare_digest(expected, rec["code_hash"]):
                self._audit("delete_rejected", ref)
                return False
            del self._records[ref]
            self._audit("booking_deleted", ref)
            return True

STORE = BookingStore()

# ---------- messages (minimal, no results, no diagnosis) ----------
def _when_text(rec: dict) -> str:
    return rec["when"].replace("T", " ")[:16]

def confirmation_message(rec: dict) -> str:
    place = rec["lab_address"] if rec["location_type"] == "lab" else "home collection"
    return (f"LabLink booking confirmed. Ref {rec['ref']}. "
            f"{_when_text(rec)} at {place}. Arrive 10 minutes early with your request form and ID. "
            f"To cancel/delete your details, use your reference + verification code.")

def reminder_message(rec: dict) -> str:
    place = rec["lab_address"] if rec["location_type"] == "lab" else "home collection"
    return (f"LabLink reminder: booking {rec['ref']} on {_when_text(rec)} at {place}. "
            f"Follow your test preparation instructions. Reply to reschedule.")

# ---------- calendar: .ics + Google link + API (no patient PII) ----------
def _event_times(rec: dict) -> tuple[datetime, datetime]:
    start = datetime.fromisoformat(rec["when"])
    return start, start + timedelta(minutes=30)

def _fmt(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

def calendar_title(rec: dict) -> str:
    return f"LabLink booking {rec['ref']}"

def calendar_description(rec: dict) -> str:
    # Category only — never patient name, phone, address, or specific test.
    return (f"Laboratory sample collection ({rec['category']} category). "
            f"Reference {rec['ref']}. Bring request form and ID, arrive 10 minutes early, "
            f"follow preparation instructions given by the laboratory.")

def calendar_location(rec: dict) -> str:
    return rec["lab_address"] if rec["location_type"] == "lab" else "Home collection"

def make_ics(rec: dict) -> str:
    start, end = _event_times(rec)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//LabLink Voice//Booking//EN",
             "BEGIN:VEVENT", f"UID:{rec['ref']}@lablink-voice",
             f"DTSTAMP:{_fmt(datetime.now(timezone.utc))}",
             f"DTSTART:{_fmt(start)}", f"DTEND:{_fmt(end)}",
             f"SUMMARY:{calendar_title(rec)}",
             f"LOCATION:{calendar_location(rec)}",
             f"DESCRIPTION:{calendar_description(rec)}",
             "BEGIN:VALARM", "TRIGGER:-PT2H", "ACTION:DISPLAY",
             "DESCRIPTION:LabLink booking reminder", "END:VALARM",
             "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"

def google_calendar_url(rec: dict) -> str:
    start, end = _event_times(rec)
    return ("https://calendar.google.com/calendar/render?action=TEMPLATE"
            f"&text={quote(calendar_title(rec))}"
            f"&dates={_fmt(start)}/{_fmt(end)}"
            f"&details={quote(calendar_description(rec))}"
            f"&location={quote(calendar_location(rec))}")

def google_calendar_configured() -> bool:
    return bool(os.getenv("GOOGLE_CALENDAR_ID") and
                (os.getenv("GOOGLE_CALENDAR_ACCESS_TOKEN") or
                 os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")))

def create_google_event(rec: dict) -> str:
    """Create event via Calendar API when configured. Returns status string.
    No attendees, no patient PII in the event. Never raises."""
    cal_id = os.getenv("GOOGLE_CALENDAR_ID", "")
    token = os.getenv("GOOGLE_CALENDAR_ACCESS_TOKEN", "")
    if not cal_id:
        return "not_configured"
    if not token and os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON"):
        token = _service_account_token() or ""
        if not token:
            return "service_account_token_failed"
    if not token:
        return "not_configured"
    start, end = _event_times(rec)
    body = json.dumps({
        "summary": calendar_title(rec), "location": calendar_location(rec),
        "description": calendar_description(rec),
        "start": {"dateTime": start.isoformat()}, "end": {"dateTime": end.isoformat()},
        "reminders": {"useDefault": False,
                      "overrides": [{"method": "popup", "minutes": 120}]},
    }).encode()
    try:
        import urllib.request
        req = urllib.request.Request(
            f"https://www.googleapis.com/calendar/v3/calendars/{quote(cal_id, safe='')}/events",
            data=body, method="POST",
            headers={"Authorization": f"Bearer {token}",
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return "created" if resp.status in (200, 201) else f"http_{resp.status}"
    except Exception:
        return "api_error"

def _service_account_token() -> str | None:
    """Exchange service-account JSON for an access token if google-auth is
    installed; stdlib-only deployments should use an OAuth access token or
    add google-auth. Scope: calendar.events only."""
    try:
        from google.oauth2 import service_account  # type: ignore
        from google.auth.transport.requests import Request  # type: ignore
        info = json.loads(os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "{}"))
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/calendar.events"])
        creds.refresh(Request())
        return creds.token
    except Exception:
        return None

def booking_config() -> dict:
    return {"demo_mode": demo_mode(),
            "retention_days": STORE.retention_days(),
            "google_calendar_configured": google_calendar_configured(),
            "notice": ("DEMO MODE: bookings are held in memory only and auto-expire in 24 hours. "
                       "Do not enter real patient details."
                       if demo_mode() else
                       "Personal details are encrypted, used only for this booking, "
                       "and auto-deleted after the retention period.")}
