"""UPI payment-link builder (``upi://pay`` deep links).

The generated link can sit behind a button or QR code on an invoice or
website. The customer still approves the payment in their own UPI app;
this library never touches money or credentials.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

_VPA = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$")


def _amount(value: Decimal | int | float | str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"invalid amount: {value!r}") from exc
    if amount <= 0:
        raise ValueError("amount must be greater than zero")
    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("amount can have at most two decimal places")
    return amount


def upi_link(
    vpa: str,
    payee_name: str,
    amount: Decimal | int | float | str | None = None,
    note: str = "",
) -> str:
    """Build a UPI deep link for a virtual payment address (VPA).

    >>> upi_link("myshop@okhdfcbank", "My Shop", 499, "Invoice 12")
    'upi://pay?pa=myshop%40okhdfcbank&pn=My+Shop&am=499.00&cu=INR&tn=Invoice+12'
    """
    vpa = vpa.strip()
    if not _VPA.match(vpa):
        raise ValueError(f"invalid UPI id (VPA): {vpa!r}")
    payee_name = payee_name.strip()
    if not payee_name:
        raise ValueError("payee_name must not be empty")

    params: list[tuple[str, str]] = [("pa", vpa), ("pn", payee_name)]
    if amount is not None:
        params.append(("am", f"{_amount(amount):.2f}"))
        params.append(("cu", "INR"))
    if note.strip():
        params.append(("tn", note.strip()))
    return "upi://pay?" + urlencode(params)
