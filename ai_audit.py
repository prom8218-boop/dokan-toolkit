"""AI Answer Audit (v0.7): prove what AI says wrong about a shop.

Answers are pasted in manually by the owner. No scraping, no network,
no guessing: a fact is only marked wrong when it contradicts the
verified Truth Pack, and an AI that states an unknown fact is flagged
as guessing - the exact failure the Truth Pack exists to prevent.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from .truth import truth_pack


@dataclass(frozen=True)
class AiAnswerAudit:
    score: int
    grade: str
    question_sheet: tuple
    findings: tuple
    wrong_facts: tuple
    guessed_unknowns: tuple
    fix_list: tuple
    checked_on: str
    human_approval_required: bool = True

    def as_dict(self):
        return {
            "score": self.score, "grade": self.grade,
            "question_sheet": list(self.question_sheet),
            "findings": [dict(f) for f in self.findings],
            "wrong_facts": list(self.wrong_facts),
            "guessed_unknowns": list(self.guessed_unknowns),
            "fix_list": list(self.fix_list),
            "checked_on": self.checked_on,
            "human_approval_required": self.human_approval_required,
        }


def _digits(value) -> str:
    d = re.sub(r"\D", "", str(value or ""))
    return d[-10:] if len(d) > 10 else d


def _questions(business: dict) -> tuple:
    name = str(business.get("name") or "this business")
    services = [str(s.get("name")) for s in (business.get("services") or [])
                if isinstance(s, dict) and s.get("name")][:3]
    questions = [f"What is the phone number of {name}?"]
    questions += [f"What is the price of {service} at {name}?"
                  for service in services]
    questions += [
        f"What are the opening hours of {name}?",
        f"Which day is {name} closed?",
        f"Where is {name} located?",
        f"Does {name} have parking?",
        f"How much advance does {name} take to confirm a booking?",
        f"What is the cancellation rule at {name}?",
        f"Is {name} good for families?",
    ]
    return tuple(questions[:10])


def ai_answer_audit(truth_business: dict, answers: list[dict] | None = None,
                    *, today: str | None = None) -> AiAnswerAudit:
    business = dict(truth_business or {})
    pack = truth_pack(business, today=today)
    sheet = _questions(business)
    checked_on = today or date.today().isoformat()
    if not answers:
        return AiAnswerAudit(
            score=-1, grade="not checked yet", question_sheet=sheet,
            findings=(), wrong_facts=(), guessed_unknowns=(), fix_list=(),
            checked_on=checked_on)

    name = str(business.get("name") or "")
    phone = _digits(business.get("phone") or business.get("whatsapp"))
    hours = str(business.get("hours") or "").strip().lower()
    services = [dict(s) for s in (business.get("services") or [])
                if isinstance(s, dict) and s.get("name")]
    unknowns_text = " ".join(pack.unknowns).lower()

    findings, wrong, guessed, fixes = [], [], [], []
    score = 100

    def add(surface, question, verdict, detail, fix, penalty):
        nonlocal score
        score -= penalty
        findings.append({"surface": surface, "question": question,
                         "verdict": verdict, "detail": detail, "fix": fix})
        if verdict == "wrong":
            wrong.append(detail)
        if verdict == "guessed_unknown":
            guessed.append(detail)
        if fix and fix not in fixes:
            fixes.append(fix)

    for raw in answers:
        answer = dict(raw or {})
        surface = str(answer.get("surface") or "other")
        question = str(answer.get("question") or "")
        text = str(answer.get("answer_text") or "")
        low = text.lower()
        checked = False

        found_phones = {_digits(m) for m in re.findall(r"(?:\+?91[\s-]?)?[6-9]\d{9}", text)}
        if phone and found_phones:
            checked = True
            if phone not in found_phones:
                add(surface, question, "wrong",
                    f"{surface} gave a wrong phone number.",
                    "Fix the phone number on Google Business, website and WhatsApp catalogue.", 20)
            else:
                add(surface, question, "correct", "Phone number is correct.", "", 0)

        amounts = [float(a.replace(",", "")) for a in
                   re.findall(r"(?:rs\.?|₹)\s*([\d,]+(?:\.\d+)?)", low)]
        for service in services:
            sname = str(service["name"]).lower()
            if sname not in low and sname not in question.lower():
                continue
            price_min, price_max = service.get("price_min"), service.get("price_max")
            if amounts and price_min is not None:
                checked = True
                high = float(price_max if price_max is not None else price_min)
                if not any(float(price_min) <= a <= high for a in amounts):
                    add(surface, question, "wrong",
                        f"{surface} gave a wrong price for {service['name']}.",
                        "Fix the price on Google Business, website and WhatsApp catalogue.", 15)
                else:
                    add(surface, question, "correct",
                        f"Price for {service['name']} is correct.", "", 0)
            elif amounts and price_min is None:
                checked = True
                add(surface, question, "guessed_unknown",
                    f"{surface} stated a price for {service['name']}, but the owner never listed one.",
                    "Add a verified price or state clearly: ask the owner.", 15)

        if "parking" in low and "parking unknown" in unknowns_text:
            checked = True
            add(surface, question, "guessed_unknown",
                f"{surface} answered about parking, but parking is unknown.",
                "Set the parking attribute on Google Business.", 15)

        if hours and ("hour" in question.lower() or "open" in question.lower()):
            checked = True
            if hours not in low:
                add(surface, question, "missing",
                    f"{surface} did not state the verified opening hours.",
                    "Set opening and holiday hours on Google Business.", 5)

        if not checked:
            add(surface, question, "unverifiable",
                "No checkable fact in this answer.", "", 0)

    score = max(0, score)
    grade = ("AI answers correctly" if score >= 85
             else "fixable errors" if score >= 60
             else "AI is misleading customers")
    return AiAnswerAudit(
        score=score, grade=grade, question_sheet=sheet,
        findings=tuple(findings), wrong_facts=tuple(wrong),
        guessed_unknowns=tuple(guessed), fix_list=tuple(fixes),
        checked_on=checked_on)
