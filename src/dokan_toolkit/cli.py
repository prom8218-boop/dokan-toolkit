"""Command-line interface: ``dokan <command> ...``."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from . import __version__
from .people import (
    credit_reminder,
    friction_audit,
    price_psychology,
    season_windows,
    tone_check,
    trust_audit,
)
from .links import google_maps_directions_link, google_maps_search_link, seo_check, slugify
from .money import emi_summary, gst_breakdown
from .payments import upi_link
from .phone import whatsapp_link
from .schema import local_business_json_ld
from .quote import quote_packet
from .ai_audit import ai_answer_audit
from .reviews import google_review_link, review_reply


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dokan",
        description="Free helpers for small local businesses in India.",
    )
    parser.add_argument("--version", action="version", version=f"dokan-toolkit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("whatsapp", help="WhatsApp click-to-chat link")
    p.add_argument("phone")
    p.add_argument("--message", default="")

    p = sub.add_parser("upi", help="UPI payment link")
    p.add_argument("vpa")
    p.add_argument("--name", required=True, help="payee (shop) name")
    p.add_argument("--amount", default=None)
    p.add_argument("--note", default="")

    p = sub.add_parser("gst", help="GST breakdown as JSON")
    p.add_argument("amount")
    p.add_argument("--rate", default="18")
    p.add_argument("--inclusive", action="store_true", help="amount already includes GST")

    p = sub.add_parser("emi", help="EMI summary as JSON")
    p.add_argument("principal")
    p.add_argument("--rate", required=True, help="annual interest rate in percent")
    p.add_argument("--months", required=True, type=int)

    p = sub.add_parser("maps", help="Google Maps search or directions link")
    p.add_argument("query", help="shop name + place, or the destination")
    p.add_argument("--directions", action="store_true")
    p.add_argument("--from", dest="origin", default="")
    p.add_argument("--mode", default="driving")

    p = sub.add_parser("slug", help="URL slug from a title")
    p.add_argument("title")

    p = sub.add_parser("seo", help="title/meta-description length check as JSON")
    p.add_argument("title")
    p.add_argument("--description", default="")

    p = sub.add_parser("trust", help="People Engine: trust audit as JSON")
    p.add_argument("--photos", type=int, default=0)
    p.add_argument("--reviews", type=int, default=0)
    p.add_argument("--rating", type=float, default=0)
    p.add_argument("--years", type=float, default=0)
    for flag in ("name-consistent", "phone", "whatsapp", "address", "hours",
                 "owner-replies", "price-visible", "owner-face"):
        p.add_argument(f"--{flag}", action="store_true")

    p = sub.add_parser("friction", help="People Engine: enquiry friction audit")
    p.add_argument("--steps", type=int, default=1)
    p.add_argument("--reply-minutes", type=int, default=15)
    p.add_argument("--price-visible", action="store_true")
    p.add_argument("--language-match", action="store_true")
    p.add_argument("--payment-options", type=int, default=1)
    p.add_argument("--form-fields", type=int, default=0)

    p = sub.add_parser("season", help="People Engine: upcoming demand seasons")
    p.add_argument("--type", dest="business_type", default="retail")
    p.add_argument("--date", default="", help="YYYY-MM-DD, default today")
    p.add_argument("--days", type=int, default=120)

    p = sub.add_parser("tone", help="People Engine: customer-message tone check")
    p.add_argument("message")

    p = sub.add_parser("credit", help="People Engine: polite credit reminder")
    p.add_argument("customer")
    p.add_argument("amount")
    p.add_argument("--days", type=int, default=0)
    p.add_argument("--language", default="english", help="english only")
    p.add_argument("--shop", default="")

    p = sub.add_parser("price", help="People Engine: honest price psychology")
    p.add_argument("prices", nargs="+")
    p.add_argument("--mrp", default=None)

    p = sub.add_parser("schema", help="LocalBusiness JSON-LD for a website")
    p.add_argument("name")
    p.add_argument("--type", dest="business_type", default="LocalBusiness")
    p.add_argument("--phone", default="")
    p.add_argument("--url", default="")
    p.add_argument("--locality", default="")
    p.add_argument("--region", default="")
    p.add_argument("--postal-code", default="")

    p = sub.add_parser("quote", help="priced quote packet for WhatsApp")
    p.add_argument("--business", required=True)
    p.add_argument("--customer", default="Guest")
    p.add_argument("--item", action="append", required=True,
                   help="name:qty:unit_price:gst_rate, repeatable")
    p.add_argument("--advance", type=int, default=50)
    p.add_argument("--upi", default="")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("review", help="draft a Google review reply")
    p.add_argument("--business", required=True)
    p.add_argument("--rating", type=int, required=True)
    p.add_argument("--text", default="")
    p.add_argument("--name", default="")
    p.add_argument("--phone", default="")

    p = sub.add_parser("review-link", help="Google review request link")
    p.add_argument("place_id")

    p = sub.add_parser("ai-audit", help="AI answer question sheet from shop JSON")
    p.add_argument("shop_json")
    p.add_argument("--answers", default="", help="answers JSON file")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "whatsapp":
            print(whatsapp_link(args.phone, args.message))
        elif args.command == "upi":
            print(upi_link(args.vpa, args.name, args.amount, args.note))
        elif args.command == "gst":
            result = gst_breakdown(args.amount, args.rate, inclusive=args.inclusive)
            print(json.dumps(result.as_dict(), indent=2))
        elif args.command == "emi":
            result = emi_summary(args.principal, args.rate, args.months)
            print(json.dumps(result.as_dict(), indent=2))
        elif args.command == "maps":
            if args.directions:
                print(google_maps_directions_link(args.query, args.origin, args.mode))
            else:
                print(google_maps_search_link(args.query))
        elif args.command == "slug":
            print(slugify(args.title))
        elif args.command == "seo":
            print(json.dumps(seo_check(args.title, args.description), indent=2))
        elif args.command == "trust":
            report = trust_audit({
                "name_consistent": args.name_consistent,
                "phone_visible": args.phone,
                "whatsapp_visible": args.whatsapp,
                "address_clear": args.address,
                "hours_listed": args.hours,
                "photos": args.photos,
                "reviews": args.reviews,
                "rating": args.rating,
                "owner_replies": args.owner_replies,
                "price_visible": args.price_visible,
                "owner_face": args.owner_face,
                "years_in_business": args.years,
            })
            print(json.dumps(report.as_dict(), indent=2, ensure_ascii=False))
        elif args.command == "friction":
            report = friction_audit(
                steps_to_enquire=args.steps,
                reply_minutes=args.reply_minutes,
                price_visible=args.price_visible,
                language_match=args.language_match,
                payment_options=args.payment_options,
                form_fields=args.form_fields,
            )
            print(json.dumps(report.as_dict(), indent=2, ensure_ascii=False))
        elif args.command == "season":
            on = date.fromisoformat(args.date) if args.date else None
            windows = season_windows(on, args.business_type, horizon_days=args.days)
            print(json.dumps([w.as_dict() for w in windows], indent=2, ensure_ascii=False))
        elif args.command == "tone":
            print(json.dumps(tone_check(args.message).as_dict(), indent=2, ensure_ascii=False))
        elif args.command == "credit":
            reminder = credit_reminder(
                args.customer, args.amount, args.days,
                language=args.language, shop_name=args.shop,
            )
            print(reminder.message)
        elif args.command == "price":
            print(json.dumps(price_psychology(args.prices, mrp=args.mrp), indent=2, ensure_ascii=False))
        elif args.command == "schema":
            data = local_business_json_ld(
                args.name,
                business_type=args.business_type,
                phone=args.phone,
                url=args.url,
                locality=args.locality,
                region=args.region,
                postal_code=args.postal_code,
            )
            print(json.dumps(data, indent=2, ensure_ascii=False))
        elif args.command == "quote":
            items = []
            for raw in args.item:
                name, qty, price, rate = raw.rsplit(":", 3)
                items.append({"name": name, "qty": int(float(qty)) if float(qty).is_integer() else float(qty),
                              "unit_price": price, "gst_rate": rate})
            packet = quote_packet(business=args.business,
                                  customer_label=args.customer, items=items,
                                  advance_percent=args.advance, upi_vpa=args.upi)
            print(json.dumps(packet.as_dict(), indent=2, ensure_ascii=False)
                  if args.json else packet.whatsapp_text)
        elif args.command == "review":
            reply = review_reply(business=args.business, rating=args.rating,
                                 review_text=args.text, reviewer_name=args.name,
                                 phone=args.phone)
            print(reply.reply_text)
        elif args.command == "review-link":
            print(google_review_link(args.place_id))
        elif args.command == "ai-audit":
            with open(args.shop_json, encoding="utf-8") as fh:
                shop = json.load(fh)
            answers = None
            if args.answers:
                with open(args.answers, encoding="utf-8") as fh:
                    answers = json.load(fh)
            print(json.dumps(ai_answer_audit(shop, answers).as_dict(),
                             indent=2, ensure_ascii=False))
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
