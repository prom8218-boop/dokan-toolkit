// dokan.hpp — dokan-toolkit C++17 port.
//
// Offline, ethical helpers for Indian small businesses: phone
// normalisation, WhatsApp / UPI link builders, GST breakdown,
// slugify and a message tone check.
//
// Link builders only: nothing here sends a message or touches money.
// The customer taps the link and approves in their own app.
// No network, no API keys, no fake reviews/prices/scarcity.
//
// Behaviour is pinned by ../../conformance/fixtures.json (generated
// from the Python core). Money is integer paise (std::int64_t);
// decimal inputs are parsed exactly, never via binary floating
// point. Invalid input throws std::invalid_argument.
#pragma once

#include <cstdint>
#include <optional>
#include <string>

namespace dokan {

// Normalise an Indian mobile number to 10 digits.
// Accepts "98765 43210", "+91-98765-43210", "09876543210",
// "919876543210". Throws std::invalid_argument otherwise.
std::string normalize_phone(const std::string& phone);

// Build "https://wa.me/91<10-digit>" plus "?text=<percent-encoded>"
// when the trimmed message is non-empty. Encoding: unreserved
// A-Za-z0-9_.-~ and '/' are kept, space is %20 (never '+'),
// everything else is %XX uppercase hex over the UTF-8 bytes.
std::string whatsapp_link(const std::string& phone,
                          const std::string& message = "");

// Build a UPI deep link:
//   upi://pay?pa=<vpa>&pn=<payee>[&am=<2dp>&cu=INR][&tn=<note>]
// Values are form-encoded: space is '+', unreserved A-Za-z0-9_.-~
// '*' encoded %2A, everything else %XX uppercase hex UTF-8.
// amount is a plain decimal string (e.g. "499", "10.5") or
// std::nullopt for no amount; it must be > 0 with at most two
// decimal places. The customer approves in their own UPI app;
// this only builds the link.
std::string upi_link(const std::string& vpa,
                     const std::string& payee_name,
                     std::optional<std::string> amount = std::nullopt,
                     const std::string& note = "");

// GST split in integer paise. cgst_paise + sgst_paise == gst_paise.
struct GstBreakdown {
    std::int64_t base_paise = 0;
    std::int64_t gst_paise = 0;
    std::int64_t total_paise = 0;
    std::int64_t cgst_paise = 0;
    std::int64_t sgst_paise = 0;

    // 2dp rupee strings, e.g. "1180.50".
    std::string base_amount() const;
    std::string gst_amount() const;
    std::string total_amount() const;
    std::string cgst() const;
    std::string sgst() const;
};

// GST breakdown with ROUND_HALF_UP to paise.
// amount / rate_percent are plain decimal strings (e.g. "1234.56",
// "18", "2.5"). amount must be >= 0, rate between 0 and 100.
// inclusive=true means amount already contains GST.
// Exclusive: base=round(amount), gst=round(base*rate/100).
// Inclusive: total=round(amount), base=round(total*100/(100+rate)).
// cgst=round_half_up(gst/2), sgst=gst-cgst.
GstBreakdown gst_breakdown(const std::string& amount,
                           const std::string& rate_percent,
                           bool inclusive = false);

// Format paise as a 2dp rupee string, e.g. 118050 -> "1180.50".
std::string format_paise(std::int64_t paise);

// URL slug: fold common Latin accents to ASCII (see dokan.cpp for
// the exact table), lowercase, replace each run of non [a-z0-9]
// with one '-', trim '-'. Other non-ASCII characters are dropped,
// matching the Python core's NFKD + ASCII-drop for the covered
// ranges. Throws std::invalid_argument when nothing slug-able
// remains. Input is UTF-8.
std::string slugify(const std::string& text);

struct ToneReport {
    int score = 0;       // 0..100
    std::string grade;   // "warm" | "okay" | "pushy" | "harmful"
};

// People Engine tone check: exact score + grade per the conformance
// fixtures (caps, '!' count, pressure words, shame words, greeting,
// length). Word matching is ASCII-case-insensitive substring search.
// Empty/whitespace message throws std::invalid_argument.
ToneReport tone_check(const std::string& message);

}  // namespace dokan
