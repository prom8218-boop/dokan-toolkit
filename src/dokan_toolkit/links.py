"""Google Maps links, URL slugs and a small SEO length checker."""

from __future__ import annotations

import re
import unicodedata
from urllib.parse import quote_plus

_TRAVEL_MODES = {"driving", "walking", "bicycling", "transit", "two-wheeler"}


def google_maps_search_link(query: str) -> str:
    """Link that opens a Google Maps search, e.g. a shop name + town."""
    query = query.strip()
    if not query:
        raise ValueError("query must not be empty")
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(query)}"


def google_maps_directions_link(
    destination: str, origin: str = "", travel_mode: str = "driving"
) -> str:
    """Link that opens Google Maps directions to a destination."""
    destination = destination.strip()
    if not destination:
        raise ValueError("destination must not be empty")
    if travel_mode not in _TRAVEL_MODES:
        raise ValueError(
            f"travel_mode must be one of {sorted(_TRAVEL_MODES)}, got {travel_mode!r}"
        )
    link = (
        "https://www.google.com/maps/dir/?api=1"
        f"&destination={quote_plus(destination)}&travelmode={travel_mode}"
    )
    if origin.strip():
        link += f"&origin={quote_plus(origin.strip())}"
    return link


def slugify(text: str) -> str:
    """Turn a page/product title into a clean lowercase URL slug."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if not slug:
        raise ValueError(f"cannot make a slug from {text!r}")
    return slug


def seo_check(title: str, description: str = "") -> dict[str, object]:
    """Check title/meta-description lengths against common search limits.

    This is a writing aid, not a ranking promise: it only flags text that
    search engines are likely to truncate.
    """
    title = title.strip()
    description = description.strip()
    warnings: list[str] = []
    if not title:
        warnings.append("title is empty")
    elif len(title) < 15:
        warnings.append("title is very short; add the service and place")
    elif len(title) > 60:
        warnings.append("title is over 60 characters and may be truncated")
    if not description:
        warnings.append("meta description is empty")
    elif len(description) < 70:
        warnings.append("meta description is short; aim for 70-160 characters")
    elif len(description) > 160:
        warnings.append("meta description is over 160 characters and may be truncated")
    return {
        "title_length": len(title),
        "description_length": len(description),
        "ok": not warnings,
        "warnings": warnings,
    }
