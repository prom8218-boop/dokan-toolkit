# dokan-toolkit — Go port

**Status: VERIFIED.** The conformance test in this directory was run
against `../../conformance/fixtures.json` on a real Go toolchain and
passed every case, including the error cases.

- Toolchain used: `go version go1.27.5 linux/amd64`
  (`~/workspace/tools/go/bin/go`, not on `PATH` on the build machine;
  the module itself declares `go 1.21` and uses only the standard
  library)
- Verified on: 2026-12-23
- Fixture cases: **37/37 passed**
  (normalize_phone 9, whatsapp_link 5, upi_link 7, gst_breakdown 7,
  slugify 5, tone_check 4)
- `go vet ./...`: clean
- `go run ./cmd/example`: runs and prints the expected links/values

## Verify it yourself

From this directory (`ports/go/`), with any Go ≥ 1.21 on your `PATH`:

```sh
go vet ./...
go test ./... -v
go run ./cmd/example
```

On the machine where this port was verified, Go lives outside `PATH`,
so the exact commands were:

```sh
~/workspace/tools/go/bin/go vet ./...
~/workspace/tools/go/bin/go test ./... -v
~/workspace/tools/go/bin/go run ./cmd/example
```

## API

Package `dokan`, standard library only, no network, no API keys.

| Function | What it does |
|---|---|
| `NormalizePhone(phone string) (string, error)` | 10-digit Indian mobile, or error |
| `WhatsAppLink(phone, message string) (string, error)` | `https://wa.me/91...` link, space `%20`, `/` kept |
| `UPILink(vpa, payeeName, amount, note string) (string, error)` | `upi://pay?...` link, space `+`; `amount == ""` means no fixed amount |
| `GSTBreakdown(amount, ratePercent string, inclusive bool) (GstBreakdown, error)` | base/GST/total/CGST/SGST as two-decimal strings |
| `Slugify(text string) (string, error)` | lowercase ASCII slug, or error if nothing slug-able |
| `ToneCheck(message string) (ToneReport, error)` | exact score + grade, warnings, suggestions |

Money is integer paise internally (decimal inputs are parsed as exact
rationals and rounded ROUND_HALF_UP to paise) — no binary floating
point touches a final amount.

## Ethics

Offline link builders only: a customer taps the WhatsApp/UPI link and
approves in their own app. This package never sends a message, never
touches money or credentials, and contains no fake-review, fake-price
or scarcity helpers.

## Known limitation: slugify ASCII folding

The Python core slugifies with full Unicode NFKD normalisation. Go's
standard library has no NFKD and `golang.org/x/text` was not available
offline, so this port folds Latin-1 and common Latin Extended-A
accented letters with a manual table (`é -> e`, `ü -> u`, `ë -> e`,
`æ -> ae`, `ß -> ss`, ...) and drops combining marks, which also
covers decomposed accents. That matches the conformance fixtures, but
characters outside the table — other scripts, symbols, and
compatibility forms such as `①` or `½` — are dropped rather than
NFKD-folded, so results can differ from the Python core for such
input. If `golang.org/x/text` becomes an acceptable dependency, swap
the table for `norm.NFKD` + a mark stripper to remove this limitation.
