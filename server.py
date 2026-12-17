"""LabLink Voice v2 server — stdlib only, zero dependencies.

Endpoints:
  GET  /health     liveness + version
  GET  /test       browser test-call page (mic/type, no Twilio number needed)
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

TEST_PAGE = '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>LabLink Voice — Browser Test Call</title>\n<style>\n*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#0b2a4a;color:#10233b}\n.wrap{max-width:560px;margin:0 auto;padding:16px}\nheader{background:#fff;border-radius:16px;padding:18px;margin-bottom:12px}\nh1{margin:0;font-size:26px;color:#0b2a4a}.sub{color:#456;margin:6px 0 0}\n.badge{display:inline-block;background:#e6f4ea;color:#146c2e;border-radius:999px;padding:3px 10px;font-size:13px;font-weight:600}\n.card{background:#fff;border-radius:16px;padding:16px}\n#transcript{display:flex;flex-direction:column;gap:8px;min-height:220px;max-height:46vh;overflow-y:auto;padding:4px}\n.msg{padding:10px 12px;border-radius:14px;max-width:88%;line-height:1.4;white-space:pre-wrap}\n.agent{background:#eaf2fb;align-self:flex-start}.user{background:#0b6e4f;color:#fff;align-self:flex-end}\n.sys{background:#fff3cd;align-self:center;font-size:14px}\n.row{display:flex;gap:8px;margin-top:12px}\nbutton{border:0;border-radius:999px;padding:12px 16px;font-size:16px;cursor:pointer}\n#start{background:#0b6e4f;color:#fff;flex:1;font-weight:700}\n#mic{background:#eaf2fb;font-size:20px}\n#mic.listening{background:#c62828;color:#fff}\n.lang button{background:#eef2f7;padding:8px 14px}.lang button.on{background:#0b2a4a;color:#fff}\n.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}\n.chips button{background:#eef6ff;border:1px solid #bcd6f5;font-size:14px;padding:9px 12px}\ninput{flex:1;padding:12px;border:1px solid #cbd5e1;border-radius:999px;font-size:16px;min-width:0}\n#send{background:#0b2a4a;color:#fff}\n#status{color:#456;font-size:14px;margin-top:10px;min-height:20px}\nfooter{color:#dbeafe;font-size:13px;text-align:center;padding:14px}\n</style></head><body><div class="wrap">\n<header><h1>🧪 LabLink Voice</h1>\n<p class="sub">Browser test call — Cameroon &amp; US, no phone number needed.</p>\n<p><span class="badge">AI assistant</span> <span class="badge">Synthetic demo data only</span></p>\n<p class="sub">LabLink is an AI assistant for the laboratory. It never speaks result values or diagnoses. Demo codes: <b>LAB123</b> ready, <b>LAB456</b> pending, <b>LAB789</b> in analysis.</p>\n<div class="lang"><button id="enBtn" class="on">English</button> <button id="frBtn">Français</button></div>\n</header>\n<div class="card">\n<div id="transcript"></div>\n<div class="row"><button id="start">📞 Start call</button><button id="mic" title="Talk">🎙️</button></div>\n<div class="chips">\n<button data-send="results|LAB123">Results LAB123</button>\n<button data-send="results|LAB456">LAB456 pending</button>\n<button data-send="results|LAB789">LAB789 in analysis</button>\n<button data-send="francais" data-lang="fr">Français</button>\n<button data-send="book a blood test tomorrow morning">Book blood test</button>\n<button data-send="how do I prepare for a malaria test">Malaria test prep</button>\n<button data-send="is it positive?">Is it positive?</button>\n</div>\n<div class="row"><input id="text" placeholder="Type here if mic does not work…" autocomplete="off"><button id="send">Send</button></div>\n<div id="status">Tap Start call. First load can take up to a minute while the free server wakes.</div>\n</div>\n<footer>Test page only — not a real laboratory line. In an emergency, seek urgent care.</footer>\n</div>\n<script>\nconst sessionId = \'web-\' + Math.random().toString(36).slice(2) + Date.now().toString(36);\nlet lang = \'en-US\', started = false;\nconst T = document.getElementById(\'transcript\'), statusEl = document.getElementById(\'status\');\nfunction bubble(text, cls){ const d=document.createElement(\'div\'); d.className=\'msg \'+cls; d.textContent=text; T.appendChild(d); T.scrollTop=T.scrollHeight; }\nfunction setLang(l){ lang=l; document.getElementById(\'enBtn\').classList.toggle(\'on\',l===\'en-US\'); document.getElementById(\'frBtn\').classList.toggle(\'on\',l===\'fr-FR\'); }\ndocument.getElementById(\'enBtn\').onclick=()=>setLang(\'en-US\');\ndocument.getElementById(\'frBtn\').onclick=()=>setLang(\'fr-FR\');\nfunction speak(text, replyLang){\n  if(!(\'speechSynthesis\' in window)) return;\n  speechSynthesis.cancel();\n  const u=new SpeechSynthesisUtterance(text);\n  u.lang = replyLang===\'fr\' ? \'fr-FR\' : \'en-US\';\n  const v=speechSynthesis.getVoices().find(v=>v.lang && v.lang.toLowerCase().startsWith(u.lang.slice(0,2)));\n  if(v) u.voice=v;\n  speechSynthesis.speak(u);\n}\nasync function send(text){\n  bubble(text,\'user\'); statusEl.textContent=\'LabLink is replying…\';\n  for(let attempt=0; attempt<2; attempt++){\n    try{\n      const r=await fetch(\'/simulate\',{method:\'POST\',headers:{\'Content-Type\':\'application/json\'},body:JSON.stringify({session_id:sessionId,text:text})});\n      if(!r.ok) throw new Error(\'HTTP \'+r.status);\n      const d=await r.json();\n      bubble(d.reply,\'agent\'); speak(d.reply,d.lang);\n      if(d.lang===\'fr\') setLang(\'fr-FR\'); else if(d.lang===\'en\') setLang(\'en-US\');\n      statusEl.textContent = d.action===\'handoff\' ? \'Safety handoff triggered — on a phone call this connects you to a human.\' : \'Your turn — talk, tap a chip, or type.\';\n      return;\n    }catch(e){\n      if(attempt===0){ statusEl.textContent=\'Waking the free server, retrying…\'; await new Promise(r=>setTimeout(r,8000)); }\n      else { bubble(\'Connection problem. Please wait a minute and try again.\',\'sys\'); statusEl.textContent=\'Not connected.\'; }\n    }\n  }\n}\nasync function sendSeq(seq){ for(const t of seq.split(\'|\')) await send(t); }\ndocument.getElementById(\'start\').onclick=async()=>{\n  if(started){ bubble(\'Call already started — talk, tap a chip, or type.\',\'sys\'); return; }\n  started=true; await send(lang===\'fr-FR\' ? \'francais\' : \'hello\');\n};\ndocument.querySelectorAll(\'.chips button\').forEach(b=>b.onclick=async()=>{\n  if(b.dataset.lang===\'fr\') setLang(\'fr-FR\');\n  if(!started){ started=true; await send(\'hello\'); }\n  await sendSeq(b.dataset.send);\n});\nconst input=document.getElementById(\'text\');\nasync function sendTyped(){ const t=input.value.trim(); if(!t) return; input.value=\'\'; if(!started) started=true; await send(t); }\ndocument.getElementById(\'send\').onclick=sendTyped;\ninput.addEventListener(\'keydown\',e=>{ if(e.key===\'Enter\') sendTyped(); });\nconst SR = window.SpeechRecognition || window.webkitSpeechRecognition;\nconst mic=document.getElementById(\'mic\');\nif(!SR){ mic.disabled=true; mic.textContent=\'⌨️\'; statusEl.textContent=\'Voice input is not supported in this browser — please type, or use Chrome on Android. Tap Start call first.\'; }\nelse{\n  const rec=new SR(); rec.interimResults=false; rec.maxAlternatives=1;\n  rec.onresult=e=>{ const t=e.results[0][0].transcript; if(!started) started=true; send(t); };\n  rec.onend=()=>mic.classList.remove(\'listening\');\n  rec.onerror=e=>{ mic.classList.remove(\'listening\'); statusEl.textContent=\'Mic error (\'+e.error+\'). Allow microphone permission, or type instead.\'; };\n  mic.onclick=()=>{ rec.lang=lang; try{ rec.start(); mic.classList.add(\'listening\'); statusEl.textContent=\'Listening… speak now.\'; }catch(e){} };\n}\nif(\'speechSynthesis\' in window) speechSynthesis.getVoices();\n</script></body></html>\n'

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
        elif path == "/test":
            self._send(200, TEST_PAGE.encode(), "text/html; charset=utf-8")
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
    print(f"LabLink Voice v{VERSION} listening on :{port}  (/health /test /voice /relay /simulate)")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()

if __name__ == "__main__":
    main()
