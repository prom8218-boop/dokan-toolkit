# dokan-toolkit

[![CI](https://github.com/prom8218-boop/dokan-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/prom8218-boop/dokan-toolkit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

Free, zero-dependency Python helpers for small local businesses in India —
the small calculations and links a shop, hotel, salon or clinic needs every
day, without a paid SaaS tool.

*দোকান মানে shop. Made in West Bengal, useful anywhere in India.*

## What it does

| Helper | Use |
| --- | --- |
| `whatsapp_link()` | `wa.me` click-to-chat link with a prefilled message for a website button or QR standee |
| `upi_link()` | `upi://pay` payment link for an invoice or website |
| `gst_breakdown()` | Base + GST + CGST/SGST split, inclusive or exclusive |
| `emi_summary()` | Monthly EMI, total payment and total interest |
| `google_maps_search_link()` / `google_maps_directions_link()` | "Find us" and "Get directions" links |
| `slugify()` / `seo_check()` | Clean URL slugs and title/meta length checks |
| `local_business_json_ld()` | schema.org `LocalBusiness` JSON-LD for a shop website |

Everything is offline and deterministic: no API keys, no network calls, no
tracking. The WhatsApp and UPI helpers only build links — the customer
always taps and approves in their own app. This library never sends
messages and never touches money.

## Install

```bash
pip install git+https://github.com/prom8218-boop/dokan-toolkit.git
```

Or clone and run from source:

```bash
git clone https://github.com/prom8218-boop/dokan-toolkit.git
cd dokan-toolkit
PYTHONPATH=src python -m dokan_toolkit --help
```

## Quick start (Python)

```python
from dokan_toolkit import gst_breakdown, upi_link, whatsapp_link

whatsapp_link("+91 98765 43210", "Namaskar, room khali ache?")
# 'https://wa.me/919876543210?text=Namaskar%2C%20room%20khali%20ache%3F'

upi_link("myshop@okhdfcbank", "My Shop", 499, "Invoice 12")
# 'upi://pay?pa=myshop%40okhdfcbank&pn=My+Shop&am=499.00&cu=INR&tn=Invoice+12'

gst_breakdown(1180, 18, inclusive=True).as_dict()
# {'base_amount': '1000.00', 'gst_amount': '180.00', 'total_amount': '1180.00',
#  'rate_percent': '18', 'cgst': '90.00', 'sgst': '90.00'}
```

## Quick start (command line)

```bash
dokan whatsapp 9876543210 --message "Namaskar, room khali ache?"
dokan upi myshop@okhdfcbank --name "My Shop" --amount 499 --note "Invoice 12"
dokan gst 1180 --rate 18 --inclusive
dokan emi 100000 --rate 12 --months 12
dokan maps "Example Lodge, Digha" --directions --mode two-wheeler
dokan slug "Best Hotel in Digha! 2026"
dokan seo "Best Family Hotel in Digha Near Sea Beach" --description "..."
dokan schema "Example Lodge" --type LodgingBusiness --phone 9876543210 --locality Digha
```

See [`examples/`](examples/) for a small end-to-end script and
[`docs/usage.md`](docs/usage.md) for notes on each helper.

## Development

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

No third-party packages are needed to run the library or the tests.

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Good first contributions: a Bengali/Hindi README translation, more Indian
address/state helpers, or invoice-total examples. Please keep the
zero-dependency, offline, no-spam rules.

## Roadmap

- [ ] Invoice line-item totals with mixed GST rates
- [ ] Bengali and Hindi documentation
- [ ] QR-code *text* payload helpers (rendering stays with the caller)
- [ ] PyPI release once the API settles

## License

[MIT](LICENSE) — free to use in commercial projects.
