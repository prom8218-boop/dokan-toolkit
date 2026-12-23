"""v0.4 demo: Truth Pack (AI surface) + First Trust (human trust).

Run: PYTHONPATH=src python examples/truth_and_trust.py
Fictional business/number only.
"""
import json

from dokan_toolkit import trust_seed_plan, truth_pack

pack = truth_pack(
    {
        "name": "Example Lodge", "category": "LodgingBusiness",
        "phone": "+91 98765 43210", "address": "Sea Beach Road, Digha",
        "hours": "Check-in 10am, check-out 9am", "holiday": "Open all days",
        "services": [
            {"name": "Double room", "price_min": 1499, "price_max": 2499, "unit": "per night"},
            {"name": "Family room", "price_min": 2999, "unit": "per night"},
            {"name": "Extra bed", "price_min": 399, "unit": "per night"},
        ],
        "policies": {"advance": "50% advance",
                     "cancellation": "7 days before full refund"},
        "languages": ["english", "hindi"],
        "attributes": {"parking": True, "couple_friendly": None},
        "verified_on": "2026-12-23", "valid_until": "2027-01-31",
    },
    copies={"google": {"phone": "9000000000"}},  # stale number on Google!
    today="2026-12-23",
)
print("TRUTH PACK score:", pack.score, "|", pack.grade)
print("Conflicts:", pack.conflicts)
print("Unknowns (AI must not guess):", pack.unknowns)
print("Checksum:", pack.checksum)
print()
print(pack.faq_text)
print()
plan = trust_seed_plan(business="Example Stores",
                       customer_label="new customer, from the neighbourhood",
                       basket_amount=240, owner_cap=100, consent=True,
                       season="Spring New Year festival")
print("FIRST TRUST:", json.dumps(plan.as_dict(), ensure_ascii=False, indent=2))
