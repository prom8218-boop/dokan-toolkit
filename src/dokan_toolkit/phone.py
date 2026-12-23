"""Indian mobile-number normalisation and WhatsApp click-to-chat links.

The WhatsApp helper only builds a ``wa.me`` link that a customer taps
themselves. It never sends messages, which keeps it suitable for a shop
website, a QR standee, or an invoice footer.
"""

from __future__ import annotations

import re
from urllib.parse import quote

_DIGITS = re.compile(r"\D+")


def normalize_indian_phone(phone: str) -> str:
    """Return a 10-digit Indian mobile number, or raise ``ValueError``.

    Accepts common ways people write a number: ``98765 43210``,
    ``+91-98765-43210``, ``09876543210`` and ``919876543210``.
    """
    if not isinstance(phone, str) or not phone.strip():
        raise ValueError("phone must be a non-empty string")

    digits = _DIGITS.sub("", phone)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]

    if len(digits) != 10:
        raise ValueError(f"expected a 10-digit Indian mobile number, got {phone!r}")
    if digits[0] not in "6789":
        raise ValueError("Indian mobile numbers start with 6, 7, 8 or 9")
    return digits


def whatsapp_link(phone: str, message: str = "") -> str:
    """Build a ``https://wa.me/91...`` link with an optional prefilled text."""
    number = normalize_indian_phone(phone)
    link = f"https://wa.me/91{number}"
    message = message.strip()
    if message:
        link += f"?text={quote(message)}"
    return link
