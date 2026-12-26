"""Hotel invoice with mixed GST rates (illustrative rates only)."""
from dokan_toolkit import invoice_totals

invoice = invoice_totals([
    {"name": "Double room (2 nights)", "quantity": 2, "unit_price": 1499,
     "gst_rate_percent": 12},
    {"name": "Breakfast", "quantity": 2, "unit_price": 250,
     "gst_rate_percent": 5},
])
print(invoice.as_dict())
