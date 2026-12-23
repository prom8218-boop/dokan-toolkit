import unittest

from dokan_toolkit import (
    ai_answer_audit, google_review_link, quote_packet, review_reply,
    review_request_message, tone_check, truth_pack,
)

BUSINESS = {
    "name": "Example Lodge", "phone": "9876543210",
    "address": "Sea Beach Road", "hours": "8am-10pm", "holiday": "none",
    "services": [
        {"name": "Double room", "price_min": 1499, "price_max": 1999},
        {"name": "Breakfast", "price_min": 199},
        {"name": "Airport pickup"},
    ],
    "policies": {"advance": "50 percent", "cancellation": "free 48 hours before"},
    "languages": ["english", "hindi"],
    "verified_on": "2026-12-20", "valid_until": "2027-01-31",
    "attributes": {"parking": None},
}


class QuoteTests(unittest.TestCase):
    def test_totals_and_advance(self):
        q = quote_packet(business="Example Lodge", customer_label="Guest",
                         items=[{"name": "Double room", "qty": 2,
                                 "unit_price": 1499, "gst_rate": 12}],
                         today="2026-12-23")
        self.assertEqual(q.grand_total, "2998.00")
        self.assertEqual(q.advance_amount, "1500.00")
        self.assertEqual(q.balance_amount, "1498.00")
        self.assertEqual(q.valid_until, "2026-12-26")
        self.assertEqual(q.status, "ready")

    def test_mixed_gst(self):
        q = quote_packet(business="Shop", customer_label="Guest",
                         items=[{"name": "A", "unit_price": 1180, "gst_rate": 18},
                                {"name": "B", "unit_price": 100, "gst_rate": 0}],
                         today="2026-12-23")
        self.assertEqual(q.grand_total, "1280.00")
        self.assertEqual(q.gst_total, "180.00")

    def test_blocked_unknown_item(self):
        pack = truth_pack(BUSINESS, today="2026-12-23")
        q = quote_packet(business="Example Lodge", customer_label="Guest",
                         items=[{"name": "Helicopter tour", "unit_price": 5000}],
                         truth=pack, upi_vpa="myshop@okhdfcbank",
                         today="2026-12-23")
        self.assertEqual(q.status, "blocked_unknown")
        self.assertEqual(q.upi_link, "")

    def test_stale_price_blocked(self):
        stale = dict(BUSINESS, valid_until="2026-12-01")
        pack = truth_pack(stale, today="2026-12-23")
        q = quote_packet(business="Example Lodge", customer_label="Guest",
                         items=[{"name": "Double room", "unit_price": 1499}],
                         truth=pack, today="2026-12-23")
        self.assertEqual(q.status, "stale_price")

    def test_upi_link_and_tone(self):
        q = quote_packet(business="Example Lodge", customer_label="Guest",
                         items=[{"name": "Double room", "unit_price": 1499}],
                         upi_vpa="myshop@okhdfcbank", today="2026-12-23",
                         policies={"cancellation": "free 48 hours before"})
        self.assertIn("upi://pay?", q.upi_link)
        self.assertEqual(tone_check(q.whatsapp_text).warnings, [])

    def test_validation(self):
        with self.assertRaises(ValueError):
            quote_packet(business="Shop", customer_label="G", items=[])
        with self.assertRaises(ValueError):
            quote_packet(business="Shop", customer_label="G",
                         items=[{"name": "A", "unit_price": -1}])
        with self.assertRaises(ValueError):
            quote_packet(business="Shop", customer_label="G",
                         items=[{"name": "A", "unit_price": 1}],
                         advance_percent=101)


class AiAuditTests(unittest.TestCase):
    def test_question_sheet_only(self):
        audit = ai_answer_audit(BUSINESS, today="2026-12-23")
        self.assertEqual(audit.score, -1)
        self.assertEqual(len(audit.question_sheet), 10)

    def test_wrong_phone_and_price(self):
        audit = ai_answer_audit(BUSINESS, [
            {"surface": "google_ai", "question": "Phone?",
             "answer_text": "Call 9123456789 for Example Lodge."},
            {"surface": "chatgpt", "question": "Price of Double room?",
             "answer_text": "Double room costs Rs 999."},
        ], today="2026-12-23")
        self.assertEqual(audit.score, 65)
        self.assertEqual(len(audit.wrong_facts), 2)
        self.assertTrue(audit.fix_list)

    def test_correct_answer(self):
        audit = ai_answer_audit(BUSINESS, [
            {"surface": "maps", "question": "Phone?",
             "answer_text": "Call 9876543210."},
        ], today="2026-12-23")
        self.assertEqual(audit.score, 100)

    def test_guessed_unknown_price(self):
        audit = ai_answer_audit(BUSINESS, [
            {"surface": "google_ai", "question": "Price of Airport pickup?",
             "answer_text": "Airport pickup is Rs 800."},
        ], today="2026-12-23")
        self.assertEqual(len(audit.guessed_unknowns), 1)

    def test_unverifiable_not_penalised(self):
        audit = ai_answer_audit(BUSINESS, [
            {"surface": "other", "question": "Is it nice?",
             "answer_text": "It looks pleasant."},
        ], today="2026-12-23")
        self.assertEqual(audit.score, 100)


class ReviewTests(unittest.TestCase):
    def test_positive(self):
        reply = review_reply(business="Example Lodge", rating=5,
                             review_text="Clean room, helpful staff",
                             reviewer_name="Alex Smith")
        self.assertEqual(reply.sentiment, "positive")
        self.assertIn("cleanliness", reply.themes)
        self.assertFalse(reply.move_offline)

    def test_negative_moves_offline(self):
        reply = review_reply(business="Example Lodge", rating=1,
                             review_text="Room was dirty, want refund",
                             phone="9876543210")
        self.assertTrue(reply.move_offline)
        self.assertIn("9876543210", reply.reply_text)
        self.assertLessEqual(len(reply.reply_text.split()), 60)

    def test_no_incentive_wording(self):
        reply = review_reply(business="Example Lodge", rating=2,
                             review_text="Slow service")
        self.assertNotIn("discount", reply.reply_text.lower())
        self.assertTrue(any("incentive" in item for item in reply.do_not_say))

    def test_review_link_and_request(self):
        self.assertIn("placeid=ABC123", google_review_link("ABC123"))
        message = review_request_message(
            business="Example Lodge", place_id="ABC123", customer_label="Guest")
        self.assertIn("honest review", message)
        with self.assertRaises(ValueError):
            google_review_link("")

    def test_rating_validation(self):
        with self.assertRaises(ValueError):
            review_reply(business="Example Lodge", rating=6)


if __name__ == "__main__":
    unittest.main()
