"""Review replies (v0.7): build trust after the sale, honestly.

Drafts only. No incentive for reviews, no rating-change request, no
public argument, no invented fix. The owner reads, edits and posts.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

_THEMES = {
    "cleanliness": ("clean", "dirty", "hygiene", "bathroom", "smell"),
    "staff": ("staff", "rude", "helpful", "behaviour", "behavior", "service"),
    "price": ("price", "costly", "expensive", "cheap", "value", "bill"),
    "food": ("food", "taste", "breakfast", "dinner", "meal"),
    "wait": ("wait", "late", "slow", "delay", "queue"),
    "location": ("location", "near", "far", "beach", "station", "road"),
    "room": ("room", "bed", "ac", "water", "wifi", "parking"),
}
_COMPLAINT = ("refund", "cheat", "fraud", "police", "worst", "never again")


@dataclass(frozen=True)
class ReviewReply:
    reply_text: str
    sentiment: str
    themes: tuple
    move_offline: bool
    do_not_say: tuple
    human_approval_required: bool = True

    def as_dict(self):
        return {
            "reply_text": self.reply_text, "sentiment": self.sentiment,
            "themes": list(self.themes), "move_offline": self.move_offline,
            "do_not_say": list(self.do_not_say),
            "human_approval_required": self.human_approval_required,
        }


def google_review_link(place_id: str) -> str:
    place_id = str(place_id or "").strip()
    if not place_id:
        raise ValueError("place_id must not be empty")
    return "https://search.google.com/local/writereview?placeid=" + quote(place_id, safe="")


def review_request_message(*, business: str, place_id: str,
                           customer_label: str = "") -> str:
    if not str(business).strip():
        raise ValueError("business must not be empty")
    greeting = f"Hello {customer_label}, thank" if customer_label else "Hello, thank"
    return (
        f"{greeting} you for choosing {business}. "
        "If you wish, please share an honest review here: "
        f"{google_review_link(place_id)} "
        "Honest reviews help us improve. Thank you!")


def review_reply(*, business: str, rating: int, review_text: str = "",
                 reviewer_name: str = "", phone: str = "",
                 owner_fix: str = "") -> ReviewReply:
    if not str(business).strip():
        raise ValueError("business must not be empty")
    if rating not in (1, 2, 3, 4, 5):
        raise ValueError("rating must be between 1 and 5")
    low = (review_text or "").lower()
    themes = tuple(name for name, words in _THEMES.items()
                   if any(word in low for word in words)) or ("other",)
    sentiment = "positive" if rating >= 4 else "mixed" if rating == 3 else "negative"
    move_offline = rating <= 2 or any(word in low for word in _COMPLAINT)
    first = str(reviewer_name).strip().split(" ")[0] if reviewer_name else ""
    thanks = f"Thank you, {first}." if first else "Thank you for your review."
    theme_text = themes[0] if themes[0] != "other" else "your experience"

    if sentiment == "positive":
        body = f"{thanks} We are glad {theme_text} worked well for you. We hope to welcome you again."
    elif sentiment == "mixed":
        body = (f"{thanks} We noted your point about {theme_text} and will "
                "work on it. Your feedback helps us improve.")
    else:
        body = (f"{thanks} We are sorry {theme_text} did not meet your "
                "expectation. We take this seriously.")
        if owner_fix:
            body += f" We have {owner_fix}."
        if phone:
            body += f" Please contact us on {phone} so we can help directly."
    reply = f"{body} - {business}"
    words = reply.split()
    if len(words) > 60:
        reply = " ".join(words[:60])

    do_not_say = [
        "Do not offer any incentive for a review.",
        "Do not ask the reviewer to change the rating.",
        "Do not argue in public or dispute the reviewer.",
    ]
    if move_offline:
        do_not_say.append("Do not promise a refund in public; resolve it offline.")
    return ReviewReply(reply, sentiment, themes, move_offline, tuple(do_not_say))
