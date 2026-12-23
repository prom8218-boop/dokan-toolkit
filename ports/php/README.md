# dokan-toolkit — PHP port

> **Status: STAGED — NOT VERIFIED.**
> This port was written against `../../conformance/fixtures.json`
> on a machine with no PHP toolchain, so the conformance test has
> **never been run**. Do not treat it as passing until the commands
> below have been executed on a real PHP 8.1+ install and the test
> prints all checks passed.

Offline ethical helpers for Indian small businesses: Indian mobile
normalisation, WhatsApp click-to-chat links, UPI payment links,
GST breakdown (integer paise, ROUND_HALF_UP, CGST/SGST), URL
slugs, and a customer-message tone check.

## Verify it (future, on a machine with PHP)

From the repository root:

```sh
php -v                              # need PHP 8.1+
php ports/php/test_conformance.php  # asserts every fixture case, incl. errors
php ports/php/example.php           # prints sample links/numbers
```

The test reads `../../conformance/fixtures.json`, prints
`PHP conformance: X/Y checks passed`, and exits non-zero on any
failure. Only a full pass on a real toolchain moves this port from
staged to verified (see `../../conformance/README.md`).

## Use

Standard library only — no Composer packages. Copy `src/Dokan.php`
into your project (or require it directly) and call the static
methods on `DokanToolkit\Dokan`:

```php
<?php
declare(strict_types=1);

require __DIR__ . '/src/Dokan.php';

use DokanToolkit\Dokan;

Dokan::normalizePhone('+91-98765-43210');          // "9876543210"
Dokan::whatsappLink('9876543210', 'Hello!');    // https://wa.me/91...
Dokan::upiLink('myshop@okhdfcbank', 'My Shop', '499', 'Invoice 12');
Dokan::gstBreakdown('1180', '18', inclusive: true); // 2dp string amounts
Dokan::slugify('Digha Lodge — Sea Facing Room!');   // digha-lodge-sea-facing-room
Dokan::toneCheck('Hello, the price is 1500 rupees. Thank you!'); // score + grade
```

Invalid input throws `InvalidArgumentException` — the library
never guesses. Money is integer paise internally; amounts are
passed and returned as decimal strings, never floats.

### Slugify limitation

PHP has no guaranteed `intl` transliterator or `iconv`, so slugify
folds Latin-1 and common Latin Extended-A accented letters with a
manual map (`é→e`, `ü→u`, `ñ→n`; letters with no NFKD
decomposition such as `ß`, `æ`, `ø` are dropped, matching the
Python core) and drops all other non-ASCII. local/Devanagari/CJK
titles therefore raise instead of producing a slug — same as the
Python core. Compatibility characters (fullwidth forms, ligatures)
are dropped rather than folded; that is the one known divergence
from full NFKD.

## WordPress / WooCommerce shops

This port exists mainly for the huge number of Indian small shops
running WordPress/WooCommerce:

- `require_once` `src/Dokan.php` from a small custom plugin or a
  child theme's `functions.php` (keep the file outside the theme so
  theme updates don't wipe it).
- Put a WhatsApp button on product pages:
  `Dokan::whatsappLink($shopPhone, 'Hello, is this product available?')`,
  and a UPI pay link/QR target on the thank-you page or invoice
  email with `Dokan::upiLink(...)`.
- Always escape on output the WordPress way — `esc_url()` for the
  links, `esc_html()` for names/amounts — even though the builders
  percent-encode their parameters.
- Use `gstBreakdown()` for invoice GST lines and `slugify()` for
  product/page slugs; run `toneCheck()` over broadcast copy before
  posting it.
- Nothing here hooks into checkout or payment gateways: the
  customer still approves payment in their own UPI app.

## Ethics

- Offline only. No network, no API keys, no tracking, no secrets.
- Link builders only — never sends a message, never touches money.
  The customer taps and approves in their own app.
- No fake reviews/prices/scarcity, no shame/threat wording helpers;
  the tone check exists to catch exactly that.
