import json
import unittest
from decimal import Decimal

from dokan_toolkit import (
    emi_summary,
    google_maps_directions_link,
    google_maps_search_link,
    gst_breakdown,
    local_business_json_ld,
    normalize_indian_phone,
    seo_check,
    slugify,
    upi_link,
    whatsapp_link,
)
from dokan_toolkit.cli import main


class PhoneTests(unittest.TestCase):
    def test_normalizes_common_formats(self):
        for raw in ("98765 43210", "+91-98765-43210", "09876543210", "919876543210"):
            self.assertEqual(normalize_indian_phone(raw), "9876543210")

    def test_rejects_bad_numbers(self):
        for raw in ("", "12345", "1234567890", "98765432101"):
            with self.assertRaises(ValueError):
                normalize_indian_phone(raw)

    def test_whatsapp_link_with_message(self):
        link = whatsapp_link("9876543210", "Hello, is a room available?")
        self.assertTrue(link.startswith("https://wa.me/919876543210?text="))
        self.assertIn("room%20available%3F", link)

    def test_whatsapp_link_without_message(self):
        self.assertEqual(whatsapp_link("+91 98765 43210"), "https://wa.me/919876543210")


class PaymentTests(unittest.TestCase):
    def test_upi_link_full(self):
        self.assertEqual(
            upi_link("myshop@okhdfcbank", "My Shop", 499, "Invoice 12"),
            "upi://pay?pa=myshop%40okhdfcbank&pn=My+Shop&am=499.00&cu=INR&tn=Invoice+12",
        )

    def test_upi_link_without_amount(self):
        self.assertEqual(
            upi_link("myshop@paytm", "My Shop"),
            "upi://pay?pa=myshop%40paytm&pn=My+Shop",
        )

    def test_upi_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            upi_link("not-a-vpa", "My Shop")
        with self.assertRaises(ValueError):
            upi_link("myshop@paytm", "My Shop", -5)
        with self.assertRaises(ValueError):
            upi_link("myshop@paytm", "My Shop", "10.999")
        with self.assertRaises(ValueError):
            upi_link("myshop@paytm", "  ")


class MoneyTests(unittest.TestCase):
    def test_gst_exclusive(self):
        result = gst_breakdown(1000, 18)
        self.assertEqual(result.base_amount, Decimal("1000.00"))
        self.assertEqual(result.gst_amount, Decimal("180.00"))
        self.assertEqual(result.total_amount, Decimal("1180.00"))
        self.assertEqual(result.cgst + result.sgst, result.gst_amount)

    def test_gst_inclusive(self):
        result = gst_breakdown(1180, 18, inclusive=True)
        self.assertEqual(result.base_amount, Decimal("1000.00"))
        self.assertEqual(result.gst_amount, Decimal("180.00"))
        self.assertEqual(result.total_amount, Decimal("1180.00"))

    def test_gst_odd_paise_halves_add_up(self):
        result = gst_breakdown("99.99", 5)
        self.assertEqual(result.cgst + result.sgst, result.gst_amount)
        self.assertEqual(result.base_amount + result.gst_amount, result.total_amount)

    def test_gst_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            gst_breakdown(-1)
        with self.assertRaises(ValueError):
            gst_breakdown(100, 101)

    def test_emi_known_value(self):
        # 1,00,000 at 12% for 12 months -> EMI 8,884.88
        result = emi_summary(100000, 12, 12)
        self.assertEqual(result.monthly_payment, Decimal("8884.88"))
        self.assertEqual(result.total_payment, Decimal("106618.56"))
        self.assertEqual(result.total_interest, Decimal("6618.56"))

    def test_emi_zero_rate(self):
        result = emi_summary(12000, 0, 12)
        self.assertEqual(result.monthly_payment, Decimal("1000.00"))
        self.assertEqual(result.total_interest, Decimal("0.00"))

    def test_emi_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            emi_summary(0, 12, 12)
        with self.assertRaises(ValueError):
            emi_summary(1000, 12, 0)


class LinkTests(unittest.TestCase):
    def test_maps_search(self):
        self.assertEqual(
            google_maps_search_link("Digha Lodge, Digha"),
            "https://www.google.com/maps/search/?api=1&query=Digha+Lodge%2C+Digha",
        )

    def test_maps_directions(self):
        link = google_maps_directions_link("Mandarmani Beach", travel_mode="two-wheeler")
        self.assertIn("destination=Mandarmani+Beach", link)
        self.assertIn("travelmode=two-wheeler", link)
        with self.assertRaises(ValueError):
            google_maps_directions_link("Mandarmani", travel_mode="rocket")

    def test_slugify(self):
        self.assertEqual(slugify("Best Hotel in Digha! 2026"), "best-hotel-in-digha-2026")
        self.assertEqual(slugify("Café & Bakery"), "cafe-bakery")
        with self.assertRaises(ValueError):
            slugify("!!!")

    def test_seo_check_ok_and_warnings(self):
        good = seo_check(
            "Best Family Hotel in Digha Near Sea Beach",
            "Book clean family rooms near Digha sea beach with free Wi-Fi, "
            "parking and home-style food. Call or WhatsApp to check dates.",
        )
        self.assertTrue(good["ok"])
        bad = seo_check("Hotel", "")
        self.assertFalse(bad["ok"])
        self.assertEqual(len(bad["warnings"]), 2)


class SchemaTests(unittest.TestCase):
    def test_local_business(self):
        data = local_business_json_ld(
            "Example Lodge",
            business_type="LodgingBusiness",
            phone="98765 43210",
            url="https://example.com",
            locality="Digha",
            region="West Bengal",
            postal_code="721428",
            opening_hours=[{"day": "Monday", "opens": "09:00", "closes": "21:00"}],
            same_as=["https://example.com/facebook"],
        )
        self.assertEqual(data["@type"], "LodgingBusiness")
        self.assertEqual(data["telephone"], "+919876543210")
        self.assertEqual(data["address"]["addressLocality"], "Digha")
        self.assertEqual(data["openingHoursSpecification"][0]["dayOfWeek"], "Monday")
        json.dumps(data)  # must be JSON-serialisable

    def test_schema_omits_empty_fields(self):
        data = local_business_json_ld("Example Shop")
        self.assertNotIn("telephone", data)
        self.assertNotIn("address", data)

    def test_schema_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            local_business_json_ld("")
        with self.assertRaises(ValueError):
            local_business_json_ld("Shop", url="example.com")
        with self.assertRaises(ValueError):
            local_business_json_ld(
                "Shop", opening_hours=[{"day": "Funday", "opens": "9", "closes": "21:00"}]
            )


class CliTests(unittest.TestCase):
    def test_cli_whatsapp(self):
        self.assertEqual(main(["whatsapp", "9876543210"]), 0)

    def test_cli_gst(self):
        self.assertEqual(main(["gst", "1180", "--inclusive"]), 0)

    def test_cli_bad_phone_returns_2(self):
        self.assertEqual(main(["whatsapp", "123"]), 2)


if __name__ == "__main__":
    unittest.main()
