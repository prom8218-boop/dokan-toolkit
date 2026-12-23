import unittest

from dokan_toolkit import trust_seed_plan, truth_pack

HOTEL = {
    "name": "Example Lodge", "category": "LodgingBusiness",
    "phone": "+91 98765 43210", "address": "Sea Beach Road, Digha",
    "hours": "Check-in 10am, check-out 9am", "holiday": "Open all days",
    "services": [
        {"name": "Double room", "price_min": 1499, "price_max": 2499, "unit": "per night"},
        {"name": "Family room", "price_min": 2999, "unit": "per night"},
        {"name": "Extra bed", "price_min": 399, "unit": "per night"},
    ],
    "policies": {"advance": "50% advance", "cancellation": "7 days before full refund"},
    "languages": ["english", "english", "english"],
    "attributes": {"parking": True, "couple_friendly": None},
    "verified_on": "2026-12-23", "valid_until": "2027-01-31",
}


class TruthPackTests(unittest.TestCase):
    def test_good_pack_scores_high_and_unknown_attribute_flagged(self):
        pack = truth_pack(HOTEL, today="2026-12-23")
        self.assertGreaterEqual(pack.score, 85)
        self.assertTrue(any("couple_friendly unknown" in u for u in pack.unknowns))
        self.assertFalse(pack.stale)
        self.assertTrue(pack.human_approval_required)

    def test_conflict_detector_catches_phone_and_hours(self):
        pack = truth_pack(HOTEL, copies={
            "google": {"phone": "9000000000"},
            "website": {"hours": "24 hours", "phone": "9876543210"},
        }, today="2026-12-23")
        self.assertEqual(len(pack.conflicts), 2)
        self.assertTrue(any("google" in c for c in pack.conflicts))

    def test_expired_price_is_stale(self):
        pack = truth_pack(HOTEL, today="2027-03-01")
        self.assertTrue(pack.stale)
        self.assertTrue(any("expired" in u for u in pack.unknowns))

    def test_no_invented_price_in_catalogue_or_faq(self):
        shop = dict(HOTEL, services=[{"name": "Haircut"}])
        pack = truth_pack(shop, today="2026-12-23")
        self.assertEqual(pack.whatsapp_catalogue[0]["price"], "ask owner")
        self.assertNotIn("Haircut price", pack.faq_text)

    def test_agent_manifest_never_enables_payment_or_booking(self):
        pack = truth_pack(HOTEL, today="2026-12-23")
        self.assertFalse(pack.agent_manifest["payments_enabled"])
        self.assertFalse(pack.agent_manifest["booking_confirmation_enabled"])
        self.assertTrue(all(t["read_only"] for t in pack.agent_manifest["tools"]))

    def test_checksum_stable_and_changes_with_price(self):
        a = truth_pack(HOTEL, today="2026-12-23")
        b = truth_pack(HOTEL, today="2026-12-23")
        changed = dict(HOTEL, services=[dict(s, price_min=999) for s in HOTEL["services"]])
        c = truth_pack(changed, today="2026-12-23")
        self.assertEqual(a.checksum, b.checksum)
        self.assertNotEqual(a.checksum, c.checksum)

    def test_name_required(self):
        with self.assertRaises(ValueError):
            truth_pack({})


class TrustSeedTests(unittest.TestCase):
    def test_offer_seed_capped_and_interest_free(self):
        plan = trust_seed_plan(business="Example Stores",
                               customer_label="new customer, from the neighbourhood",
                               basket_amount=240, owner_cap=100, consent=True)
        self.assertEqual(plan.action, "offer_seed")
        self.assertEqual(plan.seed_amount, 100)
        self.assertEqual(plan.as_dict()["interest"], 0)
        self.assertLessEqual(len(plan.reminders), 2)
        self.assertTrue(plan.human_approval_required)

    def test_no_consent_no_offer(self):
        plan = trust_seed_plan(business="X", customer_label="y",
                               basket_amount=500, owner_cap=100, consent=False)
        self.assertEqual(plan.action, "do_not_offer")
        self.assertEqual(plan.seed_amount, 0)

    def test_zero_cap_and_tiny_seed_no_offer(self):
        self.assertEqual(trust_seed_plan(business="X", customer_label="y",
                                         basket_amount=500, owner_cap=0,
                                         consent=True).action, "do_not_offer")
        self.assertEqual(trust_seed_plan(business="X", customer_label="y",
                                         basket_amount=20, owner_cap=100,
                                         consent=True).action, "do_not_offer")

    def test_bias_fields_ignored_and_flagged(self):
        plan = trust_seed_plan(business="X", customer_label="y",
                               basket_amount=400, owner_cap=100, consent=True,
                               religion="ignored", caste="ignored")
        self.assertEqual(len(plan.bias_guard), 2)
        self.assertEqual(plan.seed_amount, 100)  # same rule for everyone

    def test_referral_only_after_repay_and_respect_receipt_positive(self):
        plan = trust_seed_plan(business="Example Stores", customer_label="y",
                               basket_amount=400, owner_cap=100, consent=True)
        self.assertNotIn("Neighbourhood-r keu", plan.offer_message)
        self.assertIn("referral_ask_once", plan.on_repay)
        self.assertIn("credit in full", plan.on_repay["respect_receipt"])
        for text in plan.reminders:
            self.assertNotIn("lajja", text.lower())


if __name__ == "__main__":
    unittest.main()
