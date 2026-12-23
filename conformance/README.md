# Conformance spec — one behaviour, every language

`fixtures.json` is the shared contract for all dokan-toolkit ports.
It was generated from the Python core (the source of truth) and covers:

- `normalize_phone` — Indian mobile normalisation (+91 / 0 / spaces, errors)
- `whatsapp_link` — wa.me link, exact percent-encoding (space `%20`, `/` kept)
- `upi_link` — upi://pay link, exact form-encoding (space `+`), amount rules
- `gst_breakdown` — decimal money, ROUND_HALF_UP paise, CGST/SGST halves
- `slugify` — NFKD, ASCII-fold, hyphen runs
- `tone_check` — People Engine subset: exact score + grade
  (warning wording may be localised per language)

Encoding/rounding rules are written inside `fixtures.json`
(`encoding_rules`) so a port author needs nothing else.

## Rules for a port

1. Offline only. No network, no API keys, no tracking.
2. Link builders only — never send a message, never touch money.
   The customer taps and approves in their own app.
3. No fake reviews/prices/scarcity, no shame/threat wording helpers.
4. Error cases in the fixtures must raise/return an error, not guess.
5. A port is **verified** only when its test runner has actually run
   against `fixtures.json` on a real toolchain and passed every case.
   Otherwise it is **staged** and must say so in its README.
6. Money must not use binary floating point for the final paise
   result — use integer paise or a decimal type.

## Adding a language

Copy the layout of an existing port under `ports/<language>/`:
library file(s), `example.*`, a conformance test that reads
`../../conformance/fixtures.json`, and a README stating
verified/staged status, toolchain + version used, and exact
test command.
