# Language matrix — ki ki kora jabe (what each language unlocks)

One behaviour, every language. All ports implement the same six
functions (`normalize_phone`, `whatsapp_link`, `upi_link`,
`gst_breakdown`, `slugify`, `tone_check`) and are judged by the same
37-case contract in [`conformance/fixtures.json`](../conformance/fixtures.json).

**Verified** = the port's own test runner actually ran on a real
toolchain here and passed 37/37. **Staged** = code + test written and
eye-checked, but no toolchain on this machine, so it has never run —
it must not be called "working" until its verify command passes.

Priority is income/client use first, not collecting languages for show.

| Priority | Language | Best use for dokan-toolkit / Sankar | Status | Product it unlocks |
| --- | --- | --- | --- | --- |
| 1 | **JavaScript** | Client websites, browser tools, altools.in widgets | ✅ Verified 37/37 (Node 24) | WhatsApp/UPI/GST tool live on a customer's website — sellable today |
| 1 | **Python** (core) | AI/ML, automation, Jarvis, server scripts, audits | ✅ Verified (65 tests) | Truth/trust audits, lead tools, the full Manush Engine |
| 2 | **PHP** | WordPress/WooCommerce shop sites — most local-business sites | 🟡 Staged (no PHP here) | Drop-in WhatsApp button + UPI link for WordPress clients |
| 2 | **TypeScript** | Bigger web apps, safer client code | ✅ Verified 37/37 (Node 24; `tsc` check not run) | Customer web-app work with typed, maintainable code |
| 3 | **Kotlin** | Android app — customers live on Android | 🟡 Staged (no JDK/kotlinc) | "Dokan app" for shop owners: links, GST, tone check on phone |
| 3 | **Go** | Fast server/API, single-binary offline tool | ✅ Verified 37/37 (Go 1.27) | One-file dokan API/tool that runs anywhere, no install |
| 4 | **C# / .NET** | Windows PC software, Jarvis-side desktop, enterprise | 🟡 Staged (no dotnet) | Windows dokan software for PC-using shops |
| 4 | **Java** | Enterprise, bank/govt-style systems, older Android | 🟡 Staged (no JDK) | Credibility + entry to Java-shop client work |
| 5 | **Swift** | iPhone/iPad app | 🟡 Staged (no swiftc) | Premium-customer iOS version of the dokan app |
| 5 | **Rust** | Very fast, memory-safe native tool | 🟡 Staged (no cargo) | Tiny safe offline/pendrive tool later |
| 6 | **C** | Old/weak PCs, embedded, tiny native tool | ✅ Verified 37/37 (gcc 13, ASan/UBSan) | Runs on almost any machine, zero dependencies |
| 6 | **C++** | Native desktop speed, Jarvis-adjacent tooling | ✅ Verified 37/37 (g++ 13, ASan/UBSan) | Fast Windows/desktop helper |
| 7 | **Ruby** | Rails web apps, startups | 🟡 Staged (no ruby) | Completeness for Rails shops; lowest local priority |

## Honest limits

- Ports cover the six contract functions only. The deeper layers
  (Manush Engine audits, truth_pack, trust_seed) are Python-only for
  now; porting them is future work, language by language, by demand.
- Go/Rust/C/C++/PHP slugify uses a Latin accent-fold table (no full
  Unicode NFKD in their stdlib/offline deps) — documented per port.
- Staged ports were algorithm-checked against the fixtures, but
  simulation is not compilation. First real run may still find a
  typo; that is exactly why they are labelled staged.
- No port sends messages or touches money. Links only; the customer
  taps and approves. Offline, no keys, no tracking, no fake
  reviews/prices — in every language.

## Verify commands

Each `ports/<language>/README.md` has the exact command and the
toolchain version used (verified) or needed (staged).
