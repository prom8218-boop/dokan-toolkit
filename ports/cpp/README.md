# dokan-toolkit — C++17 port

**Status: verified.** The conformance test was run against
`../../conformance/fixtures.json` on a real toolchain and passed
every case: **37/37**.

Offline, ethical helpers for Indian small businesses: phone
normalisation, WhatsApp / UPI link builders, GST breakdown,
slugify and a People Engine tone check. Link builders only —
nothing sends a message or touches money; the customer taps and
approves in their own app. No network, no API keys, no fake
reviews/prices/scarcity.

## Files

| File | What |
| --- | --- |
| `dokan.hpp` / `dokan.cpp` | The library (C++17, `namespace dokan`, no external dependencies) |
| `example.cpp` | Small usage example |
| `test_conformance.cpp` | Runs all 37 fixture cases, prints pass count |
| `gen_cases.py` | Generates `cases.h` from `../../conformance/fixtures.json` |
| `cases.h` | Generated case table (committed so cases are readable without Python) |
| `Makefile` | `make test`, `make example`, `make clean` |

C++ has no JSON in its standard library, so instead of a
hand-written JSON parser the test uses a generated case table: the
Makefile runs `gen_cases.py` before every test build, so the table
can never silently drift from the shared fixtures.

## Build & test

```sh
make test      # regenerate cases, build with ASan+UBSan, run
make example   # build and run the example
```

Verified with G++ 13.3.0 (`g++ -std=c++17 -O2 -Wall -Wextra
-Werror -fsanitize=address,undefined`): **37/37 passed**,
sanitizers clean. Also compiled and run with Clang 23.1.8 as C++17 (without
sanitizers — this environment has no `clang++` driver/ASan
runtime): 37/37 passed.

To use the library in your own program, copy `dokan.hpp` +
`dokan.cpp` and compile them in; there is nothing extra to link.

## API sketch

```cpp
#include "dokan.hpp"

std::string phone = dokan::normalize_phone("+91-98765-43210");
std::string wa = dokan::whatsapp_link(phone, "Hello, is a room available?");
std::string upi = dokan::upi_link("digha.lodge@okaxis", "Digha Lodge",
                                  "1500", "Room booking advance");

dokan::GstBreakdown gst = dokan::gst_breakdown("1500", "12", true);
// gst.base_paise, gst.gst_paise, gst.cgst_paise, ... (integer paise)
// gst.base_amount() == "1339.29", gst.cgst() == "80.36", ...

std::string slug = dokan::slugify("Digha Lodge — Sea Facing Room!");
dokan::ToneReport tone =
    dokan::tone_check("Hello, the room price is 1500 rupees. Thank you!");
// tone.score == 100, tone.grade == "warm"
```

Invalid input (the fixture error cases) throws
`std::invalid_argument`. The UPI amount is a
`std::optional<std::string>`; omit it for a no-amount link.

## Notes & limitations

- **Money** is integer paise (`std::int64_t`); decimal strings are
  parsed exactly and rounded ROUND_HALF_UP — no binary floating
  point. Plain decimal strings only (no exponent notation); up to
  15 integer and 9 fraction digits. Intermediate products use
  `__int128` (GCC/Clang on 64-bit targets).
- **Encoding** follows the fixtures exactly: WhatsApp keeps `/`
  and encodes space as `%20`; UPI form-encodes space as `+` and
  keeps `*`.
- **Slugify** decodes UTF-8 and folds Latin-1 plus common Latin
  Extended-A accents to ASCII (`é`→`e`, `ü`→`u`, `ë`→`e`, …),
  fullwidth forms and a few ligatures included. It is a documented
  subset of full Unicode NFKD: other non-ASCII (local,
  Devanagari, `æ`, `ß`, `ø`, …) is dropped, matching the Python
  core's NFKD + ASCII-drop for those characters.
- **Tone check** matches words by ASCII-case-insensitive substring
  search and counts ASCII letters for the caps rule (the Python
  core counts Unicode letters); message length counts UTF-8
  codepoints. Score and grade match the fixtures exactly.
- Trimming removes ASCII whitespace (the Python core also trims
  Unicode whitespace).
