import unittest
from datetime import date

from dokan_toolkit import (
    credit_reminder,
    friction_audit,
    next_best_action,
    price_psychology,
    season_windows,
    tone_check,
    trust_audit,
)
from dokan_toolkit.cli import main


class TrustTests(unittest.TestCase):
    def test_strong_profile(self):
        report = trust_audit({
            "name_consistent": True, "phone_visible": True,
            "whatsapp_visible": True, "address_clear": True,
            "hours_listed": True, "photos": 12, "reviews": 40,
            "rating": 4.8, "owner_replies": True, "price_visible": True,
            "owner_face": True, "years_in_business": 6,
        })
        self.assertGreaterEqual(report.score, 95)
        self.assertEqual(report.grade, "strong")
        self.assertEqual(report.missing, [])

    def test_invisible_profile_gives_ordered_actions(self):
        report = trust_audit({})
        self.assertEqual(report.score, 0)
        self.assertEqual(report.grade, "invisible")
        self.assertTrue(report.next_actions)
        # Reviews (weight 12) should be fixed before smaller items.
        self.assertEqual(report.missing[0], "reviews")

    def test_bad_rating_rejected(self):
        with self.assertRaises(ValueError):
            trust_audit({"rating": 9})


class FrictionTests(unittest.TestCase):
    def test_easy_flow(self):
        report = friction_audit(
            steps_to_enquire=1, reply_minutes=5, price_visible=True,
            language_match=True, payment_options=2, form_fields=3,
        )
        self.assertEqual(report.ease_score, 100)
        self.assertEqual(report.grade, "easy")

    def test_hard_flow(self):
        report = friction_audit(
            steps_to_enquire=4, reply_minutes=300, price_visible=False,
            language_match=False, payment_options=1, form_fields=9,
        )
        self.assertLess(report.ease_score, 30)
        self.assertTrue(report.fixes)


class SeasonTests(unittest.TestCase):
    def test_christmas_for_hotel(self):
        windows = season_windows(date(2026, 12, 1), "hotel", horizon_days=60)
        names = [w.name for w in windows]
        self.assertIn("Christmas-New Year travel", names)
        self.assertIn("Salary week", names)

    def test_type_filter(self):
        windows = season_windows(date(2026, 12, 1), "coaching", horizon_days=30)
        self.assertNotIn("Christmas-New Year travel", [w.name for w in windows])


class ToneTests(unittest.TestCase):
    def test_warm_message(self):
        report = tone_check("Hello, a room is available. Prices start at ₹1,499. Thank you!")
        self.assertGreaterEqual(report.score, 80)
        self.assertEqual(report.grade, "warm")

    def test_pushy_shouting_message(self):
        report = tone_check("HURRY!!! LAST CHANCE!!! BUY NOW ONLY TODAY!!!")
        self.assertLess(report.score, 55)
        self.assertTrue(report.warnings)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            tone_check("   ")


class CreditTests(unittest.TestCase):
    def test_tiers_and_language(self):
        self.assertEqual(credit_reminder("Alex Smith", 500, 3).tier, "gentle")
        self.assertEqual(credit_reminder("Alex Smith", 500, 20).tier, "clear")
        firm = credit_reminder("Alex Smith", 500, 90, language="english", shop_name="Example Store")
        self.assertEqual(firm.tier, "firm")
        self.assertIn("₹500", firm.message)
        self.assertIn("Example Store", firm.message)
        # Never threatening, in any tier.
        for days in (1, 20, 90):
            msg = credit_reminder("X", 100, days).message.lower()
            for bad in ("police", "court", "shame"):
                self.assertNotIn(bad, msg)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            credit_reminder("", 100, 1)
        with self.assertRaises(ValueError):
            credit_reminder("X", -5, 1)
        with self.assertRaises(ValueError):
            credit_reminder("X", 100, 1, language="klingon")


class PriceTests(unittest.TestCase):
    def test_three_options_and_charm(self):
        result = price_psychology([499, 999, 1499])
        self.assertEqual(result["count"], 3)
        self.assertTrue(any("Three options" in n for n in result["notes"]))

    def test_choice_overload_and_fake_mrp(self):
        result = price_psychology([100, 200, 300, 400, 500, 600, 700, 800], mrp=1000)
        self.assertTrue(any("choice overload" in w for w in result["warnings"]))
        self.assertTrue(any("fake discount" in w for w in result["warnings"]))


class SynthesisTests(unittest.TestCase):
    def test_next_best_action(self):
        result = next_best_action({}, business_type="hotel", on=date(2026, 12, 1))
        self.assertEqual(result["trust_grade"], "invisible")
        self.assertTrue(result["today"])
        self.assertTrue(result["upcoming_seasons"])


class PeopleCliTests(unittest.TestCase):
    def test_cli_commands(self):
        self.assertEqual(main(["trust", "--photos", "5", "--reviews", "10", "--rating", "4.5"]), 0)
        self.assertEqual(main(["friction", "--steps", "2", "--reply-minutes", "30"]), 0)
        self.assertEqual(main(["season", "--type", "hotel", "--date", "2026-12-01"]), 0)
        self.assertEqual(main(["tone", "Hello, the price is ₹499. Thank you!"]), 0)
        self.assertEqual(main(["credit", "Alex Smith", "500", "--days", "20"]), 0)
        self.assertEqual(main(["price", "499", "999", "1499"]), 0)


if __name__ == "__main__":
    unittest.main()
