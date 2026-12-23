"""Build every link a small shop page needs. Fictional data only.

Run:  PYTHONPATH=src python examples/shop_page_links.py
"""

import json

from dokan_toolkit import (
    google_maps_directions_link,
    gst_breakdown,
    local_business_json_ld,
    upi_link,
    whatsapp_link,
)

SHOP = "Example Lodge"
PHONE = "98765 43210"  # fictional

print("WhatsApp :", whatsapp_link(PHONE, "Hello, is a room available?"))
print("Directions:", google_maps_directions_link("Example Lodge, Digha"))
print("Pay advance:", upi_link("examplelodge@okhdfcbank", SHOP, 500, "Room advance"))
print("GST split :", gst_breakdown(1180, 18, inclusive=True).as_dict())
print(
    "JSON-LD   :",
    json.dumps(
        local_business_json_ld(
            SHOP,
            business_type="LodgingBusiness",
            phone=PHONE,
            locality="Digha",
            region="West Bengal",
        ),
        ensure_ascii=False,
    ),
)
