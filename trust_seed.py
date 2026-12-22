"""Prothom Bishwas - trust_seed_plan() (v0.4, sociology layer).

Every other tool scores a customer or sends an offer. Research on
informal credit in India (Mumbai kirana study: a first small loan
lifted revisit rate far more than an equal-cost discount; repayment
then lowered the shopkeeper's own trust threshold) suggests the
extreme, different move is designing the FIRST trust moment where no
data exists yet: one small, capped, interest-free baki seed, offered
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
                "community", "surname", "gotra"}


@dataclass(frozen=True)
class TrustSeedPlan:
    action: str
    seed_amount: int
    reason: str
    offer_message: str
    khata_entry: str
    reminders: tuple
    on_repay: dict
    bias_guard: tuple
    log_fields: tuple
    human_approval_required: bool = True

    def as_dict(self):
        return {"action": self.action, "seed_amount": self.seed_amount,
                "reason": self.reason, "offer_message": self.offer_message,
                "khata_entry": self.khata_entry,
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
                    language: str = "banglish", date_label: str = "",
                    **extra) -> TrustSeedPlan:
    """Plan one first-trust baki seed. Draft only - owner decides."""
    bias = tuple(f"'{k}' tothyo babohar kora hoyni - shobar jonno ek-i niyom"
                 for k in sorted(extra) if k.lower() in _BIAS_FIELDS)
    log_fields = ("revisited", "repaid", "days_to_repay", "second_purchase_amount")

    def no_offer(reason):
        return TrustSeedPlan("do_not_offer", 0, reason, "", "", (),
                             {}, bias, log_fields)

    if not consent:
        return no_offer("customer consent nei - kokhono jor kore baki na")
    if owner_cap <= 0:
        return no_offer("owner_cap 0 - owner risk nite chaiche na, thik ache")
    if basket_amount <= 0:
        return no_offer("basket_amount nei - age kenakata hok")
    seed = min(int(owner_cap), _round10(basket_amount * 0.5))
    if seed < 20:
        return no_offer("seed Rs 20-er kom - eto chhoto baki somman na, birokti")

    season_text = f" {season} upolokkhe notun khata khulchi apnar naam-e." if season else ""
    if language == "bn":
        offer = (f"আজ ₹{basket_amount} হলো। ₹{seed} বাকি রেখে দিন, "
                 f"{repay_window_days} দিনের মধ্যে দিলেই হবে। সুদ নেই।")
    elif language == "en":
        offer = (f"Today's bill is Rs {basket_amount}. Please keep Rs {seed} "
                 f"on khata, pay within {repay_window_days} days. No interest.")
    else:
        offer = (f"Dada/Didi, aj Rs {basket_amount} holo. Rs {seed} baki rekhe din, "
                 f"{repay_window_days} diner modhye dilei hobe. Sud nei.{season_text}")
    khata = (f"{date_label or '____-__-__'} | {customer_label} | "
             f"baki Rs {seed} | shodh: ___ | {business}")
    reminders = (f"day{max(1, repay_window_days - 2)}_gentle: Namaskar, khata-te "
                 f"Rs {seed} ache, somoy hole diye jaben. Dhonnobad!",
                 f"day{repay_window_days}_friendly: Namaskar, Rs {seed} baki-ta "
                 "mone koriye dilam. Osuvidha thakle bolben, somoy barano jabe.")
    on_repay = {
        "somman_receipt": (f"Ami {business}-e baki shodh korechi. "
                           "Dokandar biswas korechilen, ami somman rekhechi."),
        "referral_ask_once": "Para-r keu lagle bolben, ami achi. Dhonnobad!",
        "next_cap_hint": "Shodh hole owner chaile cap ektu barate paren - nijer siddhanto.",
    }
    return TrustSeedPlan(
        "offer_seed", seed,
        "prothom chhoto biswas-i notun customer-ke regular kore (local log diye verify korun)",
        offer, khata, reminders, on_repay, bias, log_fields)
