# Deep research v0.4 — all agents, future AI + sociology (23 Dec 2026)

Three parallel research agents: (1) global AI commerce / GEO-AEO,
(2) India WhatsApp / UPI / voice / DPDP / Google Maps AI,
(3) sociology / trust / open-source adoption. They converged:

> Meta Business AI, Google Ask Maps / AI Mode and ChatGPT already answer
> *about* a small business. The shop does not need another chatbot.
> It needs **one dated, contradiction-free truth source** feeding every
> AI surface, an explicit **unknowns list** so AI says "ask the owner"
> instead of guessing — and, on the human side, a designed **first
> trust moment**, because people adopt through trust, status,
> belonging and word of mouth, not feature lists.

## Proven (with sources)

- **AI local discovery is real, trust still verified by humans.**
  BrightLocal 2026 (1,002 US adults — not an India figure): 45% used AI
  for local recommendations, 88% of AI users fact-checked.
  https://www.brightlocal.com/research/lcrs-ai-trust/
- **Google AI = core Search + Business Profile; llms.txt is not used by
  Google Search** (Google's own AI optimisation guide). We keep
  `llms_txt()` as an optional export, never a ranking claim.
  https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- **Agentic checkout is platform-controlled and retreated in-chat**
  (OpenAI/Stripe ACP Sep 2025 → discovery shift Mar 2026; Google UCP
  Jan 2026, eligible-merchant limited). Practical extreme for a dokan:
  agent prepares, human confirms, business remains seller.
  https://openai.com/index/buy-it-in-chatgpt/
- **WhatsApp Business AI launched in India** (Meta, 15 May 2026), all
  native Indian languages, learns from profile/catalogue; Meta cites
  Kantar: 91% of online adults in India chat with a business weekly.
  https://about.fb.com/news/2026/05/introducing-business-ai-on-whatsapp-for-small-businesses-in-india.md
- **Google Ask Maps launched India + US** (12 Mar 2026), conversational
  answers over 300M+ places/reviews.
  https://blog.google/intl/en-in/products/explore-communicate/ask-anything-about-any-place-on-maps-with-gemini/
- **DPDP main duties from 13 May 2027** (Rules notified Nov 2025):
  notice, consent, withdrawal, erasure. Phone list ≠ free marketing.
  https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2190655&lang=1&reg=3
- **MSME AI adoption is tiny** (PayNearby: 7% exploring AI; CMR: 84%
  unclear value, 81% security concern). Simplicity + visible money/time
  saved in English beats model size.
  https://www.businessworld.in/article/only-7-msmes-using-ai-despite-broad-smartphone-upi-adoption-561271
- **First small credit builds loyalty more than discount** (Mumbai small-shop
  study, 26 shops / 750k transactions: first loan revisit 74%→92%,
  equal-cost discount +4%; repayment raised shopkeeper trust 17%→~70%).
  Caveat: working-paper summary, one context — verify locally, and note
  its bias warning (shared religion raised credit chance), which is why
  our implementation is anti-profiling by design.
  https://wheelerblog.london.edu/between-trust-and-trade-on-informal-credit-networks-in-india-2/
- **Weak ties spread new things; close ties convince** (Granovetter
  1973). Adoption needs bridge people: club, supplier, teacher,
  market committee — not 10 close friends.
  https://smg.media.mit.edu/classes/library/granovetter.weak.ties/granovetter.html
- **GitHub stars are social proof/bookmark, not use.** Track first
  successful run, real issues, repeat use. No fake stars, ever.
  https://homepages.dcc.ufmg.br/~mtov/pub/2018-jss-github-stars.pdf

## Built from that (v0.4)

| Function | What it does |
| --- | --- |
| `truth_pack()` | One dated truth source: score, unknowns (AI must not guess), conflict detector across website/Google/WhatsApp copies, stale-price flag, FAQ from given facts only, WhatsApp catalogue rows, GBP checklist, read-only agent manifest (payments/booking disabled), optional llms.txt, SHA-256 checksum |
| `trust_seed_plan()` | First Trust: first-trust credit seed — consent-only, owner-capped, interest/late-fee 0, max 2 gentle reminders, Respect Receipt + referral only after repayment, religion/caste/gender fields ignored + flagged, log fields so owner verifies locally |

## Honest boundaries

- No ranking/sales guarantee. West Bengal conversion lift from GEO/AEO
  is **not proven**; readiness + correctness is the claim.
- No autonomous payment/booking, no scraping AI answers, no fake
  reviews, no bulk messaging. Human approves everything.
- Next candidates: `quote_packet()` (human-approved quote + checksum),
  `ai_answer_audit()` (manual AI-answer check sheet), `bridge_finder()`
  (weak-tie adoption), consent+credit+UPI ledger (DPDP-ready).
- Adoption metric: 10 real users, 3 returning in week 2 — not stars.
