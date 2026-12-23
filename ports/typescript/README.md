# dokan-toolkit — TypeScript port

**Status: verified.** The conformance suite was run against
`../../conformance/fixtures.json` on Node **v24.22.1** (built-in type
stripping, no compiler, no install) and passed **37/37** cases
(normalize_phone 9, whatsapp_link 5, upi_link 7, gst_breakdown 7,
slugify 5, tone_check 4), including every error case.

Zero dependencies, offline only. Link builders only — this library
never sends a message and never touches money; the customer taps and
approves in their own app. No fake reviews/prices/scarcity, no
secrets, no network.

## Run

```sh
cd ports/typescript
node conformance.test.ts   # conformance: 37/37 passed
node example.ts
# or: npm test / npm run example  (no install needed — no dependencies)
```

Requires Node >= 22.6 for direct `.ts` execution via type stripping
(verified on Node v24.22.1). Only erasable type syntax is used
(annotations, interfaces, type aliases, `as` casts — no enums, no
parameter properties), so the same files also compile unchanged with
`tsc` or run under Bun/tsx. Note: type *checking* with `tsc` was not
run here (no compiler installed); the verified claim is that Node
executes the port and every conformance case passes. For `tsc`
checking of the test/example, `@types/node` would be needed for the
`node:` imports — `dokan.ts` itself has no Node-specific imports.

## Use

```ts
import {
  normalizePhone, whatsappLink, upiLink,
  gstBreakdown, slugify, toneCheck,
} from "./dokan.ts";
import type { GstBreakdown, ToneReport } from "./dokan.ts";

normalizePhone("+91-98765-43210");            // "9876543210"
whatsappLink("98765 43210", "Hello, is a room available?");
// "https://wa.me/919876543210?text=Hello%2C%20is%20a%20room%20available%3F"
upiLink("myshop@okhdfcbank", "My Shop", "499", "Invoice 12");
// "upi://pay?pa=myshop%40okhdfcbank&pn=My+Shop&am=499.00&cu=INR&tn=Invoice+12"
const gst: GstBreakdown = gstBreakdown("1180", "18", { inclusive: true });
// { baseAmount: "1000.00", gstAmount: "180.00", totalAmount: "1180.00",
//   cgst: "90.00", sgst: "90.00" }
slugify("Digha Lodge — Sea Facing Room!");    // "digha-lodge-sea-facing-room"
const tone: ToneReport = toneCheck("Hello, the room price is 1500 rupees. Thank you!");
// { score: 100, grade: "warm", warnings: [], suggestions: [] }
```

Exported types: `DecimalInput`, `GstBreakdown`, `GstOptions`,
`ToneGrade`, `ToneReport`. Snake-case aliases matching the Python
core (`normalize_phone`, `whatsapp_link`, `upi_link`,
`gst_breakdown`, `tone_check`) are also exported.

## Notes

- Money is integer paise (`BigInt`) parsed from decimal strings with
  ROUND_HALF_UP — binary floating point never decides a final paise
  value. Pass amounts as strings (`"499.50"`) for exactness; numbers
  are accepted via `String(value)`.
- Encoding is byte-exact with Python's `urllib`: WhatsApp text uses
  `%20` for space and keeps `/`; UPI values use `+` for space and
  keep `*`.
- Invalid input throws an `Error` (bad phone, bad VPA, amount with
  more than two decimal places, empty slug/message, …) — it never
  guesses.
- `toneCheck` returns the exact score + grade from the shared
  fixtures, plus human-readable `warnings`/`suggestions`.

MIT licensed, same as the rest of dokan-toolkit.
