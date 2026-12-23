import unittest
from dokan_toolkit.future import agent_readiness, consent_message, detect_intent, llms_txt

class FutureTests(unittest.TestCase):
    def test_agent_ready_full(self):
        r = agent_readiness(name="Example Lodge", whatsapp=True, address="Digha",
            hours="9-9", prices_visible=True, services=["room","food","parking"],
            faqs=3, website="https://example.in", languages=["english","english"],
            booking_link=True)
        self.assertEqual(r.score, 100); self.assertEqual(r.grade, "agent-ready")
    def test_agent_invisible(self):
        r = agent_readiness()
        self.assertLess(r.score, 60); self.assertIn("visible prices", r.missing)
    def test_intent_price_english(self):
        i = detect_intent("Hello, what is the room price?")
        self.assertEqual(i.intent, "price"); self.assertEqual(i.language, "english")
        self.assertFalse(i.human_handoff)
    def test_intent_complaint_human(self):
        i = detect_intent("Bad service, I have a complaint")
        self.assertEqual(i.intent, "complaint"); self.assertTrue(i.human_handoff)
    def test_intent_english_booking(self):
        i = detect_intent("Hello, is a room available?")
        self.assertEqual(i.intent, "booking"); self.assertEqual(i.language, "english")
    def test_consent_has_stop(self):
        self.assertIn("STOP", consent_message("Example Lodge"))
    def test_llms_no_invented_price(self):
        t = llms_txt(name="Example Lodge", services=["room"])
        self.assertIn("Example Lodge", t); self.assertNotIn("₹", t)
        self.assertIn("confirm price", t)

if __name__ == "__main__":
    unittest.main()
