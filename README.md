# dokan-toolkit

[![CI](https://github.com/prom8218-boop/dokan-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/prom8218-boop/dokan-toolkit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

Free, zero-dependency helpers that help customers trust, enquire and buy from small local businesses in India.

**Try it:** open [docs/demo/index.html](docs/demo/index.html) in a browser - offline, no sign-up. Live tools using the same ideas: [altools.in/tools](https://altools.in/tools).
All documentation, examples and messages are in English.

Anyone can generate a WhatsApp link. A customer still chooses the shop
they **trust**, in the season their family needs it, in clear
English, without friction. So dokan-toolkit has these layers:

1. **Truth + Trust (v0.4)** — `truth_pack()`: one dated, conflict-checked
   truth source feeding Google/WhatsApp/website/AI agents, with an
   unknowns list so AI says "ask the owner" instead of guessing price;
   `trust_seed_plan()`: First Trust, a consent-only first-trust credit
   seed (interest-free, anti-profiling, Respect Receipt on repayment).
   See [docs/deep-research-v04.md](docs/deep-research-v04.md).
2. **People Engine** — sociology-first, explainable checks: trust audit,
   enquiry friction, festival/salary seasons, polite credit
   reminders, message tone, honest price psychology, and one
   "what should I do today?" next action. See [docs/people-engine.md](docs/people-engine.md).
3. **Closing tools (v0.7)** - `quote_packet()` turns an enquiry into a
   priced quote with advance UPI link; `ai_answer_audit()` proves what
   AI answers wrong about the shop; `review_reply()` drafts honest
   review replies. Demo: [docs/demo/index.html](docs/demo/index.html).
4. **Future layer** - `agent_readiness()`, `detect_intent()`,
   `consent_message()` and `llms_txt()` for AI-agent surfaces.
5. **Daily helpers** — the links and maths: WhatsApp/UPI, GST/EMI,
   Maps, SEO, LocalBusiness schema.

*Free and open source. Made in India, useful anywhere.*

## What it does

| People Engine | Use |
| --- | --- |
| `trust_audit()` | How trustworthy the shop looks: name, photos, reviews, visible price, owner face |
| `friction_audit()` | How hard it is to enquire/buy: steps, reply time, hidden price, language |
| `season_windows()` | Festival, wedding, monsoon, Christmas travel, salary week — by business type |
| `tone_check()` | Pressure/shouting/shame detection for customer messages |
| `credit_reminder()` | Polite ledger dues ladder in English |
| `price_psychology()` | Choice overload, charm vs round pricing, fake-MRP warning |
| `next_best_action()` | Trust + friction + season -> ONE action for today |

| Closing tool | Use |
| --- | --- |
| `quote_packet()` | Priced quote, GST, advance, WhatsApp text, UPI link; blocked if item or price is unverified |
| `ai_answer_audit()` | 10-question sheet plus wrong-fact and guessed-unknown detection from pasted AI answers |
| `review_reply()` | Honest Google review reply draft, theme detection, move-offline guardrails |
| `google_review_link()` | Review request link without incentives or gating |

| Helper | Use |
| --- | --- |
| `whatsapp_link()` | `wa.me` click-to-chat link with a prefilled message for a website button or QR standee |
| `upi_link()` | `upi://pay` payment link for an invoice or website |
| `gst_breakdown()` | Base + GST + CGST/SGST split, inclusive or exclusive |
| `invoice_totals()` | Mixed-GST invoice lines, CGST/SGST or IGST totals (arithmetic only, not tax advice) |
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

whatsapp_link("+91 98765 43210", "Hello, is a room available?")
# 'https://wa.me/919876543210?text=Hello%2C%20is%20a%20room%20available%3F'

upi_link("myshop@okhdfcbank", "My Shop", 499, "Invoice 12")
# 'upi://pay?pa=myshop%40okhdfcbank&pn=My+Shop&am=499.00&cu=INR&tn=Invoice+12'

gst_breakdown(1180, 18, inclusive=True).as_dict()
# {'base_amount': '1000.00', 'gst_amount': '180.00', 'total_amount': '1180.00',
#  'rate_percent': '18', 'cgst': '90.00', 'sgst': '90.00'}
```

## Quick start (command line)

```bash
dokan whatsapp 9876543210 --message "Hello, is a room available?"
dokan upi myshop@okhdfcbank --name "My Shop" --amount 499 --note "Invoice 12"
dokan gst 1180 --rate 18 --inclusive
dokan emi 100000 --rate 12 --months 12
dokan maps "Example Lodge, Digha" --directions --mode two-wheeler
dokan slug "Best Hotel in Digha! 2026"
dokan seo "Best Family Hotel in Digha Near Sea Beach" --description "..."
dokan schema "Example Lodge" --type LodgingBusiness --phone 9876543210 --locality Digha
dokan trust --photos 3 --reviews 6 --rating 4.6 --whatsapp --phone
dokan season --type hotel
dokan tone "Hello, prices start at ₹1,499. Thank you!"
dokan credit "Alex Smith" 1250 --days 45 --language english
dokan price 499 999 1499
```

See [`examples/`](examples/) for a small end-to-end script and
[`docs/usage.md`](docs/usage.md) for notes on each helper.

## All programming languages (v0.5 polyglot layer)

The same six helpers — phone normalise, WhatsApp link, UPI link,
GST breakdown, slugify, tone check — in every major language, judged
by one shared 37-case contract
([`conformance/fixtures.json`](conformance/fixtures.json)) so no port
can drift from the Python core.

- **Verified 37/37 on a real toolchain:** Python, JavaScript,
  TypeScript, Go, C, C++
- **Staged (code + test written, toolchain not on this machine,
  never run yet):** Rust, Java, Kotlin, C#/.NET, Swift, PHP, Ruby

What each language is *for* — website widget, Android app, Windows
software, WordPress shops, fast native tool — is in
[`docs/language-matrix.md`](docs/language-matrix.md), ordered by
client/income use first. Ports live in [`ports/`](ports/), each with
its own README, example and conformance test.

## Development

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

No third-party packages are needed to run the library or the tests.

## Project status and maintainer

dokan-toolkit is an early-stage, actively maintained MIT project by
Sankar Bar ([@prom8218-boop](https://github.com/prom8218-boop)), built for
small local businesses in India that need trustworthy, low-cost digital
helpers without accounts, tracking or paid APIs.

Current evidence, stated plainly:

- Public repository with CI, an offline demo, examples and documentation.
- 84 Python unit tests passing locally; CI runs the test suite on
  Python 3.10-3.13.
- A shared 37-case conformance contract for language ports.
- No claim of large-scale adoption yet: real-user feedback and packaging
  are the next milestones, alongside the roadmap below.

If you use dokan-toolkit in a shop, hotel, clinic or client project,
please open an issue describing the use case. Honest usage reports help
prioritise fixes and documentation.

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Good first contributions: documentation improvements, more Indian
address/state helpers, or invoice-total examples. Please keep the
zero-dependency, offline, no-spam rules.

## Roadmap

- [x] People Engine v0.2: trust, friction, seasons, tone, credit, price psychology
- [x] Future layer v0.3: agent readiness, message intent, consent, llms.txt
- [x] Truth + Trust v0.4: truth_pack conflict/stale/unknowns + trust_seed_plan (First Trust)
- [x] Closing tools v0.7: quote packet, AI answer audit, review replies, offline demo
- [x] English-only v0.6: all text, examples and fixtures in English
- [x] Polyglot v0.5: JS/TS/Go/C/C++ verified 37/37; Rust/Java/Kotlin/C#/Swift/PHP/Ruby staged
- [ ] Message layer: English message templates, tone-checked
- [ ] Neighbourhood benchmarks: opt-in, anonymous aggregate scores only (off by default)
- [ ] Bring-your-own AI: optional local-LLM/own-key drafting, human-approved
- [x] Invoice line-item totals with mixed GST rates (v0.8)
- [ ] Full English documentation site
- [ ] PyPI release once the API settles

Full reasoning: [docs/people-engine.md](docs/people-engine.md).

## License

[MIT](LICENSE) — free to use in commercial projects.
