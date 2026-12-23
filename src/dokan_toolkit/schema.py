"""schema.org ``LocalBusiness`` JSON-LD for a shop website."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from .phone import normalize_indian_phone

_DAYS = {
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
}
_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _check_url(url: str, field: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"{field} must be a full http(s) URL, got {url!r}")
    return url


def local_business_json_ld(
    name: str,
    *,
    business_type: str = "LocalBusiness",
    phone: str = "",
    url: str = "",
    street_address: str = "",
    locality: str = "",
    region: str = "",
    postal_code: str = "",
    opening_hours: list[dict[str, str]] | None = None,
    same_as: list[str] | None = None,
) -> dict[str, object]:
    """Build a JSON-LD dict a shop can paste into its website ``<head>``.

    ``opening_hours`` entries look like
    ``{"day": "Monday", "opens": "09:00", "closes": "21:00"}``.
    Only fields the caller supplies are included, so nothing is invented.
    """
    name = name.strip()
    if not name:
        raise ValueError("name must not be empty")
    if not business_type.strip():
        raise ValueError("business_type must not be empty")

    data: dict[str, object] = {
        "@context": "https://schema.org",
        "@type": business_type.strip(),
        "name": name,
    }
    if phone:
        data["telephone"] = "+91" + normalize_indian_phone(phone)
    if url:
        data["url"] = _check_url(url.strip(), "url")

    address = {
        key: value.strip()
        for key, value in {
            "streetAddress": street_address,
            "addressLocality": locality,
            "addressRegion": region,
            "postalCode": postal_code,
        }.items()
        if value.strip()
    }
    if address:
        data["address"] = {"@type": "PostalAddress", **address, "addressCountry": "IN"}

    if opening_hours:
        specs = []
        for entry in opening_hours:
            day = str(entry.get("day", "")).strip()
            opens = str(entry.get("opens", "")).strip()
            closes = str(entry.get("closes", "")).strip()
            if day.lower() not in _DAYS:
                raise ValueError(f"invalid day in opening_hours: {day!r}")
            if not _TIME.match(opens) or not _TIME.match(closes):
                raise ValueError("opening_hours times must look like '09:00'")
            specs.append(
                {
                    "@type": "OpeningHoursSpecification",
                    "dayOfWeek": day.title(),
                    "opens": opens,
                    "closes": closes,
                }
            )
        data["openingHoursSpecification"] = specs

    if same_as:
        data["sameAs"] = [_check_url(link.strip(), "same_as") for link in same_as]
    return data
