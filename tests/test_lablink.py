import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lablink_core import Session, parse_code
import server

class Core(unittest.TestCase):
    def test_disclosure_first(self):
        r,a = Session().handle("hello"); assert "AI assistant" in r and a=="speak"
    def test_result_gated_ready(self):
        s=Session(); s.handle("hello")
        assert "reference code" in s.handle("are my results ready?")[0]
        r,_=s.handle("LAB123"); assert "ready for collection" in r and "cannot interpret" in r
    def test_spoken_code(self):
        assert parse_code("L A B one two three")=="LAB123"
        s=Session(); s.handle("hello"); s.handle("results")
        assert "ready" in s.handle("lab one two three")[0]
    def test_dtmf_code(self):
        assert parse_code("522123")=="LAB123"
    def test_pending_and_in_lab(self):
        for code,frag in [("LAB456","not ready yet"),("LAB789","being analysed")]:
            s=Session(); s.handle("hi"); s.handle("results"); assert frag in s.handle(code)[0]
    def test_unknown_lockout_handoff(self):
        s=Session(); s.handle("hi"); s.handle("results")
        s.handle("XXX1"); s.handle("XXX2"); r,a=s.handle("XXX3")
        assert a=="handoff"
    def test_no_values_ever(self):
        s=Session(); s.handle("hi"); r,a=s.handle("what is my result value, is it positive?")
        assert a=="handoff" and "not able to interpret" in r
    def test_diagnosis_refused(self):
        s=Session(); s.handle("hi"); r,a=s.handle("what does it mean, is it cancer?")
        assert a=="handoff"
    def test_urgent_first_turn(self):
        assert Session().handle("urgent, severe pain")[1]=="handoff"
    def test_human_request(self):
        s=Session(); s.handle("hi"); assert s.handle("agent please")[1]=="handoff"
    def test_french_flow(self):
        s=Session(); s.handle("francais"); assert s.lang=="fr"
        assert "code de référence" in s.handle("mes résultats sont prêts ?")[0]
        assert "pas encore prêts" in s.handle("LAB456")[0]
    def test_booking_multiturn(self):
        s=Session(); s.handle("hi"); s.handle("book a collection")
        s.handle("blood test"); r,a=s.handle("tomorrow morning")
        assert "Booked" in r and "BK" in r and s.booking["ref"] in r
    def test_booking_one_shot_fr(self):
        s=Session(); s.handle("francais"); r,_=s.handle("réserver un prélèvement de sang demain matin")
        assert "Réservé" in r
    def test_prep_variants(self):
        s=Session(); s.handle("hi")
        assert "fast 8 to 12" in s.handle("how do I prepare for a blood test, should I fast?")[0]
        s2=Session(); s2.handle("hi")
        assert "mid-stream" in s2.handle("prepare for urine test")[0]
        s3=Session(); s3.handle("hi"); s3.handle("preparation")
        assert "no fasting" in s3.handle("malaria")[0]
    def test_hours_and_bye(self):
        s=Session(); s.handle("hi"); assert "Monday to Saturday" in s.handle("opening hours?")[0]
        assert s.handle("thank you, bye")[1]=="end"
    def test_fallback_escalates(self):
        s=Session(); s.handle("hi")
        s.handle("blabla"); s.handle("xyzzy"); assert s.handle("qqq")[1]=="handoff"
    def test_audit_redacted(self):
        s=Session(); s.handle("hi"); s.handle("results"); s.handle("LAB123")
        assert "LAB123" not in json.dumps(s.events)

class Relay(unittest.TestCase):
    def test_setup_prompt_handoff(self):
        s=Session()
        assert server.relay_reply(s,{"type":"setup","callSid":"CA1"})==[]
        out=server.relay_reply(s,{"type":"prompt","voicePrompt":"are my results ready","last":True})
        assert out[0]["type"]=="text" and out[0]["last"] is True
        out=server.relay_reply(s,{"type":"prompt","voicePrompt":"LAB123","last":True})
        assert "ready for collection" in out[0]["token"]
        out=server.relay_reply(s,{"type":"prompt","voicePrompt":"is it cancer, what does it mean","last":True})
        assert out[-1]["type"]=="end" and json.loads(out[-1]["handoffData"])["action"]=="handoff"
    def test_partial_and_interrupt_ignored(self):
        s=Session(); server.relay_reply(s,{"type":"setup"})
        assert server.relay_reply(s,{"type":"prompt","voicePrompt":"res","last":False})==[]
        assert server.relay_reply(s,{"type":"interrupt","utteranceUntilInterrupt":"Your results"})==[]
    def test_dtmf_accumulates(self):
        s=Session(); server.relay_reply(s,{"type":"setup"})
        server.relay_reply(s,{"type":"prompt","voicePrompt":"results","last":True})
        out=[]
        for d in "522123": out=server.relay_reply(s,{"type":"dtmf","digit":d})
        assert "ready for collection" in out[0]["token"]
    def test_twiml(self):
        x=server.twiml_voice("example.com")
        assert "ConversationRelay" in x and "wss://example.com/relay" in x and "AI assistant" in x
        assert "dtmfDetection" in x and "interruptible" in x
    def test_handoff_twiml_no_number_safe(self):
        os.environ.pop("LAB_HUMAN_NUMBER",None)
        assert "Hangup" in server.twiml_handoff({"HandoffData":['{"action":"handoff"}']})
    def test_signature(self):
        os.environ.pop("TWILIO_AUTH_TOKEN",None)
        assert server.valid_twilio_signature("https://x/voice",{},"")

if __name__=="__main__": unittest.main(verbosity=2)


class TestPage(unittest.TestCase):
    def test_browser_test_page(self):
        page = server.TEST_PAGE
        assert "Start call" in page and "/simulate" in page
        assert "LAB123" in page and "AI assistant" in page
        assert "SpeechRecognition" in page and "speechSynthesis" in page

class Worldwide(unittest.TestCase):
    def test_country_registry(self):
        from worldwide import COUNTRIES, COUNTRY_BY_ISO
        assert len(COUNTRIES) >= 240
        assert COUNTRY_BY_ISO["CM"]["dial_code"] == "+237"
        assert COUNTRY_BY_ISO["US"]["emergency"] == "911"
    def test_language_registry(self):
        from worldwide import LANGUAGES, FULL_AGENT_LANGS
        assert len(LANGUAGES) >= 50
        assert len(FULL_AGENT_LANGS) == 12
    def test_localized_ready_es_ar_sw(self):
        for lang, frag in [("es","listos para recoger"),("ar","جاهزة للاستلام"),("sw","tayari kuchukuliwa")]:
            s=Session(); s.set_locale("US", lang); s.handle("hello"); s.handle("results")
            assert frag in s.handle("LAB123")[0], lang
    def test_fallback_language_english_agent(self):
        s=Session(); s.set_locale("NG", "yo")
        r,_=s.handle("hello"); assert "Bawo ni" in r and "AI assistant" in r
        s.handle("results"); assert "ready for collection" in s.handle("LAB123")[0]
    def test_country_context_greeting(self):
        s=Session(); s.set_locale("US", "en")
        r,_=s.handle("hello"); assert "United States" in r and "911" in r
    def test_worldwide_page_pickers(self):
        page = server.render_test_page()
        assert "Cameroon" in page and "Kiswahili" in page and "full agent" in page

class Catalog(unittest.TestCase):
    def test_catalog_count(self):
        from catalog import TESTS, CATEGORIES
        assert len(TESTS) >= 80 and len(CATEGORIES) >= 10
    def test_alias_lookup_en_fr(self):
        from catalog import find_test
        assert find_test("HbA1c preparation")["id"] == "hba1c"
        assert find_test("préparation test VIH")["id"] == "hiv"
        assert find_test("spermogramme")["id"] == "semen"
        assert find_test("frottis")["id"] == "pap"
    def test_prep_hba1c_hiv_psa(self):
        for q, frag in [("how do I prepare for HbA1c?","No fasting"),
                        ("HIV test preparation","confidential"),
                        ("PSA preparation","48 hours")]:
            s=Session(); s.handle("hello")
            assert frag in s.handle(q)[0], q
    def test_book_catalog_test(self):
        s=Session(); s.handle("hello")
        r,_=s.handle("book a thyroid TSH test tomorrow morning")
        assert "Booked" in r and "TSH" in r
    def test_list_and_condition_guide(self):
        s=Session(); s.handle("hello")
        assert "100 laboratory tests" in s.handle("what tests do you offer?")[0]
        s2=Session(); s2.handle("hello")
        assert "HbA1c" in s2.handle("diabetes tests preparation")[0]
    def test_safety_still_refuses_diagnosis(self):
        s=Session(); s.handle("hello")
        r,a=s.handle("do I have diabetes, is my HbA1c result positive?")
        assert a=="handoff"
        s2=Session(); s2.handle("hello")
        assert s2.handle("chest pain and difficulty breathing")[1]=="handoff"
