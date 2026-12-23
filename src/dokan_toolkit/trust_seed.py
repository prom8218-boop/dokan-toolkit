"""First Trust - trust_seed_plan() (v0.4, sociology layer).

Every other tool scores a customer or sends an offer. Research on
informal credit in India (Mumbai small-shop study: a first small loan
lifted revisit rate far more than an equal-cost discount; repayment
then lowered the shopkeeper's own trust threshold) suggests the
extreme, different move is designing the FIRST trust moment where no
data exists yet: one small, capped, interest-free credit seed, offered
only with consent, identical for everyone.

Anti-profiling by design: religion/caste/gender/name-based inference
is refused - such fields are ignored and flagged in ``bias_guard``.
No shame, no defaulter list, max 2 gentle reminders, referral asked
only AFTER repayment (reciprocity moment), human approval always.
The Mumbai result is a working-paper summary from one context; the
log_fields exist so each owner verifies locally whether it works.
"""
from __future__ import annotations

from dataclasses import dataclass

_BIAS_FIELDS = {"religion", "caste", "gender", "sex", "race", "ethnicity",
                "community", "surname"}


@dataclass(frozen=True)
class TrustSeedPlan:
    action: str
    seed_amount: int
    reason: str
    offer_message: str
    ledger_entry: str
    reminders: tuple
    on_repay: dict
    bias_guard: tuple
    log_fields: tuple
    human_approval_required: bool = True

    def as_dict(self):
        return {"action": self.action, "seed_amount": self.seed_amount,
                "reason": self.reason, "offer_message": self.offer_message,
                "ledger_entry": self.ledger_entry,
                "reminders": list(self.reminders), "on_repay": self.on_repay,
                "bias_guard": list(self.bias_guard),
                "log_fields": list(self.log_fields),
                "human_approval_required": self.human_approval_required,
                "interest": 0, "late_fee": 0, "max_reminders": 2}


def _round10(amount: float) -> int:
    return int(round(amount / 10.0)) * 10


def trust_seed_plan(*, business: str, customer_label: str,
                    basket_amount: int, owner_cap: int, consent: bool,
                    repay_window_days: int = 7, season: str = "",
                    language: str = "english", date_label: str = "",
                    **extra) -> TrustSeedPlan:
    """Plan one first-trust credit seed. Draft only - owner decides. English only."""
    if language.strip().lower() not in ("english", "en"):
        raise ValueError("language must be english")
    bias = tuple(f"'{k}' was not used - the same rule applies to everyone"
                 for k in sorted(extra) if k.lower() in _BIAS_FIELDS)
    log_fields = ("revisited", "repaid", "days_to_repay", "second_purchase_amount")

    def no_offer(reason):
        return TrustSeedPlan("do_not_offer", 0, reason, "", "", (),
                             {}, bias, log_fields)

    if not consent:
        return no_offer("no customer consent - never force credit")
    if owner_cap <= 0:
        return no_offer("owner_cap is 0 - the owner does not want this risk")
    if basket_amount <= 0:
        return no_offer("no basket amount - let a purchase happen first")
    seed = min(int(owner_cap), _round10(basket_amount * 0.5))
    if seed < 20:
        return no_offer("seed under Rs 20 - too small to feel like trust")

    season_text = f" We are opening a new ledger for you for {season}." if season else ""
    offer = (f"Hello, today's bill is Rs {basket_amount}. Please keep Rs {seed} "
             f"on credit and pay within {repay_window_days} days. No interest.{season_text}")
    ledger = (f"{date_label or '____-__-__'} | {customer_label} | "
             f"credit Rs {seed} | repaid: ___ | {business}")
    reminders = (f"day{max(1, repay_window_days - 2)}_gentle: Hello, Rs {seed} "
                 "is open in your ledger. Please pay when convenient. Thank you!",
                 f"day{repay_window_days}_friendly: Hello, a friendly reminder about "
                 f"the Rs {seed} balance. If there is a problem, tell us and we can extend the time.")
    on_repay = {
        "respect_receipt": (f"I paid my credit in full at {business}. "
                           "They trusted me, and I kept that trust."),
        "referral_ask_once": "If someone nearby needs us, please tell them. Thank you!",
        "next_cap_hint": "After repayment the owner may raise the cap a little - owner's decision.",
    }
    return TrustSeedPlan(
        "offer_seed", seed,
        "a first small act of trust turns a new customer into a regular (verify with the local log)",
        offer, ledger, reminders, on_repay, bias, log_fields)
