# dokan-toolkit — Swift port

> **Status: STAGED — NOT VERIFIED.**
> This port was written and eye-checked twice against
> `../../conformance/fixtures.json`, but it has **not** been compiled or
> run: the machine it was written on has no Swift toolchain (`swift` /
> `swiftc` absent) and nothing was installed to check it. Do not treat
> it as passing until the verify commands below have actually been run
> on a real Swift toolchain and `swift test` passes every case. If a
> case fails there, the fixtures (and the Python core) are right and
> this port is wrong — please fix the port.

Offline ethical helpers for Indian small businesses, matching the shared
contract in `../../conformance/fixtures.json` (generated from the Python
core, the source of truth).

## What is here

SwiftPM layout, **no dependencies** (Foundation only):

| Path | Purpose |
| --- | --- |
| `Package.swift` | Package manifest (swift-tools 5.9): `Dokan` library, `DokanExample` executable, `DokanTests` test target |
| `Sources/Dokan/Dokan.swift` | The library: `Dokan.normalizePhone`, `whatsAppLink`, `upiLink`, `gstBreakdown`, `slugify`, `toneCheck` (Swift camelCase spellings of the contract's `NormalizePhone` / `WhatsAppLink` / `UpiLink` / `GstBreakdown` / `Slugify` / `ToneCheck`) |
| `Sources/DokanExample/main.swift` | Example program |
| `Tests/DokanTests/DokanTests.swift` | Conformance suite (XCTest, Foundation `JSONSerialization`, reads `../../conformance/fixtures.json` via a path derived from `#filePath`) |

The conformance test is **XCTest**, chosen over a plain executable
harness because it is the standard SwiftPM route: `swift test` is the
one verify command on macOS and Linux alike.

No network, no API keys, no tracking.

## Verify (future, on a machine with a Swift toolchain)

```sh
cd ports/swift
swift --version        # record the version when verifying
swift build            # compile check (library + example)
swift run DokanExample # example output
swift test             # every fixture case; must pass all
```

Only after that run passes every case may this README's status change to
verified, recording the toolchain version used.

## Using it in an iOS/macOS app

Add this folder as a local Swift package (Xcode: *File → Add Package
Dependencies → Add Local…*, select `ports/swift`) and `import Dokan`.
The library target uses Foundation only, so it works in iOS and macOS
apps; the example executable and the tests are for the host machine and
are not part of the app. Nothing in the library touches the network —
opening a generated `wa.me` / `upi://` link is the app's (and the
customer's) choice.

## Behaviour notes

- **Money:** integer paise (`Int64`) end to end, never binary floating
  point. Amounts are plain decimal strings (`"499"`, `"10.50"`, no
  exponent notation) parsed with integer arithmetic; the GST rate is an
  exact rational. `gstBreakdown(amount:ratePercent:inclusive:)` rounds
  ROUND_HALF_UP to paise; CGST is `round_half_up(gst/2)`, SGST the
  remainder, so halves always add up. Results expose paise values plus
  2dp text (`baseText`, `gstText`, …).
- **WhatsApp encoding:** message trimmed, then percent-encoded UTF-8
  with unreserved `A-Za-z0-9_.-~` and `/` left as-is, space = `%20`
  (never `+`).
- **UPI encoding:** `upi://pay?pa=&pn=[&am=<2dp>&cu=INR][&tn=]` in that
  order, values form-encoded: space = `+`, unreserved `A-Za-z0-9_.-~`
  and `*` left as-is, everything else `%XX` uppercase hex UTF-8.
  Amount must be > 0 with at most 2 decimal places.
- **Slugify:** Unicode NFKD via `NSString`
  `decomposedStringWithCompatibilityMapping` (canonical mapping alone
  would miss ligatures NFKD folds; diacritic folding is deliberately not
  used, as it folds some letters NFKD drops), drop non-ASCII,
  lowercase, collapse each run of non `[a-z0-9]` to one `-`, trim `-`.
  Empty result throws `DokanError`.
- **ToneCheck:** exact score + grade per the fixtures contract
  (caps/exclamation/pressure/shame/greeting/length rules); warning
  wording matches the Python core.
- **Errors:** invalid input throws `DokanError.invalid` (never guesses).

## Ethics

Link builders only — this code never sends a message and never touches
money. The customer taps the link and approves in their own WhatsApp /
UPI app. No fake reviews, prices or scarcity, and no shame/threat
wording helpers. No secrets, no network calls.
