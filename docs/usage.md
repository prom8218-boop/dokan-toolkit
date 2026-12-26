# Usage notes

## Phone numbers

`normalize_indian_phone` accepts `98765 43210`, `+91-98765-43210`,
`09876543210` and `919876543210`, and returns the bare 10 digits. Landlines
and non-Indian numbers raise `ValueError` on purpose: a WhatsApp button
pointing at a landline is a broken button.

## WhatsApp links

`whatsapp_link(phone, message)` builds a click-to-chat link. Put it behind
a website button or encode it in a QR code for the counter. The customer
starts the chat, so this is not bulk messaging and needs no WhatsApp
Business API account.

## UPI links

`upi_link(vpa, payee_name, amount, note)` builds a `upi://pay` deep link.
On a phone it opens the customer's UPI app with the payee and amount
filled in; the customer still enters their PIN. Always show the payee name
next to the link/QR so customers can verify before paying.

## GST

`gst_breakdown(amount, rate, inclusive=False)` treats the amount as the
base price. With `inclusive=True` it treats the amount as the final shelf
price and works backwards. CGST/SGST are the intra-state halves and always
add up to the total GST, including odd-paise cases. For inter-state sales
the whole `gst_amount` is IGST.

## EMI

`emi_summary(principal, annual_rate_percent, months)` uses the standard
reducing-balance formula. It is an estimate for quoting instalments, not a
loan offer; banks may add processing fees and rounding differences.

## Maps, slugs and SEO checks

Maps links use Google's documented `api=1` URL format and need no API key.
`seo_check` only flags title/meta lengths that search engines commonly
truncate — it cannot promise rankings.

## LocalBusiness schema

`local_business_json_ld(...)` returns a dict; `json.dumps` it inside a
`<script type="application/ld+json">` tag. Only fields you pass are
included, so the markup never invents an address, phone number or hours.

## Invoice totals (mixed GST rates)

```python
from dokan_toolkit import invoice_totals

invoice = invoice_totals([
    {"name": "Double room", "quantity": 2, "unit_price": 1499,
     "gst_rate_percent": 12},
    {"name": "Breakfast", "quantity": 2, "unit_price": 250,
     "gst_rate_percent": 5},
])  # inter_state=True reports IGST instead of CGST/SGST
print(invoice.grand_total)
```

Rates above are illustrative. This helper does arithmetic only; confirm the
correct GST rate and place of supply for your business before invoicing.
See `examples/invoice_totals.py`.


### Worked example: salon invoice

A salon bill with two services at different illustrative GST rates:

```python
from dokan_toolkit import invoice_totals

invoice = invoice_totals([
    {"name": "Haircut", "quantity": 1, "unit_price": 600,
     "gst_rate_percent": 18},
    {"name": "Facial", "quantity": 1, "unit_price": 1200,
     "gst_rate_percent": 5},
])
print(invoice.grand_total)  # 1968.00
```

The arithmetic is 600 plus 18 percent GST (108) for the haircut, and 1200 plus 5 percent GST (60) for the facial, giving a grand total of 1968.00. Rates are illustrative only; confirm the correct GST rate and place of supply for your business before invoicing.
