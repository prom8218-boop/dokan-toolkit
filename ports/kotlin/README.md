# dokan-toolkit — Kotlin port

> **Status: STAGED / NOT VERIFIED.**
> This port was written on a machine with no JDK, `kotlinc`, Gradle
> or Maven installed, and nothing was installed to check it. The code
> is Kotlin-standard-library-only (plus `java.text.Normalizer`) and
> was eye-checked against `../../conformance/fixtures.json`, but it
> has **never been compiled or run**. Do not claim it passes until a
> maintainer runs the commands below on a real Kotlin/JVM toolchain
> and every conformance case passes. Only then should this banner be
> replaced with "verified" plus the toolchain versions used (see
> `../../conformance/README.md`, rule 5).

Offline ethical helpers for Indian small businesses: Indian mobile
normalisation, WhatsApp `wa.me` links, UPI `upi://pay` links, GST
breakdown (CGST/SGST), slugify, and a message tone check. Link
builders only — nothing is sent, no money is touched, no network
calls, no API keys, no fake reviews/prices/scarcity.

## Layout

```
src/main/kotlin/dokan/Dokan.kt            library (object Dokan + data classes)
src/main/kotlin/dokan/Example.kt          runnable example
src/test/kotlin/dokan/ConformanceTest.kt  plain main-based test harness
```

Package is `dokan` (not `in.dokan`: `in` is a Kotlin keyword and
would need backticks everywhere). No JUnit and no other
dependencies: the conformance harness is a plain `main` that reads
`../../conformance/fixtures.json` with a small hand-written JSON
parser included in the same file, checks every case exactly
(including error cases), prints `conformance: N passed, M failed`,
and exits non-zero on any failure.

## API (`dokan.Dokan`)

| Function | Notes |
|---|---|
| `normalizePhone(phone: String): String` | 10-digit Indian mobile or `IllegalArgumentException` |
| `whatsappLink(phone: String, message: String = ""): String` | space `%20`, `/` kept, UTF-8 percent-encoding |
| `upiLink(vpa: String, payeeName: String, amount: String? = null, note: String = ""): String` | space `+`, max 2dp amount |
| `gstBreakdown(amount: String, ratePercent: String, inclusive: Boolean): GstBreakdown` | integer paise in `Long`, ROUND_HALF_UP, 2dp string fields |
| `slugify(text: String): String` | NFKD ASCII-fold via `java.text.Normalizer` |
| `toneCheck(message: String): ToneReport` | exact score + grade |

Money never uses binary floating point: amounts are parsed from
decimal strings into integer paise, the GST rate is kept as an exact
fraction, and intermediate overflow throws `ArithmeticException`
instead of silently producing a wrong amount.

## Verify (future maintainer, needs JDK 17+ and kotlinc)

From this directory (`ports/kotlin`):

```sh
kotlinc \
  src/main/kotlin/dokan/Dokan.kt \
  src/main/kotlin/dokan/Example.kt \
  src/test/kotlin/dokan/ConformanceTest.kt \
  -include-runtime -d dokan.jar

java -cp dokan.jar dokan.ConformanceTestKt ../../conformance/fixtures.json
# expected: conformance: 68 passed, 0 failed   (exit code 0;
# 37 fixture cases, GST/tone cases check several fields each)

java -cp dokan.jar dokan.ExampleKt
```

The fixture path argument may be omitted when running from
`ports/kotlin` (it defaults to `../../conformance/fixtures.json`).
Sources and fixtures contain local and accented text; if your
platform default charset is not UTF-8, add
`-J-Dfile.encoding=UTF-8` to the `kotlinc` command and
`-Dfile.encoding=UTF-8` to the `java` commands.

If everything passes, update the banner above to verified, record
the exact versions (`kotlinc -version`, `java -version`) used, and
remove the build output (`dokan.jar`) before committing. If
anything fails, fix the port — never edit the fixtures to match a
port; the Python core is the source of truth.
