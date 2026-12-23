# dokan-toolkit — Java port

> **Status: STAGED / NOT VERIFIED.**
> This port was written on a machine with no JDK, Gradle or Maven
> installed, and nothing was installed to check it. The code is
> standard-library-only Java 17+ and was eye-checked against
> `../../conformance/fixtures.json`, but it has **never been compiled
> or run**. Do not claim it passes until a maintainer runs the
> commands below on a real JDK and every conformance case passes.
> Only then should this banner be replaced with "verified" plus the
> JDK version used (see `../../conformance/README.md`, rule 5).

Offline ethical helpers for Indian small businesses: Indian mobile
normalisation, WhatsApp `wa.me` links, UPI `upi://pay` links, GST
breakdown (CGST/SGST), slugify, and a message tone check. Link
builders only — nothing is sent, no money is touched, no network
calls, no API keys, no fake reviews/prices/scarcity.

## Layout

```
src/main/java/in/dokan/Dokan.java            library (all functions)
src/main/java/in/dokan/Example.java          runnable example
src/test/java/in/dokan/ConformanceTest.java  plain main-based test harness
```

No JUnit and no other dependencies: the conformance harness is a
plain `main` that reads `../../conformance/fixtures.json` with a
small hand-written JSON parser included in the same file, checks
every case exactly (including error cases), prints
`conformance: N passed, M failed`, and exits non-zero on any failure.

## API (`in.dokan.Dokan`, all static)

| Function | Notes |
|---|---|
| `normalizePhone(String)` | 10-digit Indian mobile or `IllegalArgumentException` |
| `whatsappLink(String phone, String message)` | space `%20`, `/` kept, UTF-8 percent-encoding |
| `upiLink(String vpa, String payeeName, String amount, String note)` | space `+`, amount `null` = no amount, max 2dp |
| `gstBreakdown(String amount, String ratePercent, boolean inclusive)` | `BigDecimal`, ROUND_HALF_UP paise, returns `GstBreakdown` record of 2dp strings |
| `slugify(String)` | NFKD ASCII-fold via `java.text.Normalizer` |
| `toneCheck(String)` | exact score + grade, returns `ToneReport` record |

## Verify (future maintainer, needs JDK 17+)

From this directory (`ports/java`):

```sh
javac -encoding UTF-8 -d out \
  src/main/java/in/dokan/Dokan.java \
  src/main/java/in/dokan/Example.java \
  src/test/java/in/dokan/ConformanceTest.java

java -cp out in.dokan.ConformanceTest ../../conformance/fixtures.json
# expected: conformance: 68 passed, 0 failed   (exit code 0;
# 37 fixture cases, GST/tone cases check several fields each)

java -cp out in.dokan.Example
```

The fixture path argument may be omitted when running from
`ports/java` (it defaults to `../../conformance/fixtures.json`).
`-encoding UTF-8` matters: sources and fixtures contain local and
accented text.

If everything passes, update the banner above to verified, record
the exact JDK (`java -version`) used, and remove the build output
(`out/`) before committing. If anything fails, fix the port — never
edit the fixtures to match a port; the Python core is the source of
truth.
