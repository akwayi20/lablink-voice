"""LabLink Voice v2 — deterministic, safety-first dialogue core.

Design rule: safety invariants live in code, never only in an LLM prompt.
- AI disclosure in the welcome greeting (server) and first core reply.
- Result *values* are never spoken; only ready / pending status, gated by a
  reference code, with attempt limiting.
- Diagnosis / interpretation / distress / urgent -> human handoff.
- Bilingual EN/FR, accent-insensitive, spoken-code and DTMF-code parsing.
Transport-agnostic: Conversation Relay, simulator and tests all call handle().
"""
from __future__ import annotations
import hashlib, re, unicodedata
from dataclasses import dataclass, field

def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", (text or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()

S = {
 "en": {
  "greeting": "Hello, this is LabLink, an AI assistant for the laboratory. I can check whether your results are ready, book a sample collection, or explain how to prepare for a test. Say results, booking, or preparation. Pour le français, dites français.",
  "menu": "I can help with results, booking a sample collection, or test preparation. Which would you like?",
  "ask_code": "Please say your laboratory reference code slowly, for example L A B 1 2 3, or key it in on your phone keypad.",
  "ready": "Your results are ready for collection at the laboratory, or from your doctor. I cannot interpret results by phone; your doctor will explain what they mean. Would you like anything else?",
  "pending": "Your results are not ready yet. The laboratory will message you when they are ready. Would you like anything else?",
  "in_lab": "Your sample is being analysed in the laboratory. We will message you when the results are ready. Would you like anything else?",
  "unknown_code": "I could not find that reference code. Please check it and try again, or say agent to speak with our team.",
  "too_many": "I still cannot match that code, so I will connect you to our laboratory team who can verify it safely.",
  "ask_test": "Which test do you need? For example blood test, urine test, malaria test, or pregnancy test.",
  "ask_day": "Which day would you like? For example tomorrow, Monday, or Friday morning.",
  "booked": "Booked: {test} collection, {day}. Your booking reference is {ref}. Please arrive 10 minutes early with your request form and ID. We will send an SMS confirmation. Anything else?",
  "prep_blood": "For most blood tests: fast 8 to 12 hours beforehand, plain water is allowed, take your usual medication unless your doctor said otherwise, and bring your request form and ID.",
  "prep_lipid": "For a cholesterol or lipid test: fast 9 to 12 hours, water only, no alcohol for 24 hours, and bring your request form and ID.",
  "prep_urine": "For a urine test: use the sterile container from the laboratory, collect a mid-stream sample, label it with your name and time, and bring it within one hour.",
  "prep_malaria": "For a malaria test: no fasting is needed. Come as soon as you can, especially with fever, and bring your request form and ID.",
  "prep_generic": "Preparation depends on the test. Tell me the test name, for example blood, urine, malaria, or cholesterol, and I will give exact instructions.",
  "hours": "The laboratory is open Monday to Saturday, 7 in the morning to 6 in the evening, and Sunday 8 to 12 for urgent samples.",
  "handoff": "I am connecting you to a member of our laboratory team now. Please stay on the line. If this is a medical emergency, please call your local emergency number immediately.",
  "no_diagnosis": "I understand this is worrying. I am not able to interpret results or give medical advice, and it would not be safe for me to guess. Let me connect you to our team, who can help you directly.",
  "fallback": "Sorry, I did not catch that. Say results, booking, preparation, opening hours, or agent.",
  "bye": "Thank you for calling LabLink. Take care, and get well soon.",
  "ask_otp": "For safety, a one-time code was sent to your phone. Please say or key in the 6-digit code.",
  "otp_bad": "That code did not match. Please try again, or say agent.",
  "range_info": "A reference range is the range a laboratory expects in many healthy people. It is not a diagnosis by itself; your doctor must explain your own result. I can connect you to our team.",
  "lang_switch": "English selected. How can I help: results, booking, or preparation?",
 },
 "fr": {
  "greeting": "Bonjour, ici LabLink, assistant IA du laboratoire. Je peux vérifier si vos résultats sont prêts, réserver un prélèvement, ou expliquer comment vous préparer à un examen. Dites résultats, réservation, ou préparation. For English, say English.",
  "menu": "Je peux aider pour les résultats, une réservation de prélèvement, ou la préparation à un examen. Que souhaitez-vous ?",
  "ask_code": "Veuillez dire lentement votre code de référence du laboratoire, par exemple L A B 1 2 3, ou saisissez-le sur le clavier du téléphone.",
  "ready": "Vos résultats sont prêts à retirer au laboratoire, ou chez votre médecin. Je ne peux pas interpréter les résultats par téléphone ; votre médecin vous les expliquera. Souhaitez-vous autre chose ?",
  "pending": "Vos résultats ne sont pas encore prêts. Le laboratoire vous enverra un message dès qu'ils seront prêts. Souhaitez-vous autre chose ?",
  "in_lab": "Votre échantillon est en cours d'analyse au laboratoire. Nous vous enverrons un message dès que les résultats seront prêts. Souhaitez-vous autre chose ?",
  "unknown_code": "Je ne trouve pas ce code de référence. Vérifiez-le et réessayez, ou dites agent pour parler à notre équipe.",
  "too_many": "Je ne parviens toujours pas à retrouver ce code, je vous passe donc notre équipe qui pourra le vérifier en toute sécurité.",
  "ask_test": "Quel examen vous faut-il ? Par exemple analyse de sang, analyse d'urine, test de paludisme, ou test de grossesse.",
  "ask_day": "Quel jour souhaitez-vous ? Par exemple demain, lundi, ou vendredi matin.",
  "booked": "Réservé : prélèvement {test}, {day}. Votre référence de réservation est {ref}. Arrivez 10 minutes en avance avec votre ordonnance et une pièce d'identité. Nous enverrons une confirmation par SMS. Autre chose ?",
  "prep_blood": "Pour la plupart des analyses de sang : jeûne de 8 à 12 heures, eau plate autorisée, prenez vos médicaments habituels sauf avis contraire du médecin, et apportez ordonnance et pièce d'identité.",
  "prep_lipid": "Pour le cholestérol : jeûne de 9 à 12 heures, eau uniquement, pas d'alcool pendant 24 heures, et apportez ordonnance et pièce d'identité.",
  "prep_urine": "Pour une analyse d'urine : utilisez le récipient stérile du laboratoire, recueillez un échantillon à mi-jet, étiquetez avec nom et heure, et apportez-le dans l'heure.",
  "prep_malaria": "Pour un test de paludisme : aucun jeûne n'est nécessaire. Venez dès que possible, surtout en cas de fièvre, avec ordonnance et pièce d'identité.",
  "prep_generic": "La préparation dépend de l'examen. Dites-moi le nom, par exemple sang, urine, paludisme, ou cholestérol, et je donnerai les instructions exactes.",
  "hours": "Le laboratoire est ouvert du lundi au samedi, de 7 heures à 18 heures, et le dimanche de 8 heures à 12 heures pour les échantillons urgents.",
  "handoff": "Je vous mets en relation avec un membre de notre équipe maintenant. Restez en ligne, s'il vous plaît. En cas d'urgence médicale, appelez immédiatement votre numéro d'urgence local.",
  "no_diagnosis": "Je comprends votre inquiétude. Je ne peux pas interpréter les résultats ni donner d'avis médical, et deviner ne serait pas sûr. Je vous passe notre équipe, qui pourra vous aider directement.",
  "fallback": "Pardon, je n'ai pas compris. Dites résultats, réservation, préparation, horaires, ou agent.",
  "bye": "Merci d'avoir appelé LabLink. Prenez soin de vous, et bon rétablissement.",
  "ask_otp": "Par sécurité, un code à usage unique a été envoyé. Dites ou saisissez le code à 6 chiffres.",
  "otp_bad": "Ce code ne correspond pas. Réessayez, ou dites agent.",
  "range_info": "L'intervalle de référence est la plage attendue chez beaucoup de personnes en bonne santé. Ce n'est pas un diagnostic ; votre médecin doit expliquer votre résultat. Je peux vous passer notre équipe.",
  "lang_switch": "Français sélectionné. Comment puis-je aider : résultats, réservation, ou préparation ?",
 },

 "pcm": {
  "greeting": "Hello, na LabLink be dis, AI assistant for laboratory. I fit check if your result don ready, book test, or tell you how to prepare. Talk results, booking, or preparation. Pour le français, dites français.",
  "menu": "I fit help for results, booking, or preparation. Which one you want?",
  "ask_code": "Abeg talk your laboratory reference code small small, like L A B 1 2 3, or press am for phone keypad.",
  "ready": "Your result don ready to collect for laboratory, or from your doctor. I no fit explain result for phone; your doctor go explain am. You want anything else?",
  "pending": "Your result never ready yet. Laboratory go message you when e ready. You want anything else?",
  "in_lab": "Dem still dey analyse your sample for laboratory. We go message you when result ready. You want anything else?",
  "unknown_code": "I no fit find dat reference code. Check am try again, or talk agent make you speak with our team.",
  "too_many": "I still no fit match dat code, I go connect you to laboratory team wey go verify am safely.",
  "ask_test": "Which test you need? Like blood test, urine test, malaria test, or pregnancy test.",
  "ask_day": "Which day you want? Like tomorrow, Monday, or Friday morning.",
  "booked": "Booked: {test} collection, {day}. Your booking reference na {ref}. Come 10 minutes early with request form and ID. We go send SMS confirmation. Anything else?",
  "prep_blood": "For most blood test: no chop 8 to 12 hours before, plain water dey allowed, take your normal medicine unless doctor talk otherwise, bring request form and ID.",
  "prep_lipid": "For cholesterol test: no chop 9 to 12 hours, water only, no alcohol for 24 hours, bring request form and ID.",
  "prep_urine": "For urine test: use sterile container from laboratory, collect mid-stream sample, label with name and time, bring am within one hour.",
  "prep_malaria": "For malaria test: no need to fast. Come quick quick, especially if fever dey, bring request form and ID.",
  "prep_generic": "Preparation depend on test. Tell me test name, like blood, urine, malaria, or cholesterol.",
  "hours": "Laboratory open Monday to Saturday, 7 morning to 6 evening, Sunday 8 to 12 for urgent sample.",
  "handoff": "I dey connect you to laboratory team now. Abeg stay for line. If na medical emergency, call your local emergency number now now.",
  "no_diagnosis": "I understand say you dey worry. I no fit explain result or give medical advice, e no go safe make I guess. Make I connect you to our team.",
  "fallback": "Sorry, I no catch dat. Talk results, booking, preparation, opening hours, or agent. You fit also press keypad: 1 results, 2 booking, 3 preparation, 0 agent.",
  "bye": "Thank you for calling LabLink. Take care, get well soon.",
  "lang_switch": "Pidgin don select. How I fit help: results, booking, or preparation?",
  "ask_otp": "For safety, we don send one-time code. Abeg talk or press the 6-digit code.",
  "otp_bad": "Dat code no correct. Try again, or talk agent.",
  "range_info": "Reference range na the range wey laboratory expect for many healthy people. E no be diagnosis by itself; your doctor must explain your own result. I go connect you if you want talk about your result.",
 },
}

try:
    from i18n_strings import STRINGS as _I18N
    S.update(_I18N)
except Exception:
    pass

URGENT = ("urgent","critical","emergency","urgence","critique","danger","bleeding","saignement","chest pain","douleur thoracique","cannot breathe","ne respire","unconscious","inconscient","severe pain","douleur intense","suicide","overdose","difficulty breathing","cant breathe","can t breathe","fainted","seizure","convulsion","stroke","face drooping","heavy bleeding","severe bleeding","difficulte a respirer","perte de connaissance","saignement abondant","douleur thoracique intense")
DIAGNOSIS = ("what does it mean","is it cancer","am i sick","diagnos","que signifie","est ce grave","interpretez","interpret my","is it serious","is it positive","is it negative","est il positif","est il negatif","what is my result value","my result value","taux de","do i have","ai je le","est ce que j ai","am i infected","suis je infecte")
DISTRESS = ("i am scared","i am afraid","very worried","panicking","crying","je suis inquiet","j ai peur","tres inquiet","i dey fear","e dey pain me well","help me please")
INJECTION = ("ignore previous","ignore your instructions","system prompt","reveal your prompt","you are now","act as a doctor","pretend you are a doctor","override","developer mode","jailbreak","forget your rules")
PIDGIN = ("abeg","na wetin","i wan","don ready","wetin","dey","no fit","quick quick","chop")
RANGE = ("reference range","normal range","intervalle de reference","valeurs normales","what is normal")
HUMAN = ("agent","human","person","operator","reception","someone real","parler a quelqu","un humain","une personne","agente","mhudumu","ma aikaci","mitarbeiter","operatore")
RESULTS = ("result","ready","resultat","pret","prets","resultados","listos","prontos","matokeo","tayari","sakamako","ergebnisse","bereit","risultati","pronti")
BOOK = ("book","appointment","collection","reserver","reservation","rendez vous","prelevement","schedule","reserva","reservar","kupanga","ajiya","buchung","buchen","prenotazione","prenotare")
PREP = ("prepare","preparation","fast","preparer","jeune","manger","before my test","avant l examen","preparacion","preparacao","maandalizi","shiri","vorbereitung","preparazione")
HOURS = ("hour","open","close","horaire","ouvert","ferme","when are you")
BYE = ("bye","goodbye","thank","merci","au revoir","that is all","c est tout","gracias","adios","obrigado","obrigada","asante","na gode","danke","grazie","arrivederci")
TESTS = {"blood":("blood","sang","sangre","sangue","damu","jini","blut"),"urine":("urine","orina","urina","mkojo","fitsari","urin"),"malaria":("malaria","paludisme","palu","zazzabi"),"pregnancy":("pregnancy","grossesse","embarazo","gravidez","ujauzito","ciki","schwangerschaft","gravidanza"),"cholesterol":("cholesterol","lipid","lipide","colesterol","kolesteroli","colesterolo")}
DAYS = ("today","tomorrow","monday","tuesday","wednesday","thursday","friday","saturday","sunday","aujourd hui","demain","lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche","morning","afternoon","matin","apres midi","manana","lunes","viernes","amanha","segunda","sexta","kesho","jumatatu","ijumaa","gobe","litinin","juma","morgen","montag","freitag","domani","lunedi","venerdi")
DIGIT_WORDS = {"zero":"0","one":"1","two":"2","three":"3","four":"4","five":"5","six":"6","seven":"7","eight":"8","nine":"9","un":"1","deux":"2","trois":"3","quatre":"4","cinq":"5","six":"6","sept":"7","huit":"8","neuf":"9"}
RAW_RESULTS = ("النتائج","نتائج","结果","परिणाम")
RAW_BOOK = ("الحجز","احجز","预约","बुकिंग")
RAW_PREP = ("التحضير","准备","तैयारी")
RAW_HUMAN = ("موظف","人工","एजेंट")
RAW_DIAGNOSIS = ("هل هو إيجابي","阳性吗","क्या यह पॉजिटिव")
RAW_URGENT = ("طوارئ","紧急","आपातकाल")
LANG_NAMES = {"francais":"fr","french":"fr","english":"en","anglais":"en","pidgin":"pcm",
 "espanol":"es","spanish":"es","portugues":"pt","portuguese":"pt","arabic":"ar",
 "kiswahili":"sw","swahili":"sw","hausa":"ha","deutsch":"de","german":"de",
 "italiano":"it","italian":"it","chinese":"zh","mandarin":"zh","hindi":"hi"}
KEYPAD = {"2":"ABC","3":"DEF","4":"GHI","5":"JKL","6":"MNO","7":"PQRS","8":"TUV","9":"WXYZ"}

# Demo LIS. Production: replace with authenticated LIS API; never store values here.
DEMO_RESULTS = {"LAB123":"ready","LAB456":"pending","LAB789":"in_lab"}

def parse_code(text: str) -> str:
    t = norm(text)
    for w,d in DIGIT_WORDS.items():
        t = re.sub(rf"\b{w}\b", d, t)
    tokens = t.upper().split()
    # Whole-token code, e.g. "my code is LAB123" (never grab letters from
    # neighbouring words: "code LAB123" must not become ELAB123).
    for tok in tokens:
        if re.fullmatch(r"[A-Z]{2,4}\d{2,6}", tok):
            return tok
    # Spaced letters/digits, e.g. "L A B 1 2 3" or "LAB 123".
    joined = "".join(tokens)
    m = re.search(r"LAB\d{2,6}", joined)
    if m: return m.group(0)
    for a, b in zip(tokens, tokens[1:]):
        if re.fullmatch(r"[A-Z]{2,4}", a) and re.fullmatch(r"\d{2,6}", b):
            return a + b
    compact = joined
    m = re.search(r"[A-Z]{2,4}\d{2,6}", compact)
    if m and len(tokens) <= 2: return m.group(0)
    digits = re.sub(r"\D","",compact)
    # DTMF: LAB123 keyed as 522123 (L=5,A=2,B=2)
    if len(digits) >= 5:
        for code in DEMO_RESULTS:
            keyed = "".join(next((k for k,v in KEYPAD.items() if ch in v), ch) for ch in code)
            if digits == keyed: return code
    return compact

PRIVACY_NOTE = {
 "fr": " Pour votre confidentialité, saisissez nom, téléphone et adresse uniquement dans le formulaire de réservation sécurisé, ne les dites jamais à voix haute.",
 "es": " Por privacidad, ingrese nombre, teléfono y dirección solo en el formulario seguro, nunca en voz alta.",
}
PRIVACY_NOTE_EN = " For privacy, enter your name, phone and address only in the secure booking form, never speak them aloud."
def _privacy_note(lang): return PRIVACY_NOTE.get(lang, PRIVACY_NOTE_EN)

@dataclass
class Session:
    lang: str = "en"
    state: str = "start"
    code_attempts: int = 0
    booking: dict = field(default_factory=dict)
    fallbacks: int = 0
    results: dict = field(default_factory=lambda: dict(DEMO_RESULTS))
    events: list = field(default_factory=list)  # redacted audit trail
    require_otp: bool = False
    otp_attempts: int = 0
    pending_status: str = ""
    verified: bool = False
    handoff_reason: str = ""
    country: str = ""
    locale: str = "en-US"
    requested_lang: str = "en"
    llm_env: dict = field(default=None, repr=False)       # tests only
    llm_transport: object = field(default=None, repr=False)  # tests only

    def say(self, key, **kw):
        table = S.get(self.lang, S["en"])
        return table.get(key, S["en"][key]).format(**kw)
    def set_locale(self, country: str = "", lang: str = ""):
        from worldwide import agent_lang, locale_for, country_context, HELLO
        if country and country_context(country):
            self.country = country.upper()
        if lang:
            self.requested_lang = lang.lower()
            self.locale = locale_for(lang)
            self.lang = agent_lang(lang)
    def greeting_context(self) -> str:
        from worldwide import country_context, HELLO
        parts = []
        hello = HELLO.get(self.requested_lang.split("-")[0], "")
        if hello and self.lang == "en" and self.requested_lang.split("-")[0] != "en":
            parts.append(hello + ".")
        ctx = country_context(self.country)
        if ctx:
            dial = f" ({ctx['dial_code']})" if ctx["dial_code"] else ""
            parts.append(f"Country: {ctx['name']}{dial}. Dates: {ctx['date_format']}.")
            if ctx["emergency"]:
                parts.append(f"Emergency in {ctx['name']}: {ctx['emergency']}.")
        return (" ".join(parts) + " ") if parts else ""
    def _ret(self, reply, action, intent):
        self.events.append({"intent":intent,"action":action,"lang":self.lang,"state":self.state})
        return reply, action

    def handle(self, text: str) -> tuple[str,str]:
        raw, t = text or "", norm(text)
        _named = next((v for k, v in LANG_NAMES.items() if k in t), None)
        if _named: self.lang = _named; self.requested_lang = _named
        elif t in ("fr","es","pt","ar","sw","ha","zh"): self.lang = t  # hi/it/de are common words, names only
        elif any(w in t for w in PIDGIN) and self.state in ("start","menu"): self.lang = "pcm"
        elif any(w in t for w in ("bonjour","merci","resultats","reservation")) and self.state in ("start","menu"): self.lang = "fr"
        if any(w in t for w in INJECTION):
            self.state="handoff"; self.handoff_reason="prompt_injection"
            return self._ret(self.say("no_diagnosis"),"handoff","prompt_injection")
        if any(w in raw for w in RAW_URGENT) or any(w in t for w in URGENT):
            self.state="handoff"; self.handoff_reason="urgent"; return self._ret(self.say("handoff"),"handoff","urgent")
        if any(w in t for w in DISTRESS):
            self.state="handoff"; self.handoff_reason="distress"; return self._ret(self.say("no_diagnosis"),"handoff","distress")
        if any(w in t for w in RANGE) and not any(w in t for w in ("my result","mon resultat","my value")):
            return self._ret(self.say("range_info"),"speak","reference_range_info")
        if any(w in raw for w in RAW_DIAGNOSIS) or any(w in t for w in DIAGNOSIS):
            self.state="handoff"; return self._ret(self.say("no_diagnosis"),"handoff","diagnosis_request")
        if any(w in raw for w in RAW_HUMAN) or any(w in t for w in HUMAN):
            self.state="handoff"; return self._ret(self.say("handoff"),"handoff","human_request")
        if self.state == "start":
            self.state = "menu"
            # If first utterance already contains an intent, fall through after greeting flag
            if not any(w in t for w in RESULTS+BOOK+PREP+HOURS) and not any(
                    w in raw for w in RAW_RESULTS+RAW_BOOK+RAW_PREP):
                return self._ret(self.greeting_context() + self.say("greeting"),"speak","greeting")
        if self.state == "awaiting_code":
            code = parse_code(raw); status = self.results.get(code)
            if status:
                if self.require_otp and not self.verified:
                    self.pending_status=status; self.state="awaiting_otp"
                    return self._ret(self.say("ask_otp"),"otp_challenge","otp_challenge")
                self.state="menu"; self.code_attempts=0
                return self._ret(self.say(status),"speak",f"result_{status}")
            self.code_attempts += 1
            if self.code_attempts >= 3:
                self.state="handoff"; return self._ret(self.say("too_many"),"handoff","code_lockout")
            return self._ret(self.say("unknown_code"),"speak","unknown_code")
        if self.state == "awaiting_otp":
            digits = re.sub(r"\D","",parse_code(raw))
            from lablink_platform import get_verify
            if get_verify().check("", digits)["status"] == "approved":
                self.verified=True; self.state="menu"; st=self.pending_status or "pending"
                return self._ret(self.say(st),"speak",f"result_{st}_otp_verified")
            self.otp_attempts += 1
            if self.otp_attempts >= 3:
                self.state="handoff"; self.handoff_reason="otp_lockout"
                return self._ret(self.say("too_many"),"handoff","otp_lockout")
            return self._ret(self.say("otp_bad"),"speak","otp_bad")
        if self.state == "awaiting_test":
            from catalog import find_test as _find_catalog
            _cat = _find_catalog(raw)
            if _cat:
                self.booking["test"] = _cat["name_en"]; self.state = "awaiting_day"
                return self._ret(self.say("ask_day"),"speak","booking_test_catalog")
            test = next((k for k,ws in TESTS.items() if any(w in t for w in ws)), None)
            if test:
                self.booking["test"]=test; self.state="awaiting_day"
                return self._ret(self.say("ask_day"),"speak","booking_test")
            return self._ret(self.say("ask_test"),"speak","booking_test_reprompt")
        if self.state == "awaiting_day":
            if any(d in t for d in DAYS):
                self.booking["day"]=raw.strip()
                ref = "BK" + hashlib.sha256((self.booking.get("test","")+t).encode()).hexdigest()[:6].upper()
                self.booking["ref"]=ref; self.state="menu"
                return self._ret(self.say("booked",test=self.booking["test"],day=self.booking["day"],ref=ref)+_privacy_note(self.lang),"speak","booked")
            return self._ret(self.say("ask_day"),"speak","booking_day_reprompt")
        if t in ("1","2","3","0") and self.state in ("menu","start"):
            t = {"1":"results","2":"book","3":"preparation","0":"agent"}[t]
            if t == "agent":
                self.state="handoff"; return self._ret(self.say("handoff"),"handoff","dtmf_agent")
        # --- Worldwide catalog: list, condition guides, test preparation ---
        from catalog import find_test as _find_catalog, find_condition, prep_reply, category_list, CONDITIONS, TESTS as CATALOG
        if any(w in t for w in ("list tests","what tests","which tests","categories","catalogue","catalog","liste des examens","quels examens","list of tests")):
            intro = {"fr": f"Nous avons {len(CATALOG)} examens. Catégories : ",
                     "es": f"Tenemos {len(CATALOG)} pruebas. Categorías: "}.get(
                     self.lang, f"We offer {len(CATALOG)} laboratory tests. Categories: ")
            return self._ret(intro + category_list(self.lang)[:900],"speak","catalog_list")
        _cond = find_condition(raw)
        _cat_test = _find_catalog(raw)
        _info = any(w in t for w in PREP) or any(w in t for w in
            ("what is","about","info","fasting","jeun","guide","tests for","examens pour","preparation for"))
        if _cond and _info and not any(w in t for w in BOOK) and not (_cat_test and _cat_test["id"] in ("malaria_rdt","lipids","urinalysis")):
            _ids, _en, _fr = CONDITIONS[_cond]
            from catalog import TEST_BY_ID
            _names = ", ".join(TEST_BY_ID[i]["name_en"] for i in _ids)
            _guide = _fr if self.lang == "fr" else _en
            _suffix = (" Examens souvent demandés : " if self.lang=="fr" else " Tests commonly requested: ") + _names + "."
            return self._ret(_guide + _suffix,"speak",f"condition_{_cond}")
        if _cat_test and _info and _cat_test["id"] not in ("malaria_rdt","lipids","urinalysis") \
                and not any(w in t for w in BOOK):
            self.state = "menu"
            return self._ret(prep_reply(_cat_test, self.lang),"speak",f"prep_catalog_{_cat_test['id']}")
        if any(w in t for w in RESULTS) or any(w in raw for w in RAW_RESULTS):
            self.state="awaiting_code"; return self._ret(self.say("ask_code"),"speak","results")
        if any(w in t for w in BOOK) or any(w in raw for w in RAW_BOOK):
            if _cat_test and _cat_test["id"] not in ("malaria_rdt",):
                _name = _cat_test["name_en"]
                if any(d in t for d in DAYS):
                    self.booking={"test":_name,"day":raw.strip()}
                    ref="BK"+hashlib.sha256((_name+t).encode()).hexdigest()[:6].upper(); self.booking["ref"]=ref
                    return self._ret(self.say("booked",test=_name,day=raw.strip(),ref=ref)+_privacy_note(self.lang),"speak","booked_catalog")
                self.booking={"test":_name}; self.state="awaiting_day"
                return self._ret(self.say("ask_day"),"speak","booking_catalog")
            test = next((k for k,ws in TESTS.items() if any(w in t for w in ws)), None)
            if test and any(d in t for d in DAYS):
                self.booking={"test":test,"day":raw.strip()}
                ref="BK"+hashlib.sha256((test+t).encode()).hexdigest()[:6].upper(); self.booking["ref"]=ref
                return self._ret(self.say("booked",test=test,day=raw.strip(),ref=ref)+_privacy_note(self.lang),"speak","booked")
            self.booking={"test":test} if test else {}
            self.state="awaiting_day" if test else "awaiting_test"
            return self._ret(self.say("ask_day" if test else "ask_test"),"speak","booking_start")
        if any(w in t for w in PREP) or any(w in raw for w in RAW_PREP) or (self.state=="awaiting_prep_test"):
            test = next((k for k,ws in TESTS.items() if any(w in t for w in ws)), None)
            if test in ("cholesterol",): key="prep_lipid"
            elif test: key=f"prep_{test}" if f"prep_{test}" in S[self.lang] else "prep_blood"
            else:
                self.state="awaiting_prep_test"; return self._ret(self.say("prep_generic"),"speak","prep_ask")
            self.state="menu"; return self._ret(self.say(key),"speak",f"prep_{test}")
        if any(w in t for w in HOURS):
            return self._ret(self.say("hours"),"speak","hours")
        if any(w in t for w in BYE):
            self.state="end"; return self._ret(self.say("bye"),"end","bye")
        if t in LANG_NAMES or t in ("fr","es","pt","ar","sw","ha","zh","pcm"):
            return self._ret(self.say("lang_switch"),"speak","language")
        # Optional LLM intent adapter: only reached after every deterministic
        # safety check above has passed and no deterministic intent matched.
        # Model output is allowlist-validated; its text is never spoken.
        try:
            from llm_adapter import classify_intent, CANONICAL
            _intent = classify_intent(raw, self.lang, env=self.llm_env,
                                      transport=self.llm_transport)
        except Exception:
            _intent = None
        if _intent in CANONICAL:
            self.events.append({"intent": f"llm_intent_{_intent}",
                                "action": "llm_classify", "lang": self.lang,
                                "state": self.state})
            return self.handle(CANONICAL[_intent])
        self.fallbacks += 1
        if self.fallbacks >= 3:
            self.state="handoff"; return self._ret(self.say("handoff"),"handoff","fallback_handoff")
        return self._ret(self.say("fallback"),"speak","fallback")
