"""dokan-toolkit: small, free helpers for local businesses in India."""

from .people import (
    CreditReminder,
    FrictionReport,
    SeasonWindow,
    ToneReport,
    TrustReport,
    credit_reminder,
    friction_audit,
    next_best_action,
    price_psychology,
    season_windows,
    tone_check,
    trust_audit,
)
from .future import AgentReport, Intent, agent_readiness, consent_message, detect_intent, llms_txt
from .truth import TruthPack, truth_pack
from .trust_seed import TrustSeedPlan, trust_seed_plan
from .links import (
    google_maps_directions_link,
    google_maps_search_link,
    seo_check,
    slugify,
)
from .money import (EmiSummary, GstBreakdown, InvoiceLine, InvoiceTotals,
                    emi_summary, gst_breakdown, invoice_totals)
from .payments import upi_link
from .phone import normalize_indian_phone, whatsapp_link
from .schema import local_business_json_ld
from .quote import QuotePacket, quote_packet
from .ai_audit import AiAnswerAudit, ai_answer_audit
from .rate_limit import RateLimitResult, TokenBucketLimiter
from .reviews import ReviewReply, google_review_link, review_reply, review_request_message

__version__ = "0.8.0"

__all__ = [
    "AgentReport",
    "TruthPack",
    "truth_pack",
    "TrustSeedPlan",
    "trust_seed_plan",
    "CreditReminder",
    "Intent",
    "agent_readiness",
    "consent_message",
    "detect_intent",
    "llms_txt",
    "EmiSummary",
    "FrictionReport",
    "SeasonWindow",
    "ToneReport",
    "TrustReport",
    "credit_reminder",
    "friction_audit",
    "next_best_action",
    "price_psychology",
    "season_windows",
    "tone_check",
    "trust_audit",
    "GstBreakdown", "InvoiceLine", "InvoiceTotals", "invoice_totals",
    "__version__",
    "emi_summary",
    "google_maps_directions_link",
    "google_maps_search_link",
    "gst_breakdown",
    "local_business_json_ld",
    "normalize_indian_phone",
    "seo_check",
    "slugify",
    "upi_link",
    "whatsapp_link",
    "QuotePacket", "quote_packet",
    "AiAnswerAudit", "ai_answer_audit",
    "RateLimitResult", "TokenBucketLimiter",
    "ReviewReply", "review_reply", "google_review_link",
    "review_request_message",
]
