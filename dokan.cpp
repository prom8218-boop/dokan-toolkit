// dokan.cpp — dokan-toolkit C++17 port. See dokan.hpp.
//
// No external libraries, no floating point for money. Intermediate
// money products use __int128 (GCC/Clang on 64-bit targets); inputs
// are range-checked so results fit in std::int64_t paise.
#include "dokan.hpp"

#include <array>
#include <limits>
#include <stdexcept>
#include <string_view>

namespace dokan {
namespace {

bool is_ascii_space(char c) {
    return c == ' ' || c == '\t' || c == '\n' || c == '\r' ||
           c == '\f' || c == '\v';
}

bool is_digit(char c) { return c >= '0' && c <= '9'; }

bool is_alnum_ascii(char c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
           (c >= '0' && c <= '9');
}

char ascii_lower(char c) {
    return (c >= 'A' && c <= 'Z') ? static_cast<char>(c - 'A' + 'a') : c;
}

std::string_view trim(std::string_view s) {
    while (!s.empty() && is_ascii_space(s.front())) s.remove_prefix(1);
    while (!s.empty() && is_ascii_space(s.back())) s.remove_suffix(1);
    return s;
}

bool is_unreserved(unsigned char c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
           (c >= '0' && c <= '9') || c == '_' || c == '.' ||
           c == '-' || c == '~';
}

// Percent-encode. keep_slash: WhatsApp rule ('/' kept, space %20).
// form: UPI rule (space '+', '*' encoded).
std::string encode(std::string_view s, bool keep_slash, bool form) {
    static constexpr char kHex[] = "0123456789ABCDEF";
    std::string out;
    out.reserve(s.size());
    for (char ch : s) {
        const auto c = static_cast<unsigned char>(ch);
        if (is_unreserved(c) || (keep_slash && c == '/')) {
            out += static_cast<char>(c);
        } else if (form && c == ' ') {
            out += '+';
        } else {
            out += '%';
            out += kHex[c >> 4];
            out += kHex[c & 0x0F];
        }
    }
    return out;
}

// ---- exact decimal parsing (plain decimal strings, no exponent) ----

struct Decimal {
    bool negative = false;
    __int128 mantissa = 0;  // absolute value, digits only
    int scale = 0;          // number of fraction digits
};

// Grammar: [+-]? (digits ['.' [digits]] | '.' digits), surrounding
// ASCII whitespace allowed. Limits: <= 15 integer digits and
// <= 9 fraction digits (far beyond shop amounts/rates).
Decimal parse_decimal(const std::string& s, const char* field) {
    const std::string_view t = trim(s);
    if (t.empty())
        throw std::invalid_argument(std::string(field) + " must be a number");

    Decimal d;
    std::size_t i = 0;
    if (t[i] == '+' || t[i] == '-') {
        d.negative = (t[i] == '-');
        ++i;
    }
    int int_digits = 0, frac_digits = 0;
    bool seen_dot = false;
    for (; i < t.size(); ++i) {
        const char c = t[i];
        if (c == '.') {
            if (seen_dot)
                throw std::invalid_argument(std::string(field) +
                                            " must be a number");
            seen_dot = true;
        } else if (is_digit(c)) {
            if (seen_dot) {
                if (++frac_digits > 9)
                    throw std::invalid_argument(std::string(field) +
                                                " has too many decimals");
            } else {
                if (++int_digits > 15)
                    throw std::invalid_argument(std::string(field) +
                                                " is too large");
            }
            d.mantissa = d.mantissa * 10 + (c - '0');
        } else {
            throw std::invalid_argument(std::string(field) +
                                        " must be a number");
        }
    }
    if (int_digits == 0 && frac_digits == 0)
        throw std::invalid_argument(std::string(field) + " must be a number");
    d.scale = frac_digits;
    return d;
}

__int128 pow10_int(int n) {
    __int128 r = 1;
    while (n-- > 0) r *= 10;
    return r;
}

// round_half_up(num / den) for num >= 0, den > 0.
__int128 round_half_up_div(__int128 num, __int128 den) {
    __int128 q = num / den;
    const __int128 r = num % den;
    if (2 * r >= den) ++q;
    return q;
}

// Decimal rupees -> paise, ROUND_HALF_UP. Caller checked the sign.
__int128 decimal_to_paise_rounded(const Decimal& d) {
    return round_half_up_div(d.mantissa * 100, pow10_int(d.scale));
}

// ^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$
bool valid_vpa(std::string_view v) {
    const std::size_t at = v.find('@');
    if (at == std::string_view::npos) return false;
    if (v.find('@', at + 1) != std::string_view::npos) return false;
    if (at < 2) return false;
    if (!is_alnum_ascii(v[0])) return false;
    for (std::size_t i = 1; i < at; ++i) {
        const char c = v[i];
        if (!is_alnum_ascii(c) && c != '.' && c != '_' && c != '-')
            return false;
    }
    const std::string_view handle = v.substr(at + 1);
    if (handle.size() < 2) return false;
    const char first = handle[0];
    if (!((first >= 'A' && first <= 'Z') ||
          (first >= 'a' && first <= 'z')))
        return false;
    for (std::size_t i = 1; i < handle.size(); ++i) {
        if (!is_alnum_ascii(handle[i])) return false;
    }
    return true;
}

// Decode one UTF-8 codepoint at s[pos]. Returns bytes consumed
// (>= 1); invalid bytes yield cp = 0xFFFFFFFF and consume 1 byte.
std::size_t utf8_decode(std::string_view s, std::size_t pos,
                        std::uint32_t& cp) {
    const auto byte = [&s](std::size_t i) {
        return static_cast<unsigned char>(s[i]);
    };
    const unsigned char c = byte(pos);
    const std::size_t remaining = s.size() - pos;
    if (c < 0x80) {
        cp = c;
        return 1;
    }
    if ((c & 0xE0) == 0xC0 && remaining >= 2 &&
        (byte(pos + 1) & 0xC0) == 0x80) {
        cp = (static_cast<std::uint32_t>(c & 0x1F) << 6) |
             (byte(pos + 1) & 0x3F);
        if (cp >= 0x80) return 2;
    } else if ((c & 0xF0) == 0xE0 && remaining >= 3 &&
               (byte(pos + 1) & 0xC0) == 0x80 &&
               (byte(pos + 2) & 0xC0) == 0x80) {
        cp = (static_cast<std::uint32_t>(c & 0x0F) << 12) |
             (static_cast<std::uint32_t>(byte(pos + 1) & 0x3F) << 6) |
             (byte(pos + 2) & 0x3F);
        if (cp >= 0x800 && !(cp >= 0xD800 && cp <= 0xDFFF)) return 3;
    } else if ((c & 0xF8) == 0xF0 && remaining >= 4 &&
               (byte(pos + 1) & 0xC0) == 0x80 &&
               (byte(pos + 2) & 0xC0) == 0x80 &&
               (byte(pos + 3) & 0xC0) == 0x80) {
        cp = (static_cast<std::uint32_t>(c & 0x07) << 18) |
             (static_cast<std::uint32_t>(byte(pos + 1) & 0x3F) << 12) |
             (static_cast<std::uint32_t>(byte(pos + 2) & 0x3F) << 6) |
             (byte(pos + 3) & 0x3F);
        if (cp >= 0x10000 && cp <= 0x10FFFF) return 4;
    }
    cp = 0xFFFFFFFFu;
    return 1;
}

// Fold a non-ASCII codepoint to lowercase ASCII letters, or return
// an empty view to drop it (the Python core drops non-ASCII after
// NFKD). Covers the Latin-1 letters and common Latin Extended-A
// letters whose NFKD decomposition is an ASCII letter + combining
// marks, plus a few compatibility forms (fullwidth, ligatures,
// superscripts). Letters with no NFKD decomposition (æ, ß, ø, ð,
// þ, œ, đ, ł...) are dropped, exactly as the Python core drops
// them. Scripts such as Bengali/Devanagari are dropped. This is a
// documented subset of full Unicode NFKD, not a complete
// implementation.
std::string_view fold_codepoint(std::uint32_t cp, char& single) {
    char ch = 0;
    if (cp >= 0xFF10 && cp <= 0xFF19) ch = static_cast<char>('0' + (cp - 0xFF10));
    else if (cp >= 0xFF21 && cp <= 0xFF3A) ch = static_cast<char>('a' + (cp - 0xFF21));
    else if (cp >= 0xFF41 && cp <= 0xFF5A) ch = static_cast<char>('a' + (cp - 0xFF41));
    else if (cp == 0x00B9) ch = '1';
    else if (cp == 0x00B2) ch = '2';
    else if (cp == 0x00B3) ch = '3';
    else if (cp >= 0x00C0 && cp <= 0x00C5) ch = 'a';
    else if (cp == 0x00C7) ch = 'c';
    else if (cp >= 0x00C8 && cp <= 0x00CB) ch = 'e';
    else if (cp >= 0x00CC && cp <= 0x00CF) ch = 'i';
    else if (cp == 0x00D1) ch = 'n';
    else if (cp >= 0x00D2 && cp <= 0x00D6) ch = 'o';
    else if (cp >= 0x00D9 && cp <= 0x00DC) ch = 'u';
    else if (cp == 0x00DD) ch = 'y';
    else if (cp >= 0x00E0 && cp <= 0x00E5) ch = 'a';
    else if (cp == 0x00E7) ch = 'c';
    else if (cp >= 0x00E8 && cp <= 0x00EB) ch = 'e';
    else if (cp >= 0x00EC && cp <= 0x00EF) ch = 'i';
    else if (cp == 0x00F1) ch = 'n';
    else if (cp >= 0x00F2 && cp <= 0x00F6) ch = 'o';
    else if (cp >= 0x00F9 && cp <= 0x00FC) ch = 'u';
    else if (cp == 0x00FD || cp == 0x00FF) ch = 'y';
    else if (cp >= 0x0100 && cp <= 0x0105) ch = 'a';
    else if (cp >= 0x0106 && cp <= 0x010D) ch = 'c';
    else if (cp == 0x010E || cp == 0x010F) ch = 'd';
    else if (cp >= 0x0112 && cp <= 0x011B) ch = 'e';
    else if (cp >= 0x011C && cp <= 0x0123) ch = 'g';
    else if (cp == 0x0124 || cp == 0x0125) ch = 'h';
    else if (cp >= 0x0128 && cp <= 0x0130) ch = 'i';
    else if (cp == 0x0132 || cp == 0x0133) return "ij";
    else if (cp == 0x0134 || cp == 0x0135) ch = 'j';
    else if (cp == 0x0136 || cp == 0x0137) ch = 'k';
    else if (cp >= 0x0139 && cp <= 0x0140) ch = 'l';
    else if (cp >= 0x0143 && cp <= 0x0149) ch = 'n';
    else if (cp >= 0x014C && cp <= 0x0151) ch = 'o';
    else if (cp >= 0x0154 && cp <= 0x0159) ch = 'r';
    else if (cp >= 0x015A && cp <= 0x0161) ch = 's';
    else if (cp >= 0x0162 && cp <= 0x0165) ch = 't';
    else if (cp >= 0x0168 && cp <= 0x0173) ch = 'u';
    else if (cp == 0x0174 || cp == 0x0175) ch = 'w';
    else if (cp >= 0x0176 && cp <= 0x0178) ch = 'y';
    else if (cp >= 0x0179 && cp <= 0x017E) ch = 'z';
    else if (cp == 0x017F) ch = 's';
    else if (cp == 0x01A0 || cp == 0x01A1) ch = 'o';
    else if (cp == 0x01AF || cp == 0x01B0) ch = 'u';
    else if (cp == 0xFB00) return "ff";
    else if (cp == 0xFB01) return "fi";
    else if (cp == 0xFB02) return "fl";
    else if (cp == 0xFB03) return "ffi";
    else if (cp == 0xFB04) return "ffl";
    else return {};

    single = ch;
    return std::string_view(&single, 1);
}

// ASCII-case-insensitive substring search; needle is lowercase ASCII.
bool contains_ci(std::string_view hay, std::string_view needle) {
    if (needle.empty() || needle.size() > hay.size()) return false;
    for (std::size_t i = 0; i + needle.size() <= hay.size(); ++i) {
        std::size_t j = 0;
        while (j < needle.size() &&
               ascii_lower(hay[i + j]) == needle[j])
            ++j;
        if (j == needle.size()) return true;
    }
    return false;
}

constexpr std::array<std::string_view, 13> kPressureWords = {
    "hurry", "last chance", "only today", "offer ends", "buy now",
    "limited offer", "act fast", "jaldi", "taratari", "ajkei",
    "shesh sujog", "miss korben na", "ekhuni kinun"};
constexpr std::array<std::string_view, 8> kShameWords = {
    "shame", "lojja", "chor", "fraud", "police", "court",
    "threat", "baje lok"};
constexpr std::array<std::string_view, 10> kGreetings = {
    "namaskar", "namaste", "hello", "hi", "assalamu", "salaam",
    "good morning", "good evening", "dhonnobad", "thank"};

}  // namespace

std::string normalize_phone(const std::string& phone) {
    std::string digits;
    for (char c : phone) {
        if (is_digit(c)) digits += c;
    }
    std::string_view d = digits;
    if (d.size() == 12 && d.substr(0, 2) == "91") {
        d.remove_prefix(2);
    } else if (d.size() == 11 && d.front() == '0') {
        d.remove_prefix(1);
    }
    if (d.size() != 10)
        throw std::invalid_argument(
            "expected a 10-digit Indian mobile number");
    if (d.front() < '6' || d.front() > '9')
        throw std::invalid_argument(
            "Indian mobile numbers start with 6, 7, 8 or 9");
    return std::string(d);
}

std::string whatsapp_link(const std::string& phone,
                          const std::string& message) {
    std::string link = "https://wa.me/91" + normalize_phone(phone);
    const std::string_view msg = trim(message);
    if (!msg.empty()) link += "?text=" + encode(msg, true, false);
    return link;
}

std::string upi_link(const std::string& vpa,
                     const std::string& payee_name,
                     std::optional<std::string> amount,
                     const std::string& note) {
    const std::string_view v = trim(vpa);
    if (!valid_vpa(v))
        throw std::invalid_argument("invalid UPI id (VPA)");
    const std::string_view payee = trim(payee_name);
    if (payee.empty())
        throw std::invalid_argument("payee_name must not be empty");

    std::string link = "upi://pay?pa=" + encode(v, false, true) +
                       "&pn=" + encode(payee, false, true);
    if (amount.has_value()) {
        const Decimal d = parse_decimal(*amount, "amount");
        if (d.negative || d.mantissa == 0)
            throw std::invalid_argument("amount must be greater than zero");
        const __int128 num = d.mantissa * 100;
        const __int128 den = pow10_int(d.scale);
        if (num % den != 0)
            throw std::invalid_argument(
                "amount can have at most two decimal places");
        const __int128 paise = num / den;
        if (paise > std::numeric_limits<std::int64_t>::max())
            throw std::invalid_argument("amount is too large");
        link += "&am=" +
                format_paise(static_cast<std::int64_t>(paise)) +
                "&cu=INR";
    }
    const std::string_view n = trim(note);
    if (!n.empty()) link += "&tn=" + encode(n, false, true);
    return link;
}

std::string format_paise(std::int64_t paise) {
    const std::uint64_t mag =
        paise < 0 ? static_cast<std::uint64_t>(-(paise + 1)) + 1u
                  : static_cast<std::uint64_t>(paise);
    std::string out = paise < 0 ? "-" : "";
    out += std::to_string(mag / 100);
    out += '.';
    out += static_cast<char>('0' + (mag % 100) / 10);
    out += static_cast<char>('0' + (mag % 100) % 10);
    return out;
}

std::string GstBreakdown::base_amount() const {
    return format_paise(base_paise);
}
std::string GstBreakdown::gst_amount() const {
    return format_paise(gst_paise);
}
std::string GstBreakdown::total_amount() const {
    return format_paise(total_paise);
}
std::string GstBreakdown::cgst() const { return format_paise(cgst_paise); }
std::string GstBreakdown::sgst() const { return format_paise(sgst_paise); }

GstBreakdown gst_breakdown(const std::string& amount,
                           const std::string& rate_percent,
                           bool inclusive) {
    const Decimal amt = parse_decimal(amount, "amount");
    const Decimal rate = parse_decimal(rate_percent, "rate_percent");
    if (amt.negative && amt.mantissa != 0)
        throw std::invalid_argument("amount must not be negative");
    if ((rate.negative && rate.mantissa != 0) ||
        rate.mantissa > 100 * pow10_int(rate.scale))
        throw std::invalid_argument(
            "rate_percent must be between 0 and 100");

    __int128 base, gst, total;
    if (inclusive) {
        const __int128 rs = pow10_int(rate.scale);
        total = decimal_to_paise_rounded(amt);
        // base = round(total * 100 / (100 + rate))
        base = round_half_up_div(total * 100 * rs,
                                 100 * rs + rate.mantissa);
        gst = total - base;
    } else {
        base = decimal_to_paise_rounded(amt);
        // gst = round(base * rate / 100)
        gst = round_half_up_div(base * rate.mantissa,
                                100 * pow10_int(rate.scale));
        total = base + gst;
    }
    const __int128 limit =
        static_cast<__int128>(std::numeric_limits<std::int64_t>::max()) / 4;
    if (base > limit || gst > limit || total > limit)
        throw std::invalid_argument("amount is too large");

    const __int128 cgst = (gst + 1) / 2;  // round_half_up(gst / 2)
    GstBreakdown r;
    r.base_paise = static_cast<std::int64_t>(base);
    r.gst_paise = static_cast<std::int64_t>(gst);
    r.total_paise = static_cast<std::int64_t>(total);
    r.cgst_paise = static_cast<std::int64_t>(cgst);
    r.sgst_paise = static_cast<std::int64_t>(gst - cgst);
    return r;
}

std::string slugify(const std::string& text) {
    std::string out;
    bool emitted = false, pending_sep = false;
    const std::string_view s = text;
    std::size_t i = 0;
    while (i < s.size()) {
        std::uint32_t cp = 0;
        i += utf8_decode(s, i, cp);

        if (cp < 0x80) {
            const char c = static_cast<char>(cp);
            if (is_alnum_ascii(c)) {
                if (pending_sep && emitted) out += '-';
                pending_sep = false;
                out += ascii_lower(c);
                emitted = true;
            } else {
                pending_sep = true;
            }
        } else if (cp >= 0x0300 && cp <= 0x036F) {
            // combining mark: dropped, like NFKD + ASCII-drop
        } else {
            char single = 0;
            const std::string_view folded = fold_codepoint(cp, single);
            if (!folded.empty()) {
                if (pending_sep && emitted) out += '-';
                pending_sep = false;
                out += folded;
                emitted = true;
            }
            // other non-ASCII: dropped, NOT a separator (matches
            // the Python core, which drops before hyphenating)
        }
    }
    if (!emitted)
        throw std::invalid_argument("cannot make a slug from input");
    return out;
}

ToneReport tone_check(const std::string& message) {
    const std::string_view text = trim(message);
    if (text.empty())
        throw std::invalid_argument("message must not be empty");

    // ASCII letters/caps (fixtures are ASCII; the Python core counts
    // Unicode letters — documented limitation). Length counts UTF-8
    // codepoints, like Python's len().
    std::size_t letters = 0, caps = 0, bangs = 0, chars = 0;
    for (char ch : text) {
        const auto c = static_cast<unsigned char>(ch);
        if ((c & 0xC0) != 0x80) ++chars;
        if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) {
            ++letters;
            if (c >= 'A' && c <= 'Z') ++caps;
        } else if (c == '!') {
            ++bangs;
        }
    }

    int score = 100;
    if (letters > 12 && 5 * caps > 2 * letters) score -= 25;
    if (bangs > 2) score -= 15;

    int pressure_hits = 0;
    for (std::string_view w : kPressureWords) {
        if (contains_ci(text, w)) ++pressure_hits;
    }
    if (pressure_hits > 0) {
        const int penalty = 12 * pressure_hits;
        score -= penalty > 30 ? 30 : penalty;
    }
    for (std::string_view w : kShameWords) {
        if (contains_ci(text, w)) {
            score -= 40;
            break;
        }
    }
    bool greeted = false;
    for (std::string_view w : kGreetings) {
        if (contains_ci(text, w)) greeted = true;
    }
    if (!greeted) score -= 10;
    if (chars > 600) score -= 10;

    if (score < 0) score = 0;
    ToneReport r;
    r.score = score;
    r.grade = score >= 80 ? "warm"
              : score >= 55 ? "okay"
              : score >= 30 ? "pushy"
                            : "harmful";
    return r;
}

}  // namespace dokan
