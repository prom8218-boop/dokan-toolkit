"""People Engine demo: one hotel, one morning, one next action."""

import json
from datetime import date

from dokan_toolkit import credit_reminder, next_best_action, tone_check

plan = next_best_action(
    {
        "phone_visible": True,
        "whatsapp_visible": True,
        "photos": 3,
        "reviews": 6,
        "rating": 4.6,
    },
    business_type="hotel",
    on=date(2026, 12, 1),
)
print(json.dumps(plan, indent=2, ensure_ascii=False))
print()
print(credit_reminder("Alex Smith", 1250, 45, language="english",
                    shop_name="Example Lodge").message)
print()
print(json.dumps(
    tone_check("HURRY!!! LAST CHANCE!!! BUY NOW ONLY TODAY!!!").as_dict(),
    indent=2, ensure_ascii=False,
))
