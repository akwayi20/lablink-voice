"""Optional LLM adapter tests — mock transport, no network, no real keys."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import llm_adapter
from lablink_core import Session

ENV = {"LABLINK_LLM_ENABLED": "1", "LABLINK_LLM_PROVIDER": "openai",
       "OPENAI_API_KEY": "test-key-not-real"}


def openai_transport(intent):
    def _t(url, headers, body, timeout):
        assert url.startswith("https://api.openai.com/")
        assert headers["Authorization"] == "Bearer test-key-not-real"
        return {"choices": [{"message": {"content": '{"intent": "%s"}' % intent}}]}
    return _t


class TestConfig(unittest.TestCase):
    def test_disabled_by_default(self):
        self.assertIsNone(llm_adapter.config({}))
        self.assertIsNone(llm_adapter.classify_intent("hello", env={}))

    def test_enabled_without_key_is_disabled(self):
        self.assertIsNone(llm_adapter.config({"LABLINK_LLM_ENABLED": "1"}))

    def test_unknown_provider_disabled(self):
        env = dict(ENV, LABLINK_LLM_PROVIDER="nope")
        self.assertIsNone(llm_adapter.config(env))


class TestClassify(unittest.TestCase):
    def test_openai_intent(self):
        got = llm_adapter.classify_intent(
            "I need to come in for a sample", env=ENV,
            transport=openai_transport("booking"))
        self.assertEqual(got, "booking")

    def test_anthropic_intent(self):
        env = {"LABLINK_LLM_ENABLED": "1", "LABLINK_LLM_PROVIDER": "anthropic",
               "ANTHROPIC_API_KEY": "k"}
        def _t(url, headers, body, timeout):
            self.assertIn("api.anthropic.com", url)
            return {"content": [{"type": "text", "text": '{"intent":"hours"}'}]}
        self.assertEqual(llm_adapter.classify_intent("when open", env=env,
                                                     transport=_t), "hours")

    def test_gemini_intent(self):
        env = {"LABLINK_LLM_ENABLED": "1", "LABLINK_LLM_PROVIDER": "gemini",
               "GEMINI_API_KEY": "k"}
        def _t(url, headers, body, timeout):
            self.assertIn("generativelanguage.googleapis.com", url)
            return {"candidates": [{"content": {"parts": [
                {"text": '{"intent":"results"}'}]}}]}
        self.assertEqual(llm_adapter.classify_intent("any news", env=env,
                                                     transport=_t), "results")

    def test_non_allowlisted_output_rejected(self):
        got = llm_adapter.classify_intent(
            "x", env=ENV, transport=openai_transport("diagnose_patient"))
        self.assertIsNone(got)

    def test_transport_error_falls_back(self):
        def boom(url, headers, body, timeout):
            raise TimeoutError("slow")
        self.assertIsNone(llm_adapter.classify_intent("x", env=ENV,
                                                      transport=boom))

    def test_redaction(self):
        out = llm_adapter.redact("my code LAB123 phone +237 600 000 000")
        self.assertNotIn("LAB123", out)
        self.assertNotIn("600", out)


class TestCoreIntegration(unittest.TestCase):
    def _session(self, intent):
        s = Session()
        s.llm_env = ENV
        s.llm_transport = openai_transport(intent)
        s.handle("hello")
        return s

    def test_llm_booking_intent_maps_to_core(self):
        s = self._session("booking")
        reply, action = s.handle("I would like to come by sometime this week")
        self.assertEqual(action, "speak")
        self.assertEqual(s.state, "awaiting_day")

    def test_safety_runs_before_llm(self):
        called = []
        s = Session()
        s.llm_env = ENV
        def spy(url, headers, body, timeout):
            called.append(1)
            return {"choices": [{"message": {"content": '{"intent":"results"}'}}]}
        s.llm_transport = spy
        s.handle("hello")
        reply, action = s.handle("is it positive, what does it mean")
        self.assertEqual(action, "handoff")
        self.assertEqual(called, [])  # model never consulted on clinical ask

    def test_no_key_no_behaviour_change(self):
        s = Session()
        s.handle("hello")
        reply, action = s.handle("flibberty gibbet nonsense")
        self.assertEqual(action, "speak")
        self.assertIn("did not catch", reply)


if __name__ == "__main__":
    unittest.main()
