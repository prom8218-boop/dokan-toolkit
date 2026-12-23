# dokan-toolkit — C#/.NET port

> **Status: STAGED — NOT VERIFIED.**
> This port was written and eye-checked twice against
> `../../conformance/fixtures.json`, but it has **not** been compiled or
> run: the machine it was written on has no `dotnet` SDK and nothing was
> installed to check it. Do not treat it as passing until the verify
> commands below have actually been run on a real .NET 8 SDK and the
> conformance harness exits 0. If a case fails there, the fixtures (and
> the Python core) are right and this port is wrong — please fix the port.

Offline ethical helpers for Indian small businesses, matching the shared
contract in `../../conformance/fixtures.json` (generated from the Python
core, the source of truth).

## What is here

| File | Purpose |
| --- | --- |
| `Dokan.cs` | The library: `DokanToolkit.Dokan` with `NormalizePhone`, `WhatsAppLink`, `UpiLink`, `GstBreakdown`, `Slugify`, `ToneCheck` |
| `Program.cs` | Example program (also dispatches `--conformance`) |
| `Conformance.cs` | Plain-console conformance harness, `System.Text.Json`, reads `../../conformance/fixtures.json` |
| `Dokan.csproj` | .NET 8 console project, **no NuGet packages** — restore needs nothing beyond the SDK |

Standard library only. No network, no API keys, no tracking.

## Verify (future, on a machine with the .NET 8 SDK)

```sh
cd ports/csharp
dotnet --version            # expect 8.x
dotnet build                # compile check
dotnet run                  # example output
dotnet run -- --conformance # every fixture case; exit 0 only if all pass
```

The harness resolves `../../conformance/fixtures.json` relative to the
working directory first, then by walking up from the executable, and
also accepts an explicit path:
`dotnet run -- --conformance ../../conformance/fixtures.json`.

Only after that run passes every case may this README's status change to
verified, recording the SDK version used.

## Behaviour notes

- **Money:** `System.Decimal`, never binary floating point.
  `GstBreakdown(amount, ratePercent, inclusive)` rounds ROUND_HALF_UP to
  paise (`MidpointRounding.AwayFromZero` — identical here because
  amounts/rates are validated non-negative). CGST is
  `round_half_up(gst/2)`, SGST is the remainder, so halves always add up.
- **WhatsApp encoding:** message trimmed, then percent-encoded UTF-8
  with unreserved `A-Za-z0-9_.-~` and `/` left as-is, space = `%20`
  (never `+`).
- **UPI encoding:** `upi://pay?pa=&pn=[&am=<2dp>&cu=INR][&tn=]` in that
  order, values form-encoded: space = `+`, unreserved `A-Za-z0-9_.-~`
  and `*` left as-is, everything else `%XX` uppercase hex UTF-8.
  Amount must be > 0 with at most 2 decimal places.
- **Slugify:** Unicode NFKD (`.NET` `NormalizationForm.FormKD`, the
  compatibility form — plain `FormD` would miss ligatures NFKD folds),
  drop non-ASCII, lowercase, collapse each run of non `[a-z0-9]` to one
  `-`, trim `-`. Empty result throws `ArgumentException`.
- **ToneCheck:** exact score + grade per the fixtures contract
  (caps/exclamation/pressure/shame/greeting/length rules); warning
  wording matches the Python core.
- **Errors:** invalid input throws `ArgumentException` (never guesses).

## Ethics

Link builders only — this code never sends a message and never touches
money. The customer taps the link and approves in their own WhatsApp /
UPI app. No fake reviews, prices or scarcity, and no shame/threat
wording helpers. No secrets, no network calls.
