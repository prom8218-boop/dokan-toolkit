"""Python core must pass the shared polyglot conformance fixtures."""

import json
import unittest
from pathlib import Path

from dokan_toolkit import (
    gst_breakdown,
    normalize_indian_phone,
    slugify,
    tone_check,
    upi_link,
    whatsapp_link,
)

FIXTURES = json.loads(
    (Path(__file__).resolve().parents[1] / "conformance" / "fixtures.json").read_text(
        encoding="utf-8"
    )
)


class ConformanceTest(unittest.TestCase):
    def check(self, fn, cases, args):
        for case in cases:
            with self.subTest(case=case):
                if case.get("error"):
                    with self.assertRaises(Exception):
                        fn(*args(case))
                else:
                    self.assertEqual(fn(*args(case)), case["output"])

    def test_normalize_phone(self):
        self.check(normalize_indian_phone, FIXTURES["normalize_phone"], lambda c: (c["input"],))

    def test_whatsapp_link(self):
        self.check(whatsapp_link, FIXTURES["whatsapp_link"], lambda c: (c["phone"], c["message"]))

    def test_upi_link(self):
        self.check(
            upi_link,
            FIXTURES["upi_link"],
            lambda c: (c["vpa"], c["payee_name"], c["amount"], c["note"]),
        )

    def test_slugify(self):
        self.check(slugify, FIXTURES["slugify"], lambda c: (c["input"],))

    def test_gst_breakdown(self):
        for case in FIXTURES["gst_breakdown"]:
            with self.subTest(case=case):
                g = gst_breakdown(case["amount"], case["rate_percent"], inclusive=case["inclusive"])
                got = {
                    "base_amount": f"{g.base_amount:.2f}",
                    "gst_amount": f"{g.gst_amount:.2f}",
                    "total_amount": f"{g.total_amount:.2f}",
                    "cgst": f"{g.cgst:.2f}",
                    "sgst": f"{g.sgst:.2f}",
                }
                self.assertEqual(got, case["output"])

    def test_tone_check(self):
        for case in FIXTURES["tone_check"]:
            with self.subTest(case=case):
                report = tone_check(case["message"])
                self.assertEqual((report.score, report.grade), (case["score"], case["grade"]))


if __name__ == "__main__":
    unittest.main()
