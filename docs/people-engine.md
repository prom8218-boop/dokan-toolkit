# People Engine — sociology first, software second

Anyone can build a WhatsApp-link generator. That is not why a customer
chooses one dokan over another.

A local customer asks, mostly without words:

1. **Trust kora jay?** Can I trust these people?
2. **Is the name known in the neighbourhood?** Do people like me already go there?
3. **Sohaj to?** Is it easy, or will I feel foolish asking?
4. **Dam ta lukano keno?** Why is the price hidden?
5. **Amar messagey kotha bolbe?** Will they speak my language, with respect?
6. **Is the timing right?** Is this the right season/moment for my family?

People Engine (`dokan_toolkit.people`) turns those questions into small,
offline, explainable checks. No black box, no tracking, no API key.

## The ideas behind it

| Human force | What it means in a neighbourhood market | Module |
| --- | --- | --- |
| Social capital (Putnam) | Reputation and relationships are the shop's real capital | `trust_audit()` |
| Weak ties (Granovetter) | New customers come through acquaintances, reviews, shares — not only close friends | `trust_audit()` reviews/photos |
| Satisficing (Simon) | People pick the first option that feels easy and safe | `friction_audit()` |
| Choice overload | Too many options freeze a family decision | `price_psychology()` |
| Anchoring & framing | The first/middle price shapes what "fair" feels like | `price_psychology()` |
| Social calendar | Festivals, weddings, salary week, school, monsoon move demand | `season_windows()` |
| Reciprocity & face | Polite credit reminders collect money *and* keep the family | `credit_reminder()` |
| Respect / tone | Pressure and shouting repel; greeting and thanks open doors | `tone_check()` |
| One next step | Owners need "what should I do today?", not fifty charts | `next_best_action()` |

These are heuristics inspired by behavioural science and Indian local
life — starting points for a human decision, not guarantees and not
academic claims about any individual customer.

## Hard ethical rules (in the code, not just in this doc)

- **No fake anything:** no fake reviews, fake MRP discounts, fake scarcity.
  `price_psychology()` actively warns on a fake-discount pattern.
- **No shame:** `credit_reminder()` never threatens, never shames, and says
  to send privately, once.
- **No profiling:** nothing here uses religion, caste, gender, age or any
  protected trait. Only business facts and behaviour the owner supplies.
- **Explainable:** every score lists strengths, missing items and fixes,
  so the owner can disagree.
- **Offline & private:** no network, no customer data leaves the machine.

## Quick taste

```python
from datetime import date
from dokan_toolkit import next_best_action, credit_reminder, tone_check

next_best_action(
    {"phone_visible": True, "whatsapp_visible": True, "photos": 3,
     "reviews": 6, "rating": 4.6},
    business_type="hotel", on=date(2026, 12, 1),
)
# -> trust score/grade, ONE action for today, this week's actions,
#    and upcoming seasons (Christmas-New Year travel, salary week, ...)

credit_reminder("Alex Smith", 1250, 45, language="english")
tone_check("HURRY!!! LAST CHANCE!!! BUY NOW!!!")   # -> pushy/harmful, with why
```

CLI: `dokan trust`, `dokan friction`, `dokan season`, `dokan tone`,
`dokan credit`, `dokan price`.

## Extreme roadmap

- **v0.2 (this release) — People Engine:** trust, friction, seasons,
  tone, credit ladder, honest price psychology, one-next-action synthesis.
- **v0.3 — message layer:** community-contributed the customer's language/Hinglish/
  English message templates (greeting, booking, review request, dues),
  each tone-checked; festival greetings with movable-date confirmation.
- **v0.4 — Neighbourhood benchmarks (opt-in, anonymous):** owners may share only
  aggregate scores (never customer data) so a salon in Digha can see
  "shops like mine usually fix photos first". Local-first; sharing is
  explicit, revocable, and off by default.
- **v0.5 — Bring-your-own AI:** optional plug-in for a local LLM or the
  owner's own API key to draft replies in their voice — always passed
  through `tone_check()`, always human-approved before sending. The
  library itself stays zero-dependency and offline by default.
- **v1.0 — Dokan OS:** one weekly page for the owner: trust score,
  season coming, dues to remind politely, reviews to answer, one post
  to publish. the customer's language first, English second.

The moat is not the code. The moat is understanding how trust actually
moves through a neighbourhood, a family WhatsApp group and a festival calendar —
and encoding that respectfully, in the open, for free.
