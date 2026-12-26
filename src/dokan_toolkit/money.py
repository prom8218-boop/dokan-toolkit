"""GST and EMI arithmetic with ``Decimal`` money rounding."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

_PAISE = Decimal("0.01")


def _decimal(value: Decimal | int | float | str, field: str) -> Decimal:
    try:
        return Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{field} must be a number, got {value!r}") from exc


def _round(value: Decimal) -> Decimal:
    return value.quantize(_PAISE, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class GstBreakdown:
    base_amount: Decimal
    gst_amount: Decimal
    total_amount: Decimal
    rate_percent: Decimal
    cgst: Decimal
    sgst: Decimal

    def as_dict(self) -> dict[str, str]:
        return {key: str(value) for key, value in asdict(self).items()}


def gst_breakdown(
    amount: Decimal | int | float | str,
    rate_percent: Decimal | int | float | str = 18,
    *,
    inclusive: bool = False,
) -> GstBreakdown:
    """Split an amount into base + GST (CGST/SGST halves for intra-state).

    With ``inclusive=True`` the amount already contains GST, which is the
    usual case when a shop quotes a final shelf price.
    """
    amount = _decimal(amount, "amount")
    rate = _decimal(rate_percent, "rate_percent")
    if amount < 0:
        raise ValueError("amount must not be negative")
    if rate < 0 or rate > 100:
        raise ValueError("rate_percent must be between 0 and 100")

    if inclusive:
        total = _round(amount)
        base = _round(total * Decimal(100) / (Decimal(100) + rate))
        gst = total - base
    else:
        base = _round(amount)
        gst = _round(base * rate / Decimal(100))
        total = base + gst

    cgst = _round(gst / 2)
    sgst = gst - cgst  # halves always add back up to the GST amount
    return GstBreakdown(base, gst, total, rate, cgst, sgst)


@dataclass(frozen=True)
class EmiSummary:
    principal: Decimal
    annual_rate_percent: Decimal
    months: int
    monthly_payment: Decimal
    total_payment: Decimal
    total_interest: Decimal

    def as_dict(self) -> dict[str, str | int]:
        return {
            "principal": str(self.principal),
            "annual_rate_percent": str(self.annual_rate_percent),
            "months": self.months,
            "monthly_payment": str(self.monthly_payment),
            "total_payment": str(self.total_payment),
            "total_interest": str(self.total_interest),
        }


def emi_summary(
    principal: Decimal | int | float | str,
    annual_rate_percent: Decimal | int | float | str,
    months: int,
) -> EmiSummary:
    """Standard reducing-balance EMI summary for a loan or instalment sale."""
    principal = _decimal(principal, "principal")
    rate = _decimal(annual_rate_percent, "annual_rate_percent")
    if principal <= 0:
        raise ValueError("principal must be greater than zero")
    if rate < 0:
        raise ValueError("annual_rate_percent must not be negative")
    if not isinstance(months, int) or isinstance(months, bool) or months <= 0:
        raise ValueError("months must be a positive whole number")

    monthly_rate = rate / Decimal(1200)
    if monthly_rate == 0:
        payment = principal / months
    else:
        factor = (1 + monthly_rate) ** months
        payment = principal * monthly_rate * factor / (factor - 1)

    payment = _round(payment)
    total = payment * months
    return EmiSummary(
        principal=_round(principal),
        annual_rate_percent=rate,
        months=months,
        monthly_payment=payment,
        total_payment=total,
        total_interest=total - _round(principal),
    )


@dataclass(frozen=True)
class InvoiceLine:
    name: str
    quantity: Decimal
    unit_price: Decimal
    gst_rate_percent: Decimal
    base_amount: Decimal
    gst_amount: Decimal
    total_amount: Decimal

    def as_dict(self) -> dict[str, str]:
        return {key: str(value) for key, value in asdict(self).items()}


@dataclass(frozen=True)
class InvoiceTotals:
    lines: tuple[InvoiceLine, ...]
    subtotal: Decimal
    gst_total: Decimal
    cgst: Decimal
    sgst: Decimal
    igst: Decimal
    grand_total: Decimal
    inter_state: bool

    def as_dict(self) -> dict:
        return {
            "lines": [line.as_dict() for line in self.lines],
            "subtotal": str(self.subtotal), "gst_total": str(self.gst_total),
            "cgst": str(self.cgst), "sgst": str(self.sgst),
            "igst": str(self.igst), "grand_total": str(self.grand_total),
            "inter_state": self.inter_state,
        }


def invoice_totals(items, *, inter_state: bool = False) -> InvoiceTotals:
    """Total invoice lines that may carry different GST rates.

    Each item is a mapping with ``name``, ``quantity``, ``unit_price`` and
    ``gst_rate_percent`` (default 18). Set ``price_inclusive_gst=True`` on a
    line when its unit price already contains GST. Intra-state GST is split
    into CGST/SGST; inter-state GST is reported as IGST. This is arithmetic
    only, not tax advice: the seller must confirm the correct rate and place
    of supply for each item.
    """
    if not items:
        raise ValueError("items must not be empty")
    lines = []
    for item in items:
        name = str(item.get("name", "")).strip()
        if not name:
            raise ValueError("each item needs a name")
        qty = _decimal(item.get("quantity", 1), "quantity")
        price = _decimal(item.get("unit_price"), "unit_price")
        rate = _decimal(item.get("gst_rate_percent", 18), "gst_rate_percent")
        if qty <= 0 or price < 0:
            raise ValueError("quantity must be positive and unit_price must not be negative")
        split = gst_breakdown(qty * price, rate,
                              inclusive=bool(item.get("price_inclusive_gst", False)))
        lines.append(InvoiceLine(name, qty, _round(price), rate,
                                 split.base_amount, split.gst_amount,
                                 split.total_amount))
    subtotal = sum((line.base_amount for line in lines), Decimal("0.00"))
    gst = sum((line.gst_amount for line in lines), Decimal("0.00"))
    if inter_state:
        cgst = sgst = Decimal("0.00"); igst = gst
    else:
        cgst = _round(gst / 2); sgst = gst - cgst; igst = Decimal("0.00")
    return InvoiceTotals(tuple(lines), subtotal, gst, cgst, sgst, igst,
                         subtotal + gst, inter_state)
