"""Manush Engine: sociology-first, explainable helpers for local business.

"Manush" means *people*. A neighbourhood shop does not run on links and
invoices alone; it runs on trust (biswas), reputation in the para, regular
customers, festival seasons, polite credit (baki/khata) relationships and
the language people actually speak at home.

This module turns those human forces into small, offline, deterministic
checks. It is deliberately *not* a black-box AI and it has hard ethical
rules baked in:

* no fake reviews, fake discounts or fake scarcity;
* no shaming or threatening credit reminders;
* no profiling by religion, caste, gender or any protected trait —
  only behaviour and business facts the owner supplies;
* every score explains *why*, so the owner can disagree with it.

Everything here is a heuristic starting point for a human decision,
not a prediction guarantee.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

__all__ = [
    "BakiReminder",
    "FrictionReport",
    "SeasonWindow",
    "ToneReport",
    "TrustReport",
    "baki_reminder",
    "friction_audit",
    "next_best_action",
    "price_psychology",
    "season_windows",
    "tone_check",
    "trust_audit",
]


# --------------------------------------------------------------------------
# 1. Trust audit — social capital, made visible
# --------------------------------------------------------------------------

# Weights sum to 100. The ordering is the sociology: in a local market,
# "can I find you, reach you, and see that neighbours already trust you?"
# beats any advertisement.
_TRUST_WEIGHTS = {
    "name_consistent": 10,   # same name on board, Google, WhatsApp, bill
    "phone_visible": 8,
    "whatsapp_visible": 8,
    "address_clear": 8,      # landmark included, not just a pin
    "hours_listed": 6,
    "photos": 10,            # real photos, scaled up to 10
    "reviews": 12,           # real reviews, scaled up to 20
    "rating": 8,             # scaled from 3.0 -> 0 to 5.0 -> full
    "owner_replies": 8,      # owner answers reviews/enquiries
    "price_visible": 8,      # hidden price is the #1 local trust killer
    "owner_face": 6,         # a real person, not only a logo
    "years_in_business": 8,  # scaled up to 5 years
}

_TRUST_FIXES = {
    "name_consistent": "Use one exact shop name everywhere: board, Google, WhatsApp, bill.",
    "phone_visible": "Show a tappable phone number on Google and your page.",
    "whatsapp_visible": "Add a WhatsApp button; most local customers ask there first.",
    "address_clear": "Write the address with a landmark people know ('near bus stand').",
    "hours_listed": "List opening hours, including the weekly holiday.",
    "photos": "Add real photos: front board, inside, product/room, owner at work.",
    "reviews": "Ask happy customers for a Google review — never buy or fake one.",
    "rating": "Reply to unhappy reviews calmly and fix the real cause.",
    "owner_replies": "Reply to reviews and enquiries; silence reads as 'shop closed'.",
    "price_visible": "Show starting prices. 'Price janar jonno call korun' loses customers.",
    "owner_face": "Show the owner's real photo; people trust a face, not a logo.",
    "years_in_business": "Say how long you have served the area, if it is true.",
}


@dataclass(frozen=True)
class TrustReport:
    score: int
    grade: str
    strengths: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    next_actions: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "score": self.score,
            "grade": self.grade,
            "strengths": self.strengths,
            "missing": self.missing,
            "next_actions": self.next_actions,
        }


def _scaled(value: float, full_at: float, weight: int) -> float:
    if value <= 0:
        return 0.0
    return weight * min(value / full_at, 1.0)


def trust_audit(profile: dict) -> TrustReport:
    """Score how trustworthy a local business *looks* to a new customer.

    ``profile`` keys (all optional): booleans ``name_consistent``,
    ``phone_visible``, ``whatsapp_visible``, ``address_clear``,
    ``hours_listed``, ``owner_replies``, ``price_visible``, ``owner_face``;
    numbers ``photos``, ``reviews``, ``rating`` (0-5),
    ``years_in_business``.
    """
    if not isinstance(profile, dict):
        raise ValueError("profile must be a dict")
    earned: dict[str, float] = {}
    for key, weight in _TRUST_WEIGHTS.items():
        raw = profile.get(key, False)
        if key == "photos":
            earned[key] = _scaled(float(raw or 0), 10, weight)
        elif key == "reviews":
            earned[key] = _scaled(float(raw or 0), 20, weight)
        elif key == "rating":
            rating = float(raw or 0)
            if rating and not 0 < rating <= 5:
                raise ValueError("rating must be between 0 and 5")
            earned[key] = weight * max(0.0, min((rating - 3.0) / 2.0, 1.0)) if rating else 0.0
        elif key == "years_in_business":
            earned[key] = _scaled(float(raw or 0), 5, weight)
        else:
            earned[key] = float(weight) if raw else 0.0

    score = round(sum(earned.values()))
    grade = (
        "strong" if score >= 80 else
        "growing" if score >= 55 else
        "weak" if score >= 30 else
        "invisible"
    )
    strengths = [k for k, v in earned.items() if v >= _TRUST_WEIGHTS[k] * 0.99]
    # Biggest missing weight first: fix what a customer notices first.
    missing = sorted(
        (k for k, v in earned.items() if v < _TRUST_WEIGHTS[k] * 0.5),
        key=lambda k: -_TRUST_WEIGHTS[k],
    )
    return TrustReport(
        score=score,
        grade=grade,
        strengths=strengths,
        missing=missing,
        next_actions=[_TRUST_FIXES[k] for k in missing[:3]],
    )


# --------------------------------------------------------------------------
# 2. Friction audit — every extra step loses a real human
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class FrictionReport:
    ease_score: int
    grade: str
    problems: list[str] = field(default_factory=list)
    fixes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "ease_score": self.ease_score,
            "grade": self.grade,
            "problems": self.problems,
            "fixes": self.fixes,
        }


def friction_audit(
    *,
    steps_to_enquire: int = 1,
    reply_minutes: int = 15,
    price_visible: bool = False,
    language_match: bool = True,
    payment_options: int = 1,
    form_fields: int = 0,
) -> FrictionReport:
    """How easy is it for an ordinary customer to actually buy/ask?

    Built on a simple behavioural truth: people do not compare ten shops,
    they pick the first one that feels easy and safe (satisficing), and
    every extra step, unanswered hour and hidden price quietly sends
    them to the next shop.
    """
    if steps_to_enquire < 1:
        raise ValueError("steps_to_enquire must be at least 1")
    if reply_minutes < 0 or payment_options < 0 or form_fields < 0:
        raise ValueError("counts cannot be negative")

    score = 100
    problems: list[str] = []
    fixes: list[str] = []

    if steps_to_enquire > 1:
        score -= min(30, (steps_to_enquire - 1) * 10)
        problems.append(f"{steps_to_enquire} steps before a customer can enquire")
        fixes.append("One tap to WhatsApp/call from Google, page and poster QR.")
    if reply_minutes > 60:
        score -= 25
        problems.append(f"Replies take about {reply_minutes} minutes")
        fixes.append("Set a WhatsApp greeting + quick replies; answer within the hour.")
    elif reply_minutes > 15:
        score -= 10
        problems.append(f"Replies take about {reply_minutes} minutes")
        fixes.append("Keep 5 saved quick replies for price, timing, location, booking.")
    if not price_visible:
        score -= 20
        problems.append("No price visible before asking")
        fixes.append("Show 'starting from' prices; bargaining can still happen after.")
    if not language_match:
        score -= 15
        problems.append("Customer language and shop language do not match")
        fixes.append("Reply in the customer's language: Bangla/Banglish, Hindi or English.")
    if payment_options < 2:
        score -= 10
        problems.append("Only one payment option")
        fixes.append("Accept cash + UPI at minimum; say so on the board/page.")
    if form_fields > 4:
        score -= min(20, (form_fields - 4) * 4)
        problems.append(f"Form asks {form_fields} fields")
        fixes.append("Ask name + need + date only; collect the rest in chat.")

    score = max(0, score)
    grade = "easy" if score >= 80 else "okay" if score >= 55 else "hard" if score >= 30 else "blocked"
    return FrictionReport(score, grade, problems, fixes)


# --------------------------------------------------------------------------
# 3. Season windows — the Indian social calendar is the demand calendar
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class SeasonWindow:
    name: str
    starts: str
    ends: str
    why: str
    prepare: str

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "starts": self.starts,
            "ends": self.ends,
            "why": self.why,
            "prepare": self.prepare,
        }


# Month-window seasons (movable festivals are windows, not exact dates —
# always confirm the local calendar). Relevance is by business type.
_SEASONS = [
    # name, start (m,d), end (m,d), types, why, prepare
    ("Poila Boishakh / Bengali New Year", (4, 1), (4, 20),
     {"retail", "sweets", "salon", "restaurant", "hotel"},
     "New clothes, sweets, haal-khata and fresh starts; old dues are settled.",
     "New-year offer post, settle khata politely, fresh stock/photos."),
    ("Summer heat", (3, 15), (6, 15),
     {"ac", "repair", "hotel", "restaurant", "retail"},
     "AC/fridge service rush, cold food, hill/sea trips in school holidays.",
     "Service slots ready, summer menu/room photos, advance booking post."),
    ("Monsoon", (6, 15), (9, 30),
     {"repair", "hotel", "restaurant", "clinic", "retail"},
     "Leaks, damp, illness and fewer walk-ins; home delivery wins.",
     "Rainy-day delivery/WhatsApp order push, waterproofing/repair checks."),
    ("Durga Puja season", (9, 15), (10, 31),
     {"retail", "salon", "restaurant", "hotel", "sweets", "photo"},
     "West Bengal's biggest social season: clothes, food, travel, photos.",
     "Book slots early, Puja packages, extended hours, gift hampers."),
    ("Diwali / Kali Puja season", (10, 15), (11, 20),
     {"retail", "sweets", "salon", "restaurant", "hotel"},
     "Gifting, sweets, home cleaning/painting, family visits.",
     "Gift packs with clear prices, bulk-order WhatsApp list."),
    ("Wedding season", (11, 1), (2, 28),
     {"hotel", "restaurant", "salon", "photo", "retail", "catering"},
     "Halls, rooms, makeup, catering and clothes book months ahead.",
     "Wedding package page, date-check on WhatsApp, advance-booking terms."),
    ("Christmas-New Year travel", (12, 20), (1, 5),
     {"hotel", "restaurant", "photo", "retail"},
     "Sea/hill trips and family outings peak; rooms sell out first.",
     "Room/price post early, date+guest enquiry form, clear cancellation rule."),
    ("School admission / new session", (1, 1), (4, 30),
     {"coaching", "retail", "photo"},
     "Parents search coaching, books, uniforms and photos in this window.",
     "Admission enquiry post, fees visible, trial-class offer if true."),
    ("Eid season (movable — check local calendar)", (1, 1), (12, 31),
     {"retail", "sweets", "restaurant", "salon"},
     "Clothes, sweets and family feasts; exact dates move every year.",
     "Confirm dates locally, then plan stock and greetings respectfully."),
]


def season_windows(
    on: date | None = None,
    business_type: str = "retail",
    *,
    horizon_days: int = 120,
) -> list[SeasonWindow]:
    """Demand seasons starting within the next ``horizon_days``.

    Also adds the two rhythms every local owner feels but rarely plans
    for: salary week (1st-7th) and the weekend.
    """
    on = on or date.today()
    btype = business_type.strip().lower()
    if horizon_days < 1:
        raise ValueError("horizon_days must be positive")
    horizon = on + timedelta(days=horizon_days)
    out: list[SeasonWindow] = []

    for name, (sm, sd), (em, ed), types, why, prepare in _SEASONS:
        if btype not in types and btype != "all":
            continue
        if name.startswith("Eid"):
            continue  # movable; surfaced in docs, never guessed as a date
        for year in (on.year, on.year + 1):
            start = date(year, sm, sd)
            end = date(year + (1 if (em, ed) < (sm, sd) else 0), em, ed)
            if end >= on and start <= horizon:
                out.append(SeasonWindow(name, start.isoformat(), end.isoformat(), why, prepare))
                break

    # Salary week: household cash is freshest in the first week.
    first = on.replace(day=1)
    if on.day > 7:
        first = (first + timedelta(days=32)).replace(day=1)
    if first <= horizon:
        out.append(SeasonWindow(
            "Salary week", first.isoformat(), (first + timedelta(days=6)).isoformat(),
            "Household budgets reset; bigger purchases and dues happen now.",
            "Post big-ticket/service offers before the 1st, not after the 10th.",
        ))
    out.sort(key=lambda w: w.starts)
    return out


# --------------------------------------------------------------------------
# 4. Tone check — respect sells, pressure repels
# --------------------------------------------------------------------------

_PRESSURE_WORDS = (
    "hurry", "last chance", "only today", "offer ends", "buy now",
    "limited offer", "act fast", "jaldi", "taratari",
    "ajkei", "shesh sujog", "miss korben na", "ekhuni kinun",
)
_GREETINGS = ("namaskar", "namaste", "hello", "hi", "assalamu", "salaam", "good morning", "good evening", "dhonnobad", "thank")
_SHAME_WORDS = ("shame", "lojja", "chor", "fraud", "police", "court", "threat", "baje lok")


@dataclass(frozen=True)
class ToneReport:
    score: int
    grade: str
    warnings: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "score": self.score,
            "grade": self.grade,
            "warnings": self.warnings,
            "suggestions": self.suggestions,
        }


def tone_check(message: str) -> ToneReport:
    """Check a customer message for pressure, shouting and missing respect.

    Local customers read tone before price. A message that shouts,
    threatens or pushes like a stranger gets ignored — or screenshotted
    and shared in the para for the wrong reason.
    """
    text = (message or "").strip()
    if not text:
        raise ValueError("message must not be empty")
    low = text.lower()
    score = 100
    warnings: list[str] = []
    suggestions: list[str] = []

    letters = [c for c in text if c.isalpha()]
    caps = sum(1 for c in letters if c.isupper())
    if letters and caps / len(letters) > 0.4 and len(letters) > 12:
        score -= 25
        warnings.append("Mostly CAPITAL letters — reads as shouting.")
        suggestions.append("Write normally; use one short headline if needed.")
    if text.count("!") > 2:
        score -= 15
        warnings.append("Too many exclamation marks — reads as pressure.")
        suggestions.append("One '!' is enough for a friendly message.")
    pressure = [w for w in _PRESSURE_WORDS if w in low]
    if pressure:
        score -= min(30, 12 * len(pressure))
        warnings.append(f"Pressure words found: {', '.join(pressure)}.")
        suggestions.append("Replace pressure with a real reason + a real date, or drop it.")
    shame = [w for w in _SHAME_WORDS if w in low]
    if shame:
        score -= 40
        warnings.append(f"Shaming/threatening words found: {', '.join(shame)}.")
        suggestions.append("Never shame a customer; reputation travels faster than ads.")
    if not any(g in low for g in _GREETINGS):
        score -= 10
        warnings.append("No greeting or thanks.")
        suggestions.append("Start with Namaskar/Hello and end with Dhonnobad/Thank you.")
    if len(text) > 600:
        score -= 10
        warnings.append("Very long message; most people will not finish it.")
        suggestions.append("Keep the first message short: need, price, next step.")
    if "₹" not in text and "rs" not in low and "taka" not in low and "price" not in low and "dam" not in low:
        suggestions.append("If this is an offer, add a clear starting price.")

    score = max(0, score)
    grade = "warm" if score >= 80 else "okay" if score >= 55 else "pushy" if score >= 30 else "harmful"
    return ToneReport(score, grade, warnings, suggestions)


# --------------------------------------------------------------------------
# 5. Baki / khata reminders — collect money, keep the relationship
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class BakiReminder:
    tier: str
    message: str
    note: str

    def as_dict(self) -> dict:
        return {"tier": self.tier, "message": self.message, "note": self.note}


def baki_reminder(
    customer_name: str,
    amount,
    days_overdue: int,
    *,
    language: str = "banglish",
    shop_name: str = "",
) -> BakiReminder:
    """A polite credit (baki) reminder ladder that protects the relationship.

    In a para economy the customer you shame today is the family that
    stops coming for ten years. So: gentle first, clear second, firm
    third — never threatening, never public.
    """
    name = (customer_name or "").strip()
    if not name:
        raise ValueError("customer_name must not be empty")
    try:
        amt = Decimal(str(amount))
    except InvalidOperation as exc:
        raise ValueError("amount must be a number") from exc
    if amt <= 0:
        raise ValueError("amount must be positive")
    if days_overdue < 0:
        raise ValueError("days_overdue cannot be negative")
    lang = language.strip().lower()
    if lang not in {"banglish", "bangla", "hindi", "english"}:
        raise ValueError("language must be banglish, bangla, hindi or english")

    tier = "gentle" if days_overdue <= 7 else "clear" if days_overdue <= 30 else "firm"
    money = f"₹{amt:,.0f}" if amt == amt.to_integral_value() else f"₹{amt:,.2f}"
    sign = f" — {shop_name.strip()}" if shop_name.strip() else ""

    templates = {
        "banglish": {
            "gentle": f"Namaskar {name}, baki khata te {money} ache, mone koriye dilam. Subidha moto diye dile bhalo hoy. Dhonnobad{sign}",
            "clear": f"Namaskar {name}, apnar baki {money} ta {days_overdue} din hoye geche. Ei soptahe clear korte parle dokaner khub subidha hoy. Kono osubidha thakle janaben, kisti teo hobe. Dhonnobad{sign}",
            "firm": f"Namaskar {name}, {money} baki ta onek din dhore ache. Apnar sathe somporko tai boro, tai onurodh korchi ei soptahe ekta tarikh thik kore din, dorkar hole kisti kore nebo. Dhonnobad{sign}",
        },
        "bangla": {
            "gentle": f"নমস্কার {name}, বাকি খাতায় {money} আছে, মনে করিয়ে দিলাম। সুবিধা মতো দিয়ে দিলে ভালো হয়। ধন্যবাদ{sign}",
            "clear": f"নমস্কার {name}, আপনার বাকি {money} টা {days_overdue} দিন হয়ে গেছে। এই সপ্তাহে clear করতে পারলে দোকানের খুব সুবিধা হয়। অসুবিধা থাকলে জানাবেন, কিস্তিতেও হবে। ধন্যবাদ{sign}",
            "firm": f"নমস্কার {name}, {money} বাকিটা অনেক দিন ধরে আছে। সম্পর্কটাই বড়, তাই অনুরোধ করছি এই সপ্তাহে একটা তারিখ ঠিক করে দিন, দরকার হলে কিস্তি করে নেব। ধন্যবাদ{sign}",
        },
        "hindi": {
            "gentle": f"Namaste {name}, udhaar khate mein {money} hai, bas yaad dila raha hoon. Suvidha se de dijiyega. Dhanyavaad{sign}",
            "clear": f"Namaste {name}, aapka {money} udhaar {days_overdue} din ho gaya hai. Is hafte clear ho jaye to dukaan ko bahut suvidha hogi. Pareshani ho to bataiye, kisht mein bhi chalega. Dhanyavaad{sign}",
            "firm": f"Namaste {name}, {money} udhaar kaafi din se hai. Rishta sabse bada hai, isliye nivedan hai is hafte ek tareekh pakki kar dijiye, zaroorat ho to kisht kar lenge. Dhanyavaad{sign}",
        },
        "english": {
            "gentle": f"Hello {name}, a gentle reminder that {money} is open in your khata. Please pay whenever convenient. Thank you{sign}",
            "clear": f"Hello {name}, your balance of {money} is {days_overdue} days old. Clearing it this week would really help the shop. If there is a problem, tell us — instalments are fine. Thank you{sign}",
            "firm": f"Hello {name}, the {money} balance has been open a long time. Our relationship matters most, so please fix a date this week; we can split it into instalments if needed. Thank you{sign}",
        },
    }
    return BakiReminder(
        tier=tier,
        message=templates[lang][tier],
        note="Send privately, once. Never post dues publicly or shame the customer.",
    )


# --------------------------------------------------------------------------
# 6. Price psychology — honest framing only
# --------------------------------------------------------------------------

def price_psychology(prices, *, mrp=None) -> dict:
    """Analyse a price list the way a customer *feels* it.

    Flags choice overload, charm vs round (trust) pricing, anchor spread
    and — importantly — a fake-MRP pattern, which this library refuses
    to help create.
    """
    values: list[Decimal] = []
    for raw in prices or []:
        try:
            value = Decimal(str(raw))
        except InvalidOperation as exc:
            raise ValueError("prices must be numbers") from exc
        if value <= 0:
            raise ValueError("prices must be positive")
        values.append(value)
    if not values:
        raise ValueError("at least one price is required")
    values.sort()

    notes: list[str] = []
    warnings: list[str] = []
    charm = [str(v) for v in values if v % 100 in (Decimal(99), Decimal(49), Decimal(95))]
    round_prices = [str(v) for v in values if v % 100 == 0]
    if charm:
        notes.append(f"Charm prices ({', '.join(charm)}) feel like offers; use sparingly.")
    if round_prices:
        notes.append(f"Round prices ({', '.join(round_prices)}) feel honest for services/rooms.")
    if len(values) > 7:
        warnings.append("More than 7 choices: customers freeze (choice overload). Show 3 best first.")
    elif len(values) == 1:
        notes.append("One price only: add a smaller and a better option so people can compare.")
    if len(values) >= 3:
        notes.append("Three options work well: basic, most-popular (middle), premium.")
    if mrp is not None:
        try:
            mrp_value = Decimal(str(mrp))
        except InvalidOperation as exc:
            raise ValueError("mrp must be a number") from exc
        if mrp_value > 0 and values[0] < mrp_value * Decimal("0.5"):
            warnings.append(
                "Selling price is under half the MRP: if that MRP was never real, "
                "it is a fake discount — do not use it."
            )
    return {
        "count": len(values),
        "lowest": str(values[0]),
        "highest": str(values[-1]),
        "notes": notes,
        "warnings": warnings,
    }


# --------------------------------------------------------------------------
# 7. Synthesis — one next action, not fifty tips
# --------------------------------------------------------------------------

def next_best_action(
    profile: dict,
    *,
    business_type: str = "retail",
    on: date | None = None,
    friction: FrictionReport | None = None,
) -> dict:
    """Combine trust + friction + season into the single best next step.

    Owners do not need a dashboard of fifty charts. They need: *ajke ki
    korbo?* (what do I do today?) — in the right order.
    """
    trust = trust_audit(profile)
    seasons = season_windows(on, business_type, horizon_days=60)
    actions: list[str] = []
    if trust.next_actions:
        actions.append(trust.next_actions[0])
    if friction and friction.fixes:
        actions.append(friction.fixes[0])
    if seasons:
        first = seasons[0]
        actions.append(f"Prepare for {first.name} ({first.starts}): {first.prepare}")
    if not actions:
        actions.append("Trust looks strong. Ask 5 happy customers for reviews this week.")
    return {
        "trust_score": trust.score,
        "trust_grade": trust.grade,
        "today": actions[0],
        "this_week": actions[1:],
        "upcoming_seasons": [s.as_dict() for s in seasons[:3]],
    }
