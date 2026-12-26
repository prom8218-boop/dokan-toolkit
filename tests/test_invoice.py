import unittest
from decimal import Decimal
from dokan_toolkit import invoice_totals

class InvoiceTotalsTest(unittest.TestCase):
    def test_mixed_rates_intra_state(self):
        result = invoice_totals([
            {"name": "Room", "quantity": 2, "unit_price": 1500, "gst_rate_percent": 12},
            {"name": "Food", "quantity": 1, "unit_price": 500, "gst_rate_percent": 5},
        ])
        self.assertEqual(result.subtotal, Decimal("3500.00"))
        self.assertEqual(result.gst_total, Decimal("385.00"))
        self.assertEqual(result.cgst + result.sgst, result.gst_total)
        self.assertEqual(result.grand_total, Decimal("3885.00"))

    def test_inclusive_and_inter_state(self):
        result = invoice_totals(
            [{"name": "Service", "unit_price": 1180, "gst_rate_percent": 18,
              "price_inclusive_gst": True}], inter_state=True)
        self.assertEqual(result.igst, Decimal("180.00"))
        self.assertEqual(result.cgst, Decimal("0.00"))
        self.assertEqual(result.grand_total, Decimal("1180.00"))

    def test_rejects_empty_and_bad_lines(self):
        with self.assertRaises(ValueError):
            invoice_totals([])
        with self.assertRaises(ValueError):
            invoice_totals([{"name": "", "unit_price": 10}])

if __name__ == "__main__":
    unittest.main()
