"""Truth Pack (v0.4): one verified truth source for every AI surface.

Deep research (23 Dec 2026, 3 parallel agents: global AI commerce,
India WhatsApp/DPDP, sociology/adoption) converged on one point:
Meta Business AI, Google Ask Maps / AI Mode and ChatGPT already answer
*about* a small business from its profile, catalogue, reviews and web
facts. The shop does not need another chatbot. It needs ONE dated,
contradiction-free truth source feeding Google Business Profile,
website, WhatsApp catalogue and any future agent -- plus an explicit
list of what is UNKNOWN, so an AI must say "ask the owner" instead of
guessing a price.

Hard rules: never invent price/rating/availability, never auto-send,
payments disabled in the agent manifest, human approves every quote.
llms.txt is included as an optional export only -- Google Search does
not use it (Google AI optimisation guide); it is not a ranking lever.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class TruthPack:
    score: int
    grade: str
    unknowns: tuple
    conflicts: tuple
    stale: bool
    faq_text: str
    whatsapp_catalogue: tuple
    gbp_checklist: tuple
    agent_manifest: dict
    llms_txt: str
    checksum: str
    human_approval_required: bool = True

    def as_dict(self):
        return {
            "score": self.score, "grade": self.grade,
            "unknowns": list(self.unknowns), "conflicts": list(self.conflicts),
            "stale": self.stale, "faq_text": self.faq_text,
            "whatsapp_catalogue": [dict(r) for r in self.whatsapp_catalogue],
            "gbp_checklist": list(self.gbp_checklist),
            "agent_manifest": self.agent_manifest,
            "llms_txt": self.llms_txt, "checksum": self.checksum,
            "human_approval_required": self.human_approval_required,
        }


def _digits(value) -> str:
    d = re.sub(r"\D", "", str(value or ""))
    return d[-10:] if len(d) > 10 else d


def _norm(value) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _parse_day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def truth_pack(business: dict, copies: dict | None = None,
               today: str | None = None) -> TruthPack:
    """Build a dated, conflict-checked truth pack from owner-given facts.

    ``business`` keys (all optional except name): name, category, phone,
    whatsapp, address, area, hours, holiday, services=[{name, price_min,
    price_max, unit, duration}], policies={advance, cancellation},
    languages, attributes={parking: True/False/None, ...}, faqs=[(q, a)],
    verified_on, valid_until, website.
    ``copies``: what other surfaces currently say, e.g.
    {"website": {"phone": ..., "hours": ...}, "google": {...},
     "whatsapp": {...}} -- mismatches become conflicts.
    """
    b = dict(business or {})
    name = str(b.get("name") or "").strip()
    if not name:
        raise ValueError("business name is required - truth starts with one exact name")
    services = [dict(s) for s in (b.get("services") or []) if str(s.get("name") or "").strip()]
    policies = dict(b.get("policies") or {})
    attributes = dict(b.get("attributes") or {})
    today_d = _parse_day(today) or date.today()
    valid_until = _parse_day(b.get("valid_until"))
    verified_on = _parse_day(b.get("verified_on"))
    stale = bool(valid_until and valid_until < today_d)

    unknowns: list[str] = []
    score = 100

    def missing(label, points):
        nonlocal score
        unknowns.append(label)
        score -= points

    if not (b.get("phone") or b.get("whatsapp")):
        missing("phone/WhatsApp unknown - agent must say: ask the owner", 15)
    if not (b.get("address") or b.get("area")):
        missing("address/area unknown", 12)
    if not b.get("hours"):
        missing("opening hours unknown", 10)
    if not b.get("holiday"):
        missing("weekly holiday unknown", 4)
    if len(services) < 3:
        missing("fewer than 3 services listed", 10)
    priced = [s for s in services if s.get("price_min") is not None]
    if services and len(priced) < len(services):
        missing("some services have no visible price - agents skip hidden price", 10)
    if not policies.get("advance"):
        missing("advance rule unknown - write it before taking any advance", 6)
    if not policies.get("cancellation"):
        missing("cancellation/refund rule unknown", 6)
    if len(b.get("languages") or []) < 2:
        missing("only one language - add the customer's language beside English", 4)
    if not verified_on:
        missing("facts have no verified_on date", 6)
    if not valid_until:
        missing("prices have no valid_until date", 6)
    elif stale:
        missing(f"prices expired on {valid_until.isoformat()} - re-verify, do not let AI repeat old price", 15)
    for key, val in sorted(attributes.items()):
        if val is None:
            missing(f"{key} unknown - agent must say: ask the owner", 2)
    score = max(0, score)

    # --- conflict detector: same fact, different surfaces ---
    conflicts: list[str] = []
    truth_fields = {"name": _norm(name), "phone": _digits(b.get("phone") or b.get("whatsapp")),
                    "hours": _norm(b.get("hours"))}
    for surface, fields in sorted((copies or {}).items()):
        for field, theirs in sorted(dict(fields or {}).items()):
            if field not in truth_fields or not str(theirs or "").strip():
                continue
            mine = truth_fields[field]
            other = _digits(theirs) if field == "phone" else _norm(theirs)
            if mine and other and mine != other:
                conflicts.append(
                    f"{field} conflict: truth pack says '{mine}' but {surface} says '{other}' - fix {surface}")
    if conflicts:
        score = max(0, score - 5 * len(conflicts))

    # --- FAQ text: only from given facts, nothing invented ---
    faq_lines: list[str] = []
    if b.get("hours"):
        faq_lines.append(f"Q: Opening hours?\nA: {b['hours']}"
                         + (f" Holiday: {b['holiday']}." if b.get("holiday") else ""))
    if b.get("address") or b.get("area"):
        faq_lines.append(f"Q: Where are you located?\nA: {b.get('address') or b.get('area')}")
    for s in services:
        if s.get("price_min") is not None:
            price = f"Rs {s['price_min']}"
            if s.get("price_max") and s["price_max"] != s["price_min"]:
                price += f"-{s['price_max']}"
            if s.get("unit"):
                price += f" {s['unit']}"
            valid = f" (valid till {valid_until.isoformat()})" if valid_until else ""
            faq_lines.append(f"Q: What is the price of {s['name']}?\nA: {price}{valid}. Confirm on WhatsApp before booking.")
    for q, a in (b.get("faqs") or []):
        faq_lines.append(f"Q: {q}\nA: {a}")
    faq_text = "\n\n".join(faq_lines)

    catalogue = tuple(
        {"name": str(s["name"]),
         "price": (f"{s['price_min']}-{s['price_max']}" if s.get("price_max") not in (None, s.get("price_min"))
                   else str(s.get("price_min") or "ask owner")),
         "unit": str(s.get("unit") or ""), "duration": str(s.get("duration") or "")}
        for s in services)

    checklist = tuple(
        [f"Google Business: exact name '{name}' (no keyword stuffing)"]
        + (["Google Business: phone/WhatsApp matches truth pack"] if b.get("phone") or b.get("whatsapp") else [])
        + (["Google Business: hours + holiday hours set"] if b.get("hours") else [])
        + [f"WhatsApp catalogue: add '{s['name']}' with price/photo" for s in services]
        + ["Ask real customers for detailed genuine reviews; reply to each",
           "Monthly: ask Google AI/ChatGPT 10 customer questions, fix wrong facts at source"])

    manifest = {
        "business": name, "category": str(b.get("category") or ""),
        "verified_on": verified_on.isoformat() if verified_on else None,
        "valid_until": valid_until.isoformat() if valid_until else None,
        "tools": [
            {"name": "get_business_facts", "read_only": True},
            {"name": "get_services", "read_only": True},
            {"name": "prepare_quote", "read_only": True,
             "requires_human_approval": True},
        ],
        "payments_enabled": False,
        "booking_confirmation_enabled": False,
        "unknowns_agent_must_not_guess": list(unknowns),
        "note": "Draft manifest from verified facts. Owner confirms final price/availability.",
    }

    from .future import llms_txt as _llms
    llms = _llms(name=name, services=[s["name"] for s in services],
                 phone=str(b.get("phone") or b.get("whatsapp") or ""),
                 address=str(b.get("address") or b.get("area") or ""),
                 hours=str(b.get("hours") or ""),
                 prices="; ".join(f"{r['name']} Rs {r['price']} {r['unit']}".strip() for r in catalogue),
                 website=str(b.get("website") or ""))

    canonical = json.dumps({"name": name, "services": catalogue, "hours": b.get("hours"),
                            "phone": _digits(b.get("phone") or b.get("whatsapp")),
                            "verified_on": manifest["verified_on"],
                            "valid_until": manifest["valid_until"]},
                           sort_keys=True, ensure_ascii=False)
    checksum = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    grade = "agent-truth ready" if score >= 85 and not conflicts else \
        "almost - fix unknowns/conflicts" if score >= 60 else "AI will guess - risky"
    return TruthPack(score, grade, tuple(unknowns), tuple(conflicts), stale,
                     faq_text, catalogue, checklist, manifest, llms, checksum)
