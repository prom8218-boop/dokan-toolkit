"""Quote, AI audit and review reply in one small flow (fictional data)."""
from dokan_toolkit import ai_answer_audit, quote_packet, review_reply

shop = {
    "name": "Example Lodge", "phone": "9876543210",
    "address": "Sea Beach Road", "hours": "8am-10pm", "holiday": "none",
    "services": [{"name": "Double room", "price_min": 1499, "price_max": 1999}],
    "policies": {"advance": "50 percent", "cancellation": "free 48 hours before"},
    "languages": ["english", "hindi"],
    "verified_on": "2026-12-20", "valid_until": "2027-01-31",
}

quote = quote_packet(
    business="Example Lodge", customer_label="Guest",
    items=[{"name": "Double room", "qty": 1, "unit_price": 1499, "gst_rate": 12}],
    upi_vpa="myshop@okhdfcbank",
    policies={"cancellation": "free 48 hours before"})
print(quote.whatsapp_text)
print("Advance link:", quote.upi_link)

audit = ai_answer_audit(shop)
print("\nAsk AI these questions:")
for question in audit.question_sheet:
    print("-", question)

reply = review_reply(business="Example Lodge", rating=5,
                     review_text="Clean room and helpful staff",
                     reviewer_name="Alex Smith")
print("\nReview reply draft:", reply.reply_text)
