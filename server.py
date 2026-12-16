"""LabLink Voice v2 server — stdlib only, zero dependencies.

Endpoints:
  GET  /health     liveness + version
  POST /voice      Twilio voice webhook -> TwiML <Connect><ConversationRelay>
  POST /handoff    <Connect action> callback -> <Dial> human or safe close
  POST /simulate   JSON {session_id, text} -> {reply, action} (demo/tests, no Twilio)
  WS   /relay      Conversation Relay protocol: setup/prompt/dtmf/interrupt/error
                   -> text tokens / end (handoffData)

Env (never hardcode secrets): PORT, PUBLIC_HOST (host for wss URL),
TWILIO_AUTH_TOKEN (enables X-Twilio-Signature validation), LAB_HUMAN_NUMBER,
LABLINK_LANG (en-US|fr-FR), TTS_VOICE, WELCOME_GREETING.
"""
from __future__ import annotations
import base64, hashlib, hmac, json, os, struct, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from xml.sax.saxutils import escape, quoteattr
from lablink_core import Session, S

VERSION = "2.1.0"
from lablink_platform import (METRICS, IdempotencyStore, InMemorySessionStore,
    RateLimiter, messaging_payload, redact, render_template)
import time as _time
STORE = InMemorySessionStore(lambda: Session(require_otp=os.getenv("LABLINK_REQUIRE_OTP")=="1"))
IDEMPOTENCY = IdempotencyStore()
RATE = RateLimiter(limit=int(os.getenv("LABLINK_RATE_LIMIT","60")))
def get_session(sid: str) -> Session: return STORE.get(sid)

def twiml_voice(host: str) -> str:
    lang = os.getenv("LABLINK_LANG", "en-US")
    greeting = os.getenv("WELCOME_GREETING", S["fr" if lang.startswith("fr") else "en"]["greeting"])
    provider = os.getenv("TTS_PROVIDER", "Amazon")
    voice_en = os.getenv("TTS_VOICE_EN", os.getenv("TTS_VOICE", "Joanna-Neural"))
    voice_fr = os.getenv("TTS_VOICE_FR", "Lea-Neural")
    stt = os.getenv("STT_PROVIDER", "Deepgram")
    return ('<?xml version="1.0" encoding="UTF-8"?><Response>'
            f'<Connect action="https://{host}/handoff">'
            f'<ConversationRelay url="wss://{host}/relay" welcomeGreeting={quoteattr(greeting)} '
            f'language="{lang}" ttsProvider={quoteattr(provider)} transcriptionProvider={quoteattr(stt)} '
            f'dtmfDetection="true" interruptible="any" '
            f'hints="LabLink, results, booking, preparation, résultats, réservation, préparation">'
            f'<Language code="en-US" ttsProvider={quoteattr(provider)} voice={quoteattr(voice_en)} transcriptionProvider={quoteattr(stt)}/>'
            f'<Language code="fr-FR" ttsProvider={quoteattr(provider)} voice={quoteattr(voice_fr)} transcriptionProvider={quoteattr(stt)}/>'
            '</ConversationRelay></Connect></Response>')

def twiml_handoff(params: dict) -> str:
    """After Relay ends: dial human if handoff requested and number configured."""
    data = {}
    try: data = json.loads(params.get("HandoffData", ["{}"])[0] or "{}")
    except Exception: pass
    human = os.getenv("LAB_HUMAN_NUMBER", "")
    if data.get("action") == "handoff" and human:
        return ('<?xml version="1.0" encoding="UTF-8"?><Response>'
                f'<Dial timeout="30">{escape(human)}</Dial>'
                '<Say>The team could not answer. Please call back during opening hours, '
                'or seek urgent care if you feel unwell.</Say></Response>')
    return ('<?xml version="1.0" encoding="UTF-8"?><Response>'
            '<Say>Thank you for calling LabLink. Goodbye.</Say><Hangup/></Response>')

def valid_twilio_signature(url: str, params: dict, signature: str) -> bool:
    token = os.getenv("TWILIO_AUTH_TOKEN", "")
    if not token: return True  # local/demo mode; set token in production
    data = url + "".join(k + v[0] for k, v in sorted(params.items()))
    expected = base64.b64encode(hmac.new(token.encode(), data.encode(), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(expected, signature or "")

def relay_reply(session: Session, msg: dict) -> list[dict]:
    """Pure protocol handler — unit-testable without sockets."""
    kind = msg.get("type")
    if kind == "setup":
        cp = msg.get("customParameters") or {}
        if str(cp.get("language", "")).startswith("fr"): session.lang = "fr"
        session.state = "menu"  # greeting already spoken via welcomeGreeting
        return []
    if kind == "interrupt":
        return []  # Twilio stopped TTS; wait for next prompt, drop stale turn
    if kind == "error":
        return [{"type": "text", "token": S[session.lang]["handoff"], "last": True},
                {"type": "end", "handoffData": json.dumps({"action": "handoff", "reason": "relay_error"})}]
    if kind == "dtmf":
        text = msg.get("digit", "")
        # accumulate keypad code digits in awaiting_code state
        buf = getattr(session, "_dtmf", "") + text
        session._dtmf = buf  # type: ignore[attr-defined]
        if session.state == "awaiting_code" and len(buf) < 6:
            return []
        session._dtmf = ""  # type: ignore[attr-defined]
        text = buf
    elif kind == "prompt":
        if msg.get("last") is False: return []  # partial transcript
        text = msg.get("voicePrompt", "")
        if str(msg.get("lang", "")).startswith("fr") and session.lang != "fr":
            session.lang = "fr"
    else:
        return []
    prev_lang = session.lang
    t0=_time.time(); reply, action = session.handle(text)
    METRICS.record("turn", latency_ms=(_time.time()-t0)*1000, lang=session.lang, outcome=action)
    bcp = "fr-FR" if session.lang == "fr" else "en-US"
    out = []
    if session.lang != prev_lang and session.lang in ("en", "fr"):
        out.append({"type": "language", "ttsLanguage": bcp, "transcriptionLanguage": bcp})
    out.append({"type": "text", "token": reply, "last": True, "lang": bcp})
    if action == "otp_challenge":  # Verify start (fake locally, Twilio when configured)
        from lablink_platform import get_verify
        try: get_verify().start("")
        except Exception as e: METRICS.record("verify", error=str(e))
    if action in ("handoff", "end"):
        summary = render_template("handoff_summary", session.lang, **{"lang": session.lang,
                    "reason": getattr(session,"handoff_reason","") or action, "state": session.state})
        out.append({"type": "end", "handoffData": json.dumps(
            {"action": action, "warm_handoff_sms": summary})})
    return out

# --- Minimal RFC6455 WebSocket (text frames, ping/pong/close) ---
def ws_accept_key(key: str) -> str:
    return base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()

def _recv_exact(conn, n: int) -> bytes | None:
    buf = b""
    while len(buf) < n:
        chunk = conn.recv(n - len(buf))
        if not chunk: return None
        buf += chunk
    return buf

def ws_recv(conn) -> tuple[int, bytes] | None:
    payload_all, opcode_all = b"", None
    while True:
        hdr = _recv_exact(conn, 2)
        if hdr is None: return None
        fin, opcode, b2 = hdr[0] & 0x80, hdr[0] & 0x0F, hdr[1]
        masked, length = b2 & 0x80, b2 & 0x7F
        if length == 126:
            ext = _recv_exact(conn, 2)
            if ext is None: return None
            length = struct.unpack(">H", ext)[0]
        elif length == 127:
            ext = _recv_exact(conn, 8)
            if ext is None: return None
            length = struct.unpack(">Q", ext)[0]
        if length > 1_000_000: return None
        mask = _recv_exact(conn, 4) if masked else b"\0\0\0\0"
        if mask is None: return None
        payload = _recv_exact(conn, length) if length else b""
        if payload is None: return None
        if masked: payload = bytes(c ^ mask[i % 4] for i, c in enumerate(payload))
        if opcode in (8, 9, 10): return opcode, payload
        if opcode_all is None: opcode_all = opcode
        payload_all += payload
        if fin: return opcode_all, payload_all

def ws_send(conn, payload: bytes, opcode: int = 1):
    n = len(payload)
    hdr = bytes([0x80 | opcode]) + (bytes([n]) if n < 126 else
          b"\x7e" + struct.pack(">H", n) if n < 65536 else b"\x7f" + struct.pack(">Q", n))
    conn.sendall(hdr + payload)

MCP_TOOLS = [
 {"name":"lab_result_status","description":"Status only (ready/pending/in_lab), never values. Requires reference code + verified session.","inputSchema":{"type":"object","properties":{"reference_code":{"type":"string"}},"required":["reference_code"]}},
 {"name":"lab_booking_create","description":"Create sample-collection booking.","inputSchema":{"type":"object","properties":{"test":{"type":"string"},"day":{"type":"string"}},"required":["test","day"]}},
 {"name":"lab_preparation","description":"Preparation instructions per test type.","inputSchema":{"type":"object","properties":{"test":{"type":"string"}},"required":["test"]}},
]
def mcp_call(tool: str, args: dict) -> dict:
    """MCP-style lab tools stub over the same safety core. No values, ever."""
    sess = Session()
    if tool == "lab_result_status":
        sess.handle("results"); reply, action = sess.handle(str(args.get("reference_code","")))
        return {"tool": tool, "status_reply": reply, "action": action}
    if tool == "lab_booking_create":
        reply, action = sess.handle(f"book {args.get('test','')} {args.get('day','')}")
        return {"tool": tool, "reply": reply, "booking": sess.booking, "action": action}
    if tool == "lab_preparation":
        reply, action = sess.handle(f"prepare for {args.get('test','')} test")
        return {"tool": tool, "reply": reply, "action": action}
    return {"error": f"unknown tool {redact(tool)}", "tools": [t["name"] for t in MCP_TOOLS]}

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _send(self, code, body: bytes, ctype="application/json"):
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/dashboard",) and os.getenv("LABLINK_DEMO_KEY") and self.headers.get("X-Demo-Key") != os.getenv("LABLINK_DEMO_KEY"):
            self._send(403, b'{"error":"forbidden"}')
        elif path == "/dashboard":
            self._send(200, json.dumps(METRICS.dashboard()).encode())
        elif path == "/mcp/tools":
            self._send(200, json.dumps({"tools": MCP_TOOLS}).encode())
        elif path == "/health":
            self._send(200, json.dumps({"status": "ok", "service": "lablink-voice", "version": VERSION}).encode())
        elif path == "/relay" and self.headers.get("Upgrade", "").lower() == "websocket":
            self._relay()
        else:
            self._send(404, b'{"error":"not found"}')
    def do_POST(self):
        path = urlparse(self.path).path
        body = self.rfile.read(int(self.headers.get("Content-Length", 0) or 0))
        if path in ("/webhooks/sms", "/webhooks/whatsapp"):
            params = parse_qs(body.decode(errors="ignore"))
            sid = params.get("MessageSid", [""])[0]
            if IDEMPOTENCY.seen(sid):
                self._send(200, b'<?xml version="1.0"?><Response/>', "text/xml"); return
            chan = "whatsapp" if "whatsapp" in path else "sms"
            text = params.get("Body", [""])[0]
            sess = get_session(params.get("From", ["anon"])[0])
            reply, action = sess.handle(text)
            METRICS.record("turn", lang=sess.lang, outcome=action)
            self._send(200, (f'<?xml version="1.0" encoding="UTF-8"?><Response>'
                             f'<Message>{escape(reply)}</Message></Response>').encode(), "text/xml")
            return
        if path == "/mcp/call":
            try: data = json.loads(body or b"{}")
            except Exception: data = {}
            self._send(200, json.dumps(mcp_call(data.get("tool",""), data.get("arguments") or {})).encode())
            return
        if path == "/simulate":
            if os.getenv("LABLINK_DEMO_KEY") and self.headers.get("X-Demo-Key") != os.getenv("LABLINK_DEMO_KEY"):
                self._send(403, b'{"error":"forbidden"}'); return
            if not RATE.allow(self.headers.get("X-Caller-Id","simulate")):
                self._send(429, b'{"error":"rate limited"}'); return
            try: data = json.loads(body or b"{}")
            except Exception: data = {}
            s = get_session(str(data.get("session_id", "demo")))
            t0=_time.time(); reply, action = s.handle(str(data.get("text", "")))
            METRICS.record("turn", latency_ms=(_time.time()-t0)*1000, lang=s.lang, outcome=action)
            self._send(200, json.dumps({"reply": reply, "action": action, "lang": s.lang,
                                        "state": s.state, "booking": s.booking}).encode())
            return
        params = parse_qs(body.decode(errors="ignore"))
        host = os.getenv("PUBLIC_HOST") or self.headers.get("Host", "localhost")
        url = f"https://{host}{path}"
        if not valid_twilio_signature(url, params, self.headers.get("X-Twilio-Signature", "")):
            self._send(403, b'{"error":"bad signature"}'); return
        if IDEMPOTENCY.seen(path + ":" + params.get("CallSid",[""])[0] + ":" + params.get("HandoffData",[""])[0]) and path == "/handoff":
            self._send(200, twiml_handoff(params).encode(), "text/xml"); return
        if path == "/voice":
            self._send(200, twiml_voice(host).encode(), "text/xml")
        elif path == "/handoff":
            self._send(200, twiml_handoff(params).encode(), "text/xml")
        else:
            self._send(404, b'{"error":"not found"}')
    def _relay(self):
        key = self.headers.get("Sec-WebSocket-Key", "")
        self.send_response(101); self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade"); self.send_header("Sec-WebSocket-Accept", ws_accept_key(key))
        self.end_headers()
        session = Session(require_otp=os.getenv("LABLINK_REQUIRE_OTP")=="1")
        self.connection.settimeout(300)
        try:
            while True:
                frame = ws_recv(self.connection)
                if frame is None: break
                opcode, payload = frame
                if opcode == 8: break
                if opcode == 9: ws_send(self.connection, payload, 10); continue
                if opcode != 1: continue
                try: msg = json.loads(payload.decode())
                except Exception: continue
                if msg.get("type") == "setup" and msg.get("callSid"):
                    session = get_session(msg["callSid"])
                for out in relay_reply(session, msg):
                    ws_send(self.connection, json.dumps(out).encode())
        except (ConnectionError, OSError):
            pass

def main():
    port = int(os.getenv("PORT", "8080"))
    print(f"LabLink Voice v{VERSION} listening on :{port}  (/health /voice /relay /simulate)")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()

if __name__ == "__main__":
    main()
