"""Quote Packet (v0.7): enquiry to priced quote to advance link.

Offline and deterministic. The owner approves and sends the text;
this library never sends a message and never touches money. A quote
is blocked when an item is not in the verified Truth Pack catalogue
or when prices are stale, so an AI or helper cannot quote a service
the owner never listed.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from .money import gst_breakdown
from .payments import upi_link as _upi_link


@dataclass(frozen=True)
class QuotePacket:
    quote_id: str
    status: str
    lines: tuple
    subtotal: str
    gst_total: str
    grand_total: str
    advance_amount: str
    balance_amount: str
    valid_until: str
    whatsapp_text: str
    upi_link: str
    unknowns: tuple
    checksum: str
    human_approval_required: bool = True

    def as_dict(self):
        return {
            "quote_id": self.quote_id, "status": self.status,
            "lines": [dict(x) for x in self.lines],
            "subtotal": self.subtotal, "gst_total": self.gst_total,
            "grand_total": self.grand_total,
            "advance_amount": self.advance_amount,
            "balance_amount": self.balance_amount,
            "valid_until": self.valid_until,
            "whatsapp_text": self.whatsapp_text,
            "upi_link": self.upi_link,
            "unknowns": list(self.unknowns), "checksum": self.checksum,
            "human_approval_required": self.human_approval_required,
        }


def _money(value: Decimal) -> str:
    return f"{value:.2f}"


def quote_packet(*, business: str, customer_label: str, items: list[dict],
                 truth=None, advance_percent: int = 50,
                 gst_inclusive: bool = True, upi_vpa: str = "",
                 valid_days: int = 3, today: str | None = None,
                 policies: dict | None = None) -> QuotePacket:
    if not str(business).strip():
        raise ValueError("business must not be empty")
    if not items:
        raise ValueError("items must not be empty")
    if not 0 <= advance_percent <= 100:
        raise ValueError("advance_percent must be between 0 and 100")
    if valid_days < 1:
        raise ValueError("valid_days must be at least 1")
    today_d = date.fromisoformat(today) if today else date.today()
    valid_until = today_d + timedelta(days=valid_days)

    lines, unknowns = [], []
    subtotal = gst_total = grand = Decimal("0")
    for raw in items:
        item = dict(raw)
        name = str(item.get("name") or "").strip()
        qty = item.get("qty", 1)
        price = item.get("unit_price")
        rate = item.get("gst_rate", 0)
        if not name:
            raise ValueError("each item needs a name")
        if not isinstance(qty, (int, float)) or qty <= 0:
            raise ValueError("qty must be greater than zero")
        if price is None or Decimal(str(price)) < 0:
            raise ValueError("unit_price must not be negative")
        amount = Decimal(str(price)) * Decimal(str(qty))
        split = gst_breakdown(amount, rate, inclusive=gst_inclusive)
        lines.append({
            "name": name, "qty": qty, "unit_price": _money(Decimal(str(price))),
            "gst_rate": str(rate), "line_total": _money(split.total_amount),
        })
        subtotal += split.base_amount
        gst_total += split.gst_amount
        grand += split.total_amount

    status = "ready"
    if truth is not None:
        known = {str(r.get("name", "")).strip().lower()
                 for r in getattr(truth, "whatsapp_catalogue", ())}
        for line in lines:
            if line["name"].lower() not in known:
                unknowns.append(
                    f"{line['name']} is not in the verified catalogue - owner must confirm first")
        if unknowns:
            status = "blocked_unknown"
        elif getattr(truth, "stale", False):
            status = "stale_price"
            unknowns.append("prices are stale - re-verify before quoting")

    policies = dict(policies or {})
    if not policies.get("cancellation"):
        unknowns.append("cancellation rule unknown - owner must confirm")

    advance = Decimal("0")
    if advance_percent and status == "ready":
        raw_advance = float(grand) * advance_percent / 100
        advance = Decimal(str(math.ceil(raw_advance / 10) * 10))
        advance = min(advance, grand)
    balance = grand - advance

    canonical = json.dumps(
        {"business": business, "customer": customer_label, "lines": lines,
         "grand_total": _money(grand), "valid_until": valid_until.isoformat()},
        sort_keys=True, ensure_ascii=False)
    checksum = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    quote_id = f"Q-{today_d.strftime('%Y%m%d')}-{checksum[:6].upper()}"

    link = ""
    if upi_vpa and advance > 0 and status == "ready":
        link = _upi_link(upi_vpa, business, advance, f"Advance {quote_id}")

    gst_note = "GST included" if gst_inclusive else "GST added"
    text_lines = [
        f"Hello {customer_label}, thank you for asking {business}.",
        f"Quote {quote_id} (valid until {valid_until.isoformat()}):",
    ]
    for line in lines:
        text_lines.append(
            f"- {line['name']} x {line['qty']}: Rs {line['line_total']}")
    text_lines.append(f"Total: Rs {_money(grand)} ({gst_note}).")
    if advance > 0:
        text_lines.append(
            f"Advance to confirm: Rs {_money(advance)}. Balance: Rs {_money(balance)}.")
    if policies.get("cancellation"):
        text_lines.append(f"Cancellation: {policies['cancellation']}")
    if status != "ready":
        text_lines.append("Please wait for the owner to confirm this quote.")
    else:
        text_lines.append(
            "Please confirm on this chat; booking is confirmed only after advance.")
    text_lines.append("Thank you!")
    whatsapp_text = "\n".join(text_lines)

    return QuotePacket(
        quote_id=quote_id, status=status, lines=tuple(lines),
        subtotal=_money(subtotal), gst_total=_money(gst_total),
        grand_total=_money(grand), advance_amount=_money(advance),
        balance_amount=_money(balance), valid_until=valid_until.isoformat(),
        whatsapp_text=whatsapp_text, upi_link=link,
        unknowns=tuple(unknowns), checksum=checksum)
