# dokan-toolkit — Ruby port

> **Status: STAGED — NOT VERIFIED.**
> This port was written against `../../conformance/fixtures.json`
> on a machine with no Ruby toolchain, so the conformance test has
> **never been run**. Do not treat it as passing until the commands
> below have been executed on a real Ruby 3+ install and the test
> prints all checks passed.

Offline ethical helpers for Indian small businesses: Indian mobile
normalisation, WhatsApp click-to-chat links, UPI payment links,
GST breakdown (integer paise, ROUND_HALF_UP, CGST/SGST), URL
slugs, and a customer-message tone check.

## Verify it (future, on a machine with Ruby)

From the repository root:

```sh
ruby -v                              # need Ruby 3+
ruby ports/ruby/test_conformance.rb  # asserts every fixture case, incl. errors
ruby ports/ruby/example.rb           # prints sample links/numbers
```

The test reads `../../conformance/fixtures.json` via the stdlib
`json` library, prints `Ruby conformance: X/Y checks passed`, and
exits non-zero on any failure. Only a full pass on a real
toolchain moves this port from staged to verified (see
`../../conformance/README.md`).

## Use

Standard library only — no gems. Copy `lib/dokan.rb` into your
project (or `require_relative` it) and call the module methods on
`Dokan`:

```ruby
require_relative 'lib/dokan'

Dokan.normalize_phone('+91-98765-43210')            # "9876543210"
Dokan.whatsapp_link('9876543210', 'Hello!')      # https://wa.me/91...
Dokan.upi_link('myshop@okhdfcbank', 'My Shop', '499', 'Invoice 12')
Dokan.gst_breakdown('1180', '18', inclusive: true)  # Hash, 2dp String amounts
Dokan.slugify('Digha Lodge — Sea Facing Room!')     # "digha-lodge-sea-facing-room"
Dokan.tone_check('Hello, the price is 1500 rupees. Thank you!') # { score:, grade:, ... }
```

Invalid input raises `ArgumentError` — the library never guesses.
Money is integer paise internally; amounts are passed and returned
as decimal strings, never floats. Slugify uses
`String#unicode_normalize(:nfkd)` plus ASCII encode with
replacement, matching the Python core: a title with no Latin
letters or digits (e.g. local only) raises.

In a Rails/Sinatra shop site, drop `lib/dokan.rb` into `lib/`,
require it, and render the WhatsApp/UPI links behind buttons on
product, invoice, or thank-you pages — the customer still approves
payment in their own UPI app.

## Ethics

- Offline only. No network, no API keys, no tracking, no secrets.
- Link builders only — never sends a message, never touches money.
  The customer taps and approves in their own app.
- No fake reviews/prices/scarcity, no shame/threat wording helpers;
  the tone check exists to catch exactly that.
