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
from worldwide import COUNTRIES, LANGUAGES, FULL_AGENT_LANGS, country_context
import booking as booking_mod

VERSION = "2.4.0"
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

def render_test_page() -> str:
    country_opts = "".join(
        f'<option value="{c["iso2"]}">{escape(c["name"])} ({c["dial_code"] or c["iso2"]})</option>'
        for c in COUNTRIES)
    lang_opts = "".join(
        f'<option value="{l["code"]}">{escape(l["name"])}'
        f'{" — full agent" if l["full_agent"] else ""}</option>' for l in LANGUAGES)
    full = ", ".join(x.upper() for x in FULL_AGENT_LANGS)
    from catalog import TESTS as _TESTS
    test_opts = "".join(f'<option value="{t["id"]}">{escape(t["name_en"])} / {escape(t["name_fr"])}</option>'
                        for t in _TESTS)
    dial_map = json.dumps({c["iso2"]: c["dial_code"] for c in COUNTRIES})
    cfg = booking_mod.booking_config()
    demo_banner = ('<p class="sys" style="padding:10px;border-radius:12px"><b>Demo mode:</b> '
                   'bookings are held in memory only and auto-expire in 24 hours. '
                   'Do not enter real patient details. / Mode démo : ne saisissez pas de vraies données patient.</p>'
                   if cfg["demo_mode"] else
                   '<p class="sub">Personal details are encrypted and used only for this booking.</p>')
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LabLink Voice — Worldwide Browser Test Call</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#0b2a4a;color:#10233b}}
.wrap{{max-width:600px;margin:0 auto;padding:16px}}
header{{background:#fff;border-radius:16px;padding:18px;margin-bottom:12px}}
h1{{margin:0;font-size:26px;color:#0b2a4a}}.sub{{color:#456;margin:6px 0 0}}
.badge{{display:inline-block;background:#e6f4ea;color:#146c2e;border-radius:999px;padding:3px 10px;font-size:13px;font-weight:600}}
.card{{background:#fff;border-radius:16px;padding:16px}}
#transcript{{display:flex;flex-direction:column;gap:8px;min-height:200px;max-height:44vh;overflow-y:auto;padding:4px}}
.msg{{padding:10px 12px;border-radius:14px;max-width:88%;line-height:1.4;white-space:pre-wrap}}
.agent{{background:#eaf2fb;align-self:flex-start}}.user{{background:#0b6e4f;color:#fff;align-self:flex-end}}
.sys{{background:#fff3cd;align-self:center;font-size:14px}}
.row{{display:flex;gap:8px;margin-top:12px}}
button{{border:0;border-radius:999px;padding:12px 16px;font-size:16px;cursor:pointer}}
#start{{background:#0b6e4f;color:#fff;flex:1;font-weight:700}}
#mic{{background:#eaf2fb;font-size:20px}}#mic.listening{{background:#c62828;color:#fff}}
.chips{{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}}
.chips button{{background:#eef6ff;border:1px solid #bcd6f5;font-size:14px;padding:9px 12px}}
input,select{{flex:1;padding:12px;border:1px solid #cbd5e1;border-radius:12px;font-size:16px;min-width:0;width:100%}}
#send{{background:#0b2a4a;color:#fff}}
#status{{color:#456;font-size:14px;margin-top:10px;min-height:20px}}
label{{font-size:14px;font-weight:600;color:#0b2a4a;display:block;margin-top:10px}}
footer{{color:#dbeafe;font-size:13px;text-align:center;padding:14px}}
</style></head><body><div class="wrap">
<header><h1>🌍 LabLink Voice</h1>
<p class="sub">Worldwide browser test call — every country, no phone number needed.</p>
<p><span class="badge">AI assistant</span> <span class="badge">Synthetic demo data only</span>
<span class="badge">{len(COUNTRIES)} countries</span> <span class="badge">{len(LANGUAGES)} languages</span></p>
<p class="sub">LabLink is an AI assistant for the laboratory. It never speaks result values or diagnoses.
100 lab tests — ask preparation for any test (HbA1c, HIV, PSA, malaria…). Demo codes: <b>LAB123</b> ready, <b>LAB456</b> pending, <b>LAB789</b> in analysis.</p>
<p class="sub">Full agent replies: <b>{full}</b>. Other languages: speak/type in your language with
browser speech, agent replies in English — architecture ready for more, no fake translation claims.</p>
<label>Your country (search)</label>
<input id="countrySearch" placeholder="Type to filter, e.g. Cameroon, Ghana, Brazil…">
<select id="country">{country_opts}</select>
<label>Your language (search)</label>
<input id="langSearch" placeholder="Type to filter, e.g. Spanish, Arabic, Swahili…">
<select id="language">{lang_opts}</select>
</header>
<div class="card">
<div id="transcript"></div>
<div class="row"><button id="start">📞 Start call</button><button id="mic" title="Talk">🎙️</button></div>
<div class="chips">
<button data-send="results|LAB123">Results LAB123</button>
<button data-send="results|LAB456">LAB456 pending</button>
<button data-send="results|LAB789">LAB789 in analysis</button>
<button data-send="book a blood test tomorrow morning">Book blood test</button>
<button data-send="how do I prepare for a malaria test">Malaria test prep</button>
<button data-send="is it positive?">Is it positive?</button>
<button data-send="how do I prepare for HbA1c?">HbA1c prep</button>
<button data-send="HIV test preparation">HIV prep</button>
<button data-send="PSA preparation">PSA prep</button>
<button data-send="what tests do you offer?">List all tests</button>
<button data-send="diabetes tests preparation">Diabetes guide</button>
</div>
<div class="row"><input id="text" placeholder="Type here if mic does not work…" autocomplete="off"><button id="send">Send</button></div>
<div id="status">Pick country + language, tap Start call. First load can take up to a minute while the free server wakes.</div>
</div>

<div class="card" style="margin-top:12px" id="bookingCard">
<h2 style="margin:0;color:#0b2a4a">📅 Book a lab test / Réserver un examen</h2>
{demo_banner}
<p class="sub"><b>Privacy:</b> we collect only your name, phone, test, date/time and address
(home collection only). No diagnosis, no result values. Details are encrypted, never sold or
shared, auto-deleted after the retention period, and you can delete your booking anytime with
your reference + verification code. Calendar events contain no name, phone or address.</p>
<p class="sub"><b>Confidentialité :</b> nous ne collectons que nom, téléphone, examen, date/heure
et adresse (domicile uniquement). Aucun diagnostic, aucun résultat. Données chiffrées, jamais
vendues ni partagées, suppression automatique et suppression par vous à tout moment.</p>
<label>Full name / Nom complet *</label><input id="bkName" autocomplete="name" placeholder="e.g. Test Client">
<label>Phone (international) / Téléphone *</label><input id="bkPhone" autocomplete="tel" placeholder="+2376XXXXXXXX">
<label>Email (optional)</label><input id="bkEmail" autocomplete="email" placeholder="optional">
<label>Test / Examen *</label><select id="bkTest">{test_opts}</select>
<label>Date &amp; time / Date et heure *</label><input id="bkWhen" type="datetime-local">
<label>Collection place / Lieu</label>
<select id="bkPlace"><option value="lab">At the laboratory / Au laboratoire</option>
<option value="home">Home collection / Prélèvement à domicile</option></select>
<label id="bkAddrLabel">Laboratory address / Adresse du laboratoire</label>
<input id="bkAddress" placeholder="Lab address (or your home address for home collection)">
<label style="font-weight:400"><input type="checkbox" id="bkConsent" style="width:auto;flex:none">
I consent to LabLink storing these details only to manage this booking, sending a confirmation/
reminder, and auto-deleting them after the retention period. I can delete them anytime.
 / Je consens au stockage de ces données uniquement pour cette réservation.</label>
<div class="row"><button id="bkSubmit" style="background:#0b6e4f;color:#fff;flex:1;font-weight:700">Book / Réserver</button></div>
<div id="bkResult" style="margin-top:12px"></div>
<hr>
<label>Delete my booking / Supprimer ma réservation</label>
<div class="row"><input id="delRef" placeholder="Reference LL-XXXXXX"><input id="delCode" placeholder="6-digit code"></div>
<div class="row"><button id="delSubmit" style="background:#c62828;color:#fff;flex:1">Delete my details</button></div>
<div id="delResult" style="margin-top:8px"></div>
</div>
<footer>Test page only — not a real laboratory line. In an emergency, call your local emergency number.</footer>
</div>
<script>
const sessionId = 'web-' + Math.random().toString(36).slice(2) + Date.now().toString(36);
let started = false, locale = 'en-US';
const T = document.getElementById('transcript'), statusEl = document.getElementById('status');
const countrySel = document.getElementById('country'), langSel = document.getElementById('language');
countrySel.value = 'CM';
function bubble(text, cls){{ const d=document.createElement('div'); d.className='msg '+cls; d.textContent=text; T.appendChild(d); T.scrollTop=T.scrollHeight; }}
function filterSel(inputId, sel){{ const q=document.getElementById(inputId).value.toLowerCase();
  for(const o of sel.options) o.hidden = q && !o.text.toLowerCase().includes(q); }}
document.getElementById('countrySearch').oninput=()=>filterSel('countrySearch',countrySel);
document.getElementById('langSearch').oninput=()=>filterSel('langSearch',langSel);
const LOCALES = {{}};
fetch('/api/worldwide').then(r=>r.json()).then(d=>{{ for(const l of d.languages) LOCALES[l.code]=l.locale; }}).catch(()=>{{}});
function speak(text, replyLocale){{
  if(!('speechSynthesis' in window)) return;
  speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text); u.lang = replyLocale || locale;
  const v=speechSynthesis.getVoices().find(v=>v.lang && v.lang.toLowerCase().startsWith(u.lang.slice(0,2).toLowerCase()));
  if(v) u.voice=v;
  speechSynthesis.speak(u);
}}
async function send(text){{
  bubble(text,'user'); statusEl.textContent='LabLink is replying…';
  locale = LOCALES[langSel.value] || 'en-US';
  for(let attempt=0; attempt<2; attempt++){{
    try{{
      const r=await fetch('/simulate',{{method:'POST',headers:{{'Content-Type':'application/json'}},
        body:JSON.stringify({{session_id:sessionId,text:text,country:countrySel.value,lang:langSel.value}})}});
      if(!r.ok) throw new Error('HTTP '+r.status);
      const d=await r.json();
      bubble(d.reply,'agent'); speak(d.reply,d.locale);
      statusEl.textContent = d.action==='handoff' ? 'Safety handoff triggered — on a phone call this connects you to a human.'
        : 'Your turn — talk, tap a chip, or type.';
      return;
    }}catch(e){{
      if(attempt===0){{ statusEl.textContent='Waking the free server, retrying…'; await new Promise(r=>setTimeout(r,8000)); }}
      else {{ bubble('Connection problem. Please wait a minute and try again.','sys'); statusEl.textContent='Not connected.'; }}
    }}
  }}
}}
async function sendSeq(seq){{ for(const t of seq.split('|')) await send(t); }}
document.getElementById('start').onclick=async()=>{{
  if(started){{ bubble('Call already started — talk, tap a chip, or type.','sys'); return; }}
  started=true; await send('hello');
}};
document.querySelectorAll('.chips button').forEach(b=>b.onclick=async()=>{{
  if(!started){{ started=true; await send('hello'); }}
  await sendSeq(b.dataset.send);
}});
const input=document.getElementById('text');
async function sendTyped(){{ const t=input.value.trim(); if(!t) return; input.value=''; if(!started) started=true; await send(t); }}
document.getElementById('send').onclick=sendTyped;
input.addEventListener('keydown',e=>{{ if(e.key==='Enter') sendTyped(); }});
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const mic=document.getElementById('mic');
if(!SR){{ mic.disabled=true; mic.textContent='⌨️'; statusEl.textContent='Voice input is not supported in this browser — please type, or use Chrome on Android. Tap Start call first.'; }}
else{{
  const rec=new SR(); rec.interimResults=false; rec.maxAlternatives=1;
  rec.onresult=e=>{{ const t=e.results[0][0].transcript; if(!started) started=true; send(t); }};
  rec.onend=()=>mic.classList.remove('listening');
  rec.onerror=e=>{{ mic.classList.remove('listening'); statusEl.textContent='Mic error ('+e.error+'). Allow microphone permission, or type instead.'; }};
  mic.onclick=()=>{{ rec.lang = LOCALES[langSel.value] || 'en-US'; try{{ rec.start(); mic.classList.add('listening'); statusEl.textContent='Listening… speak now.'; }}catch(e){{}} }};
}}
if('speechSynthesis' in window) speechSynthesis.getVoices();
const DIAL = {dial_map};
function syncPhone(){{ const d=DIAL[countrySel.value]||''; const p=document.getElementById('bkPhone');
  if(d && (!p.value || /^[+][0-9]{{1,4}}$/.test(p.value))) p.value=d; }}
countrySel.addEventListener('change', syncPhone); syncPhone();
document.getElementById('bkPlace').onchange=e=>{{
  document.getElementById('bkAddrLabel').textContent = e.target.value==='home'
    ? 'Your home address (required) / Votre adresse (requise)'
    : 'Laboratory address / Adresse du laboratoire'; }};
document.getElementById('bkSubmit').onclick=async()=>{{
  const out=document.getElementById('bkResult');
  const payload={{full_name:document.getElementById('bkName').value.trim(),
    phone:document.getElementById('bkPhone').value.trim(),
    email:document.getElementById('bkEmail').value.trim(),
    test_id:document.getElementById('bkTest').value,
    datetime:document.getElementById('bkWhen').value,
    location_type:document.getElementById('bkPlace').value,
    address:document.getElementById('bkAddress').value.trim(),
    lab_address:document.getElementById('bkPlace').value==='lab'
      ? document.getElementById('bkAddress').value.trim() : '',
    country:countrySel.value,
    consent:document.getElementById('bkConsent').checked}};
  out.textContent='Booking…';
  try{{
    const r=await fetch('/api/bookings',{{method:'POST',headers:{{'Content-Type':'application/json'}},
      body:JSON.stringify(payload)}});
    const d=await r.json();
    if(!r.ok){{ out.textContent='⚠️ '+(d.error||('HTTP '+r.status)); return; }}
    out.innerHTML='<div class="msg agent" style="max-width:100%">✅ <b>Booked.</b> Reference <b>'
      +d.ref+'</b><br>Verification code (keep private, needed to delete): <b>'+d.verification_code
      +'</b><br>'+d.confirmation_message+'<br><br>'
      +'<a href="'+d.ics_url+'">⬇️ Download calendar file (.ics)</a> &nbsp; '
      +'<a href="'+d.google_calendar_url+'" target="_blank" rel="noopener">📅 Add to Google Calendar</a>'
      +'<br><small>Calendar event contains no name, phone or address.</small></div>';
    document.getElementById('delRef').value=d.ref;
  }}catch(e){{ out.textContent='⚠️ Connection problem, please retry.'; }}
}};
document.getElementById('delSubmit').onclick=async()=>{{
  const out=document.getElementById('delResult');
  const r=await fetch('/api/bookings/delete',{{method:'POST',headers:{{'Content-Type':'application/json'}},
    body:JSON.stringify({{ref:document.getElementById('delRef').value.trim(),
      code:document.getElementById('delCode').value.trim()}})}});
  const d=await r.json();
  out.textContent = d.deleted ? '✅ Your booking and personal details have been deleted.'
    : '⚠️ '+(d.error||'Delete failed.');
}};

</script></body></html>
"""


TEST_PAGE = render_test_page()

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
            self._send(200, render_test_page().encode(), "text/html; charset=utf-8")
        elif path == "/api/catalog":
            from catalog import TESTS as _CAT, CATEGORIES as _CATS, CONDITIONS as _CONDS
            self._send(200, json.dumps({"tests": _CAT, "categories": _CATS,
                "conditions": list(_CONDS)}).encode())
        elif path == "/api/worldwide":
            self._send(200, json.dumps({"countries": COUNTRIES, "languages": LANGUAGES,
                "full_agent_langs": list(FULL_AGENT_LANGS)}).encode())
        elif path == "/api/booking-config":
            self._send(200, json.dumps(booking_mod.booking_config()).encode())
        elif path == "/api/bookings":
            admin = os.getenv("LABLINK_ADMIN_KEY") or os.getenv("LABLINK_DEMO_KEY")
            given = self.headers.get("X-Admin-Key") or self.headers.get("X-Demo-Key")
            if not admin or given != admin:
                self._send(403, b'{"error":"forbidden: admin key required"}')
            else:
                self._send(200, json.dumps({"bookings": booking_mod.STORE.admin_list(),
                    "note": "masked view only; full PII is never listed"}).encode())
        elif path.startswith("/api/bookings/") and path.endswith(".ics"):
            ref = path[len("/api/bookings/"):-4]
            rec = booking_mod.STORE.get(ref)
            if not rec:
                self._send(404, b'{"error":"booking not found or expired"}')
            else:
                self.send_response(200)
                self.send_header("Content-Type", "text/calendar; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="lablink-{ref}.ics"')
                body = booking_mod.make_ics(rec).encode()
                self.send_header("Content-Length", str(len(body))); self.end_headers()
                self.wfile.write(body)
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
        if path == "/api/bookings":
            if not RATE.allow(self.headers.get("X-Caller-Id","booking")):
                self._send(429, b'{"error":"rate limited"}'); return
            try: data = json.loads(body or b"{}")
            except Exception: data = {}
            try:
                result = booking_mod.STORE.create(data)
            except ValueError as e:
                self._send(400, json.dumps({"error": str(e)}).encode()); return
            rec = booking_mod.STORE.get(result["ref"])
            if rec is not None:
                rec["calendar_status"] = booking_mod.create_google_event(rec)
                result["calendar_status"] = rec["calendar_status"]
            METRICS.record("booking", outcome="created")
            self._send(201, json.dumps(result).encode()); return
        if path == "/api/bookings/delete":
            try: data = json.loads(body or b"{}")
            except Exception: data = {}
            ok = booking_mod.STORE.delete(str(data.get("ref","")), str(data.get("code","")))
            self._send(200 if ok else 403, json.dumps(
                {"deleted": ok} if ok else
                {"deleted": False, "error": "reference or verification code incorrect"}).encode())
            return
        if path == "/simulate":
            if os.getenv("LABLINK_DEMO_KEY") and self.headers.get("X-Demo-Key") != os.getenv("LABLINK_DEMO_KEY"):
                self._send(403, b'{"error":"forbidden"}'); return
            if not RATE.allow(self.headers.get("X-Caller-Id","simulate")):
                self._send(429, b'{"error":"rate limited"}'); return
            try: data = json.loads(body or b"{}")
            except Exception: data = {}
            s = get_session(str(data.get("session_id", "demo")))
            s.set_locale(str(data.get("country", "")), str(data.get("lang", "")))
            t0=_time.time(); reply, action = s.handle(str(data.get("text", "")))
            METRICS.record("turn", latency_ms=(_time.time()-t0)*1000, lang=s.lang, outcome=action)
            ctx = country_context(s.country)
            self._send(200, json.dumps({"reply": reply, "action": action, "lang": s.lang,
                "locale": s.locale, "requested_lang": s.requested_lang,
                "full_agent": s.requested_lang.split("-")[0] in FULL_AGENT_LANGS,
                "country": s.country, "emergency": ctx.get("emergency", ""),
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
