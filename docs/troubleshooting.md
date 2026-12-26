# Troubleshooting

Use this guide when a dokan-toolkit helper returns `None`, rejects input you expected it to accept, or produces a link, amount, or schedule that does not match your calculation. The examples in the [usage guide](usage.md) are the quickest way to confirm that your installation is working.

## Start with a known example

1. Run one example from the usage guide without changing it.
2. If it fails, note your Python version, dokan-toolkit version or commit, operating system, and the full error message.
3. If it works, change one value at a time until the problem appears. Keep the smallest failing example for your report.

## Phone numbers and WhatsApp links

- Include the country code for Indian mobile numbers, or use a complete number in the format shown in the usage guide.
- Remove spaces, brackets, and other formatting only after checking whether the helper accepts them. Formatting differences are a common reason for a `None` result.
- For WhatsApp links, check that the phone number is valid first, then check the message text. Special characters in the message must be encoded in the final link.
- Never post a real customer phone number in a public issue. Replace it with a fictional number that has the same format.

## UPI, GST, and EMI results

- Check amounts in the unit the helper expects. A value in rupees and a value in paise differ by a factor of 100.
- For GST, confirm whether your amount includes tax or excludes tax before comparing the result with an invoice.
- For EMI schedules, check the principal, annual interest rate, and number of months separately. Rounding can make the final instalment differ slightly from the earlier ones.
- For UPI links, confirm the payee address, amount, and note as separate values before opening the link in a payment app.

## Validation and schema errors

- Read the first validation error and fix that field before changing the rest of the record.
- Check for values sent as text where a number is expected, and for missing fields that your own system treats as optional.
- Compare your record with the relevant example in the `examples` folder, field by field.

## Reporting a problem

Open an issue with the smallest example that reproduces the problem, the result you expected, the result you received, and your Python and dokan-toolkit versions. Remove real phone numbers, payment addresses, tax identifiers, and customer details before posting.
