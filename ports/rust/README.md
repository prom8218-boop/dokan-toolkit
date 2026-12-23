# dokan-toolkit — Rust port

**Status: STAGED / NOT VERIFIED.** There is no Rust toolchain
(`rustc`/`cargo`) on the machine where this port was written, and
nothing was installed to get one. The code has **not** been compiled
or run yet. It was written carefully against the shared contract and
reviewed by eye, and the embedded conformance tables were checked
string-by-string against `../../conformance/fixtures.json`, but per
the conformance rules a port is verified only when its test runner
has actually run on a real toolchain — that has not happened for
Rust yet. Do not treat this port as verified until the commands
below pass.

## Verify it later

With any stable Rust toolchain (edition 2021) installed, from this
directory (`ports/rust/`):

```sh
cargo test
cargo run --example example
```

Expected: 7 tests pass — one per function
(normalize_phone 9 cases, whatsapp_link 5, upi_link 7,
gst_breakdown 7, slugify 5, tone_check 4) plus a case-count test —
covering all **37 fixture cases**, including error cases. Once that
passes, update this README to VERIFIED with the `rustc --version`
used and the date.

## Conformance test approach

The Rust standard library has no JSON parser and this crate takes no
external dependencies (std-only, offline), so
`tests/conformance.rs` does not read `fixtures.json` at test time.
Instead it embeds case tables generated from
`conformance/fixtures.json` version 1.0 on 2026-12-23. If the
fixtures change, regenerate those tables (a `None` expected output
means the call must return an error).

## API

Crate `dokan-toolkit`, library `dokan_toolkit`, standard library
only, no network, no API keys. Every fallible function returns
`dokan_toolkit::Result<T>` with a plain-language `Error`.

| Function | What it does |
|---|---|
| `normalize_phone(phone: &str) -> Result<String>` | 10-digit Indian mobile, or error |
| `whatsapp_link(phone: &str, message: &str) -> Result<String>` | `https://wa.me/91...` link, space `%20`, `/` kept |
| `upi_link(vpa: &str, payee_name: &str, amount: Option<&str>, note: &str) -> Result<String>` | `upi://pay?...` link, space `+`; `None` amount means no fixed amount |
| `gst_breakdown(amount: &str, rate_percent: &str, inclusive: bool) -> Result<GstBreakdown>` | base/GST/total/CGST/SGST as two-decimal strings |
| `slugify(text: &str) -> Result<String>` | lowercase ASCII slug, or error if nothing slug-able |
| `tone_check(message: &str) -> Result<ToneReport>` | exact score + grade, warnings, suggestions |

Money is integer paise internally (decimal inputs are parsed as exact
rationals over `i128` and rounded ROUND_HALF_UP to paise) — no binary
floating point touches a final amount.

## Ethics

Offline link builders only: a customer taps the WhatsApp/UPI link and
approves in their own app. This crate never sends a message, never
touches money or credentials, and contains no fake-review, fake-price
or scarcity helpers.

## Known limitation: slugify ASCII folding

The Python core slugifies with full Unicode NFKD normalisation. The
Rust standard library has no NFKD and this crate takes no external
dependencies, so Latin-1 and common Latin Extended-A accented letters
are folded with a manual table (`é -> e`, `ü -> u`, `ë -> e`,
`æ -> ae`, `ß -> ss`, ...) and combining marks are dropped, which
also covers decomposed accents. That covers the conformance fixtures,
but characters outside the table — other scripts, symbols, and
compatibility forms such as `①` or `½` — are dropped rather than
NFKD-folded, so results can differ from the Python core for such
input.
