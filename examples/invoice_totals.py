"""Clinic invoice with mixed GST rates (illustrative rates only)."""
from dokan_toolkit import invoice_totals

invoice = invoice_totals([
    {
        "name": "Consultation",
        "quantity": 1,
        "unit_price": 1000,
        "gst_rate_percent": 18,
    },
    {
        "name": "Health product",
        "quantity": 2,
        "unit_price": 500,
        "gst_rate_percent": 5,
    },
])

print(invoice.as_dict())
