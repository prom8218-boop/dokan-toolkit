# Changelog

## [Unreleased]

## 0.8.0 - 2026-12-26

- `invoice_totals()` - mixed-GST invoice line totals with CGST/SGST or IGST,
  inclusive-price lines, worked hotel example and tests (arithmetic only,
  not tax advice)
- `TokenBucketLimiter` - free local rate limiting for enquiry forms
- README: project status/maintainer evidence and altools.in live-tools link

## 0.7.0 - 2026-12-23

Closing tools, from a four-part missing-feature audit.

- `quote_packet()` - priced quote with mixed GST, advance rounding,
  WhatsApp-ready text and UPI advance link; blocked for unverified
  items or stale prices
- `ai_answer_audit()` - 10-question sheet and deterministic wrong-fact
  / guessed-unknown detection from manually pasted AI answers
- `review_reply()`, `google_review_link()`, `review_request_message()`
  - honest review drafts with anti-gating guardrails
- Offline black-and-gold demo at `docs/demo/index.html`
- CI now covers install, CLI and verified language ports; PR template,
  code of conduct, CODEOWNERS, editorconfig, dependabot and version
  drift check added
- English residue in Truth Pack FAQ removed

## 0.6.0 — 2026-12-23

English-only release. All user-facing text, documentation, examples,
CLI help, code comments and test fixtures are now in English.

- People Engine (renamed module, docs and example)
- `credit_reminder()` with English templates; CLI command `dokan credit`
- English intent detection, consent message and tone word lists
- English conformance fixtures across every language port

## 0.5.0 — 2026-12-23

Polyglot layer. One shared
37-case conformance contract (`conformance/fixtures.json`, generated
from the Python core) and a port per major language under `ports/`.
Docs: `docs/language-matrix.md` (possibility matrix, income-first).

- Verified 37/37 on real toolchains: JavaScript + TypeScript
  (Node 24), Go (1.27, vet clean), C + C++ (gcc/g++ 13,
  -Wall -Wextra -Werror, ASan/UBSan clean)
- Staged, honestly labelled not-verified (no toolchain here):
  Rust, Java, Kotlin, C#/.NET, Swift, PHP, Ruby — each with example,
  conformance test and exact future verify command
- Contract catch during integration: UPI `*` is percent-encoded
  (`%2A`) by the Python core; fixture rule corrected, a `*` case
  added (36 -> 37 cases), every port fixed and re-verified
- Python core unchanged except version; 65 tests pass

## 0.4.0 — 2026-12-23

Truth + Trust, from 3-agent deep research (global AI commerce,
India WhatsApp/DPDP, sociology/adoption). Docs: `docs/deep-research-v04.md`.

- `truth_pack()` — one dated truth source for Google/WhatsApp/website/AI
  agents: score, unknowns (AI must not guess), cross-surface conflict
  detector, stale-price flag, FAQ from given facts only, WhatsApp
  catalogue rows, GBP checklist, read-only agent manifest with payments
  and booking confirmation disabled, checksum
- `trust_seed_plan()` — First Trust first-trust credit seed: consent-only,
  owner-capped, interest/late-fee 0, max 2 gentle reminders, Respect
  Receipt + referral only after repayment, anti-profiling bias guard
- Example: `examples/truth_and_trust.py`

## 0.3.0 — 2026-12-23

Future layer from deep research (AI agents, WhatsApp commerce,
clear language, DPDP consent, social capital):

- `agent_readiness()` — can AI search/agents understand and book the shop?
- `detect_intent()` — English enquiry routing + polite draft
- `consent_message()` — DPDP opt-in with easy STOP
- `llms_txt()` — machine-readable shop summary, no invented facts
- Docs: `docs/future-research.md`

## 0.2.0 — 2026-12-23

People Engine: sociology-first layer. Anyone can make a link generator;
this release encodes why a customer actually chooses a local shop.

- `trust_audit()` — social-capital score with ordered fixes
- `friction_audit()` — enquiry ease: steps, reply time, hidden price, language
- `season_windows()` — Festival/wedding/monsoon/Christmas/salary-week demand windows
- `tone_check()` — pressure, shouting and shame detection for messages
- `credit_reminder()` — polite ledger dues ladder (English)
- `price_psychology()` — choice overload + fake-MRP warning
- `next_best_action()` — one action for today, not fifty charts
- CLI: `dokan trust|friction|season|tone|credit|price`
- Docs: `docs/people-engine.md`; example: `examples/people_engine.py`
- Hard rules in code: no fake reviews/discounts, no shaming, no profiling

## 0.1.0 — 2026-12-23

First public release.

- Indian mobile-number normalisation and WhatsApp click-to-chat links
- UPI `upi://pay` payment-link builder
- GST breakdown (inclusive/exclusive, CGST/SGST split) with `Decimal` rounding
- Reducing-balance EMI summary
- Google Maps search/directions links, URL slugs, SEO length checker
- schema.org `LocalBusiness` JSON-LD generator
- `dokan` command-line interface covering every helper
- Unit tests and GitHub Actions CI (Python 3.10–3.12)

[Unreleased]: https://github.com/prom8218-boop/dokan-toolkit/compare/v0.8.0...HEAD
