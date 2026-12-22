"""Future layer: agent-ready business + Bhasa intent (v0.3).

Research direction (Dec 2026): customers increasingly ask AI answers
and agents instead of scrolling links; WhatsApp becomes the sales
counter; regional language wins trust; consent (DPDP) becomes serious.
So a local business needs three future proofs, all offline here:

1. agent_readiness()  - can an AI agent understand/book this shop?
2. detect_intent()    - Bangla/Banglish/Hindi/English enquiry routing,
                        with a polite reply draft + human handoff flag.
3. consent_message()  - DPDP-style opt-in text, no dark patterns.
4. llms_txt()         - plain machine-readable shop summary for AI tools.

Hard rules: never invent price/availability, never auto-send, human
approves every reply, complaint/angry messages always go to a human.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class AgentReport:
    score: int
    grade: str
    missing: tuple
    fixes: tuple

    def as_dict(self):
        return {"score": self.score, "grade": self.grade,
                "missing": list(self.missing), "fixes": list(self.fixes)}


def agent_readiness(*, name="", phone="", whatsapp=False, address="",
                    hours="", prices_visible=False, services=(),
                    faqs=0, website="", maps_link=False,
                    languages=(), booking_link=False) -> AgentReport:
    """Score how well an AI agent / AI search can understand the shop."""
    checks = [
        (bool(name.strip()), 10, "business name", "Use one exact name everywhere"),
        (bool(phone.strip()) or whatsapp, 15, "phone/WhatsApp", "Add a tappable WhatsApp number"),
        (bool(address.strip()) or maps_link, 15, "address/Maps", "Add full address + Maps link"),
        (bool(hours.strip()), 10, "opening hours", "Write hours, incl. weekly holiday"),
        (prices_visible, 15, "visible prices", "Show starting prices; agents skip hidden price"),
        (len([s for s in services if str(s).strip()]) >= 3, 10, "3+ services", "List main services in plain words"),
        (faqs >= 3, 10, "3+ FAQs", "Answer price/timing/location questions on the page"),
        (bool(website.strip()), 5, "website", "One simple page beats only social posts"),
        (len(languages) >= 2, 5, "2+ languages", "Add Bangla/Hindi beside English"),
        (booking_link, 5, "booking/enquiry link", "One link an agent can hand to the customer"),
    ]
    score = sum(w for ok, w, _, _ in checks if ok)
    missing = tuple(m for ok, _, m, _ in checks if not ok)
    fixes = tuple(f for ok, _, _, f in checks if not ok)
    grade = "agent-ready" if score >= 85 else "almost" if score >= 60 else "invisible to agents"
    return AgentReport(score, grade, missing, fixes)


_INTENTS = {
    "complaint": ["kharap", "baje", "rag", "complaint", "thok", "fraud",
                  "খারাপ", "রাগ", "shikayat", "gussa"],
    "price": ["dam", "price", "koto", "rate", "charge", "cost", "দাম",
              "কত", "kitna", "daam", "paisa"],
    "booking": ["book", "booking", "room khali", "khali ache", "reserve",
                "বুকিং", "খালি", "table", "appointment"],
    "location": ["kothay", "address", "location", "kivabe jabo", "কোথায়",
                 "ঠিকানা", "kahan", "rasta"],
    "timing": ["kokhon", "time", "khola", "bondho", "কখন", "খোলা",
               "kab", "khula", "band"],
    "delivery": ["delivery", "home delivery", "pathabe", "ডেলিভারি",
                 "bhejo", "ghar"],
}
_REPLIES = {
    "price": "Namaskar, dam ta janiye dichhi. Kon service/room ta lagbe bolben?",
    "booking": "Namaskar, booking er jonno date ar koyjon asben bolben? Confirm kore dichhi.",
    "location": "Namaskar, amader address ar Maps link ta pathiye dichhi.",
    "timing": "Namaskar, amader kholar somoy ta janiye dichhi.",
    "delivery": "Namaskar, delivery hobe kina ar kotokhon lagbe janiye dichhi.",
    "complaint": "Dukkho pelam. Bisoy ta manush nije dekhe ekhuni janachhi.",
    "general": "Namaskar, bolun ki help lagbe?",
}


@dataclass(frozen=True)
class Intent:
    intent: str
    language: str
    reply_draft: str
    human_handoff: bool
    confidence: str

    def as_dict(self):
        return {"intent": self.intent, "language": self.language,
                "reply_draft": self.reply_draft,
                "human_handoff": self.human_handoff,
                "confidence": self.confidence}


def _language(text: str) -> str:
    if re.search(r"[\u0980-\u09FF]", text):
        return "bangla"
    if re.search(r"[\u0900-\u097F]", text):
        return "hindi"
    low = text.lower()
    if any(w in low for w in ("koto", "ache", "bolben", "namaskar", "kothay")):
        return "banglish"
    if any(w in low for w in ("kitna", "kahan", "kab", "bhaiya")):
        return "hinglish"
    return "english"


def detect_intent(message: str) -> Intent:
    """Route a customer message. Draft only - a human sends it."""
    text = (message or "").strip()
    low = text.lower()
    found = "general"
    for intent, words in _INTENTS.items():  # complaint checked first
        if any(w in low or w in text for w in words):
            found = intent
            break
    return Intent(found, _language(text), _REPLIES[found],
                  human_handoff=(found == "complaint"),
                  confidence="high" if found != "general" else "low")


def consent_message(business: str, purpose: str = "offer ar booking update",
                    language: str = "banglish") -> str:
    """DPDP-style opt-in. Clear purpose, easy STOP, no dark pattern."""
    if language == "bangla":
        return (f"নমস্কার, {business} থেকে {purpose} পেতে চাইলে YES লিখুন। "
                "না চাইলে STOP লিখুন, আর মেসেজ যাবে না।")
    return (f"Namaskar, {business} theke {purpose} pete chaile YES likhun. "
            "Na chaile STOP likhun, ar message jabe na.")


def llms_txt(*, name, services=(), phone="", address="", hours="",
             prices="", website="") -> str:
    """Plain summary AI tools can read. Only facts given - none invented."""
    lines = [f"# {name}", ""]
    if services:
        lines.append("Services: " + ", ".join(str(s) for s in services))
    if prices:
        lines.append(f"Prices: {prices}")
    if hours:
        lines.append(f"Hours: {hours}")
    if address:
        lines.append(f"Address: {address}")
    if phone:
        lines.append(f"WhatsApp/Phone: {phone}")
    if website:
        lines.append(f"Website: {website}")
    lines += ["", "Note: confirm price and availability with the business before booking."]
    return "\n".join(lines) + "\n"
