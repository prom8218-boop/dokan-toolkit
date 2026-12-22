/*
 * dokan.c — dokan-toolkit C11 port. See dokan.h.
 *
 * No external libraries, no allocation, no floating point for money.
 * Intermediate money products use __int128 (GCC/Clang on 64-bit
 * targets); inputs are range-checked so results fit in int64_t paise.
 */
#include "dokan.h"

#include <string.h>

/* ------------------------------------------------------------------ */
/* small helpers                                                       */
/* ------------------------------------------------------------------ */

static int is_ascii_space(char c)
{
    return c == ' ' || c == '\t' || c == '\n' || c == '\r' ||
           c == '\f' || c == '\v';
}

static int is_digit(char c) { return c >= '0' && c <= '9'; }

static char ascii_lower(char c)
{
    return (c >= 'A' && c <= 'Z') ? (char)(c - 'A' + 'a') : c;
}

/* Trimmed view of a string (ASCII whitespace). s must not be NULL. */
typedef struct {
    const char *ptr;
    size_t len;
} slice;

static slice trim_slice(const char *s)
{
    slice r;
    size_t n = strlen(s);
    size_t a = 0;
    while (a < n && is_ascii_space(s[a])) a++;
    while (n > a && is_ascii_space(s[n - 1])) n--;
    r.ptr = s + a;
    r.len = n - a;
    return r;
}

/* Bounded output builder: writes only while there is room, remembers
 * overflow so the caller can report DOKAN_ERR_BUFFER_TOO_SMALL. */
typedef struct {
    char *out;
    size_t cap;
    size_t len;
    int overflow;
} builder;

static void buf_putc(builder *b, char c)
{
    if (b->len + 1 < b->cap) {
        b->out[b->len] = c;
    } else {
        b->overflow = 1;
    }
    b->len++;
}

static void buf_putn(builder *b, const char *s, size_t n)
{
    size_t i;
    for (i = 0; i < n; i++) buf_putc(b, s[i]);
}

static void buf_puts(builder *b, const char *s)
{
    buf_putn(b, s, strlen(s));
}

static int buf_finish(builder *b)
{
    if (b->overflow || b->len + 1 > b->cap) {
        if (b->cap > 0) b->out[0] = '\0';
        return DOKAN_ERR_BUFFER_TOO_SMALL;
    }
    b->out[b->len] = '\0';
    return DOKAN_OK;
}

static int is_unreserved(unsigned char c)
{
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
           (c >= '0' && c <= '9') || c == '_' || c == '.' ||
           c == '-' || c == '~';
}

/* Percent-encode a slice. keep_slash: WhatsApp rule ('/' kept,
 * space %20). form: UPI rule (space '+', '*' encoded). */
static void buf_put_encoded(builder *b, slice s, int keep_slash, int form)
{
    static const char hex[] = "0123456789ABCDEF";
    size_t i;
    for (i = 0; i < s.len; i++) {
        unsigned char c = (unsigned char)s.ptr[i];
        if (is_unreserved(c) || (keep_slash && c == '/')) {
            buf_putc(b, (char)c);
        } else if (form && c == ' ') {
            buf_putc(b, '+');
        } else {
            buf_putc(b, '%');
            buf_putc(b, hex[c >> 4]);
            buf_putc(b, hex[c & 0x0F]);
        }
    }
}

/* ------------------------------------------------------------------ */
/* exact decimal parsing (plain decimal strings, no exponent)          */
/* ------------------------------------------------------------------ */

typedef struct {
    int negative;
    __int128 mantissa; /* absolute value, digits only */
    int scale;         /* number of fraction digits */
} decimal;

/* Grammar: [+-]? (digits ['.' [digits]] | '.' digits), surrounding
 * ASCII whitespace allowed. Limits: <= 15 integer digits and
 * <= 9 fraction digits (far beyond shop amounts/rates). */
static int parse_decimal(const char *s, decimal *out)
{
    slice t;
    size_t i = 0;
    int int_digits = 0, frac_digits = 0, seen_dot = 0;
    __int128 m = 0;

    if (s == NULL) return DOKAN_ERR_INVALID;
    t = trim_slice(s);
    if (t.len == 0) return DOKAN_ERR_INVALID;

    out->negative = 0;
    if (t.ptr[i] == '+' || t.ptr[i] == '-') {
        out->negative = (t.ptr[i] == '-');
        i++;
    }
    for (; i < t.len; i++) {
        char c = t.ptr[i];
        if (c == '.') {
            if (seen_dot) return DOKAN_ERR_INVALID;
            seen_dot = 1;
        } else if (is_digit(c)) {
            if (seen_dot) {
                if (++frac_digits > 9) return DOKAN_ERR_INVALID;
            } else {
                if (++int_digits > 15) return DOKAN_ERR_INVALID;
            }
            m = m * 10 + (c - '0');
        } else {
            return DOKAN_ERR_INVALID;
        }
    }
    if (int_digits == 0 && frac_digits == 0) return DOKAN_ERR_INVALID;
    out->mantissa = m;
    out->scale = frac_digits;
    return DOKAN_OK;
}

static __int128 pow10_int(int n)
{
    __int128 r = 1;
    while (n-- > 0) r *= 10;
    return r;
}

/* round_half_up(num / den) for num >= 0, den > 0. */
static __int128 round_half_up_div(__int128 num, __int128 den)
{
    __int128 q = num / den;
    __int128 r = num % den;
    if (2 * r >= den) q++;
    return q;
}

/* Decimal rupees -> paise, ROUND_HALF_UP. Caller checked sign. */
static __int128 decimal_to_paise_rounded(const decimal *d)
{
    return round_half_up_div(d->mantissa * 100, pow10_int(d->scale));
}

int dokan_format_paise(int64_t paise, char *out, size_t out_cap)
{
    char tmp[32];
    size_t pos = 0;
    uint64_t mag, rupees;
    unsigned rem;
    char rev[24];
    size_t rlen = 0;
    builder b;

    if (out == NULL || out_cap == 0) return DOKAN_ERR_BUFFER_TOO_SMALL;
    mag = (paise < 0) ? (uint64_t)(-(paise + 1)) + 1u : (uint64_t)paise;
    rupees = mag / 100;
    rem = (unsigned)(mag % 100);

    if (paise < 0) tmp[pos++] = '-';
    if (rupees == 0) rev[rlen++] = '0';
    while (rupees > 0) {
        rev[rlen++] = (char)('0' + (rupees % 10));
        rupees /= 10;
    }
    while (rlen > 0) tmp[pos++] = rev[--rlen];
    tmp[pos++] = '.';
    tmp[pos++] = (char)('0' + rem / 10);
    tmp[pos++] = (char)('0' + rem % 10);
    tmp[pos] = '\0';

    b.out = out; b.cap = out_cap; b.len = 0; b.overflow = 0;
    buf_putn(&b, tmp, pos);
    return buf_finish(&b);
}

/* ------------------------------------------------------------------ */
/* phone + WhatsApp                                                    */
/* ------------------------------------------------------------------ */

int dokan_normalize_phone(const char *phone, char out[11])
{
    char digits[32];
    size_t n = 0, start = 0, i;

    if (phone == NULL || out == NULL) return DOKAN_ERR_INVALID;
    for (i = 0; phone[i] != '\0'; i++) {
        if (is_digit(phone[i])) {
            if (n >= sizeof digits) return DOKAN_ERR_INVALID;
            digits[n++] = phone[i];
        }
    }
    if (n == 12 && digits[0] == '9' && digits[1] == '1') {
        start = 2;
    } else if (n == 11 && digits[0] == '0') {
        start = 1;
    }
    if (n - start != 10) return DOKAN_ERR_INVALID;
    if (digits[start] < '6' || digits[start] > '9') return DOKAN_ERR_INVALID;
    memcpy(out, digits + start, 10);
    out[10] = '\0';
    return DOKAN_OK;
}

int dokan_whatsapp_link(const char *phone, const char *message,
                        char *out, size_t out_cap)
{
    char number[11];
    builder b;
    int rc = dokan_normalize_phone(phone, number);

    if (rc != DOKAN_OK) return rc;
    if (out == NULL || out_cap == 0) return DOKAN_ERR_BUFFER_TOO_SMALL;

    b.out = out; b.cap = out_cap; b.len = 0; b.overflow = 0;
    buf_puts(&b, "https://wa.me/91");
    buf_putn(&b, number, 10);
    if (message != NULL) {
        slice msg = trim_slice(message);
        if (msg.len > 0) {
            buf_puts(&b, "?text=");
            buf_put_encoded(&b, msg, 1, 0);
        }
    }
    return buf_finish(&b);
}

/* ------------------------------------------------------------------ */
/* UPI link                                                            */
/* ------------------------------------------------------------------ */

static int is_alnum_ascii(char c)
{
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
           (c >= '0' && c <= '9');
}

/* ^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$ */
static int valid_vpa(slice v)
{
    size_t i, at = 0;
    int found = 0;
    for (i = 0; i < v.len; i++) {
        if (v.ptr[i] == '@') {
            if (found) return 0;
            found = 1;
            at = i;
        }
    }
    if (!found) return 0;
    /* local part: >= 2 chars, first alnum, rest [A-Za-z0-9._-] */
    if (at < 2) return 0;
    if (!is_alnum_ascii(v.ptr[0])) return 0;
    for (i = 1; i < at; i++) {
        char c = v.ptr[i];
        if (!is_alnum_ascii(c) && c != '.' && c != '_' && c != '-')
            return 0;
    }
    /* handle: >= 2 chars, first a letter, rest alnum */
    if (v.len - at - 1 < 2) return 0;
    if (!((v.ptr[at + 1] >= 'A' && v.ptr[at + 1] <= 'Z') ||
          (v.ptr[at + 1] >= 'a' && v.ptr[at + 1] <= 'z')))
        return 0;
    for (i = at + 2; i < v.len; i++) {
        if (!is_alnum_ascii(v.ptr[i])) return 0;
    }
    return 1;
}

int dokan_upi_link(const char *vpa, const char *payee_name,
                   const char *amount, const char *note,
                   char *out, size_t out_cap)
{
    slice v, payee;
    builder b;
    char amount_str[32];
    int have_amount = 0;

    if (vpa == NULL || payee_name == NULL) return DOKAN_ERR_INVALID;
    if (out == NULL || out_cap == 0) return DOKAN_ERR_BUFFER_TOO_SMALL;

    v = trim_slice(vpa);
    if (!valid_vpa(v)) return DOKAN_ERR_INVALID;
    payee = trim_slice(payee_name);
    if (payee.len == 0) return DOKAN_ERR_INVALID;

    if (amount != NULL) {
        decimal d;
        __int128 num, den, paise;
        if (parse_decimal(amount, &d) != DOKAN_OK) return DOKAN_ERR_INVALID;
        if (d.negative || d.mantissa == 0) return DOKAN_ERR_INVALID;
        num = d.mantissa * 100;
        den = pow10_int(d.scale);
        if (num % den != 0) return DOKAN_ERR_INVALID; /* > 2dp value */
        paise = num / den;
        if (paise > (__int128)INT64_MAX) return DOKAN_ERR_INVALID;
        if (dokan_format_paise((int64_t)paise, amount_str,
                               sizeof amount_str) != DOKAN_OK)
            return DOKAN_ERR_INVALID;
        have_amount = 1;
    }

    b.out = out; b.cap = out_cap; b.len = 0; b.overflow = 0;
    buf_puts(&b, "upi://pay?pa=");
    buf_put_encoded(&b, v, 0, 1);
    buf_puts(&b, "&pn=");
    buf_put_encoded(&b, payee, 0, 1);
    if (have_amount) {
        buf_puts(&b, "&am=");
        buf_puts(&b, amount_str);
        buf_puts(&b, "&cu=INR");
    }
    if (note != NULL) {
        slice n = trim_slice(note);
        if (n.len > 0) {
            buf_puts(&b, "&tn=");
            buf_put_encoded(&b, n, 0, 1);
        }
    }
    return buf_finish(&b);
}

/* ------------------------------------------------------------------ */
/* GST                                                                 */
/* ------------------------------------------------------------------ */

int dokan_gst_breakdown(const char *amount, const char *rate_percent,
                        int inclusive, dokan_gst_result *out)
{
    decimal amt, rate;
    __int128 base, gst, total, cgst;
    const __int128 limit = (__int128)INT64_MAX / 4;

    if (out == NULL) return DOKAN_ERR_INVALID;
    if (parse_decimal(amount, &amt) != DOKAN_OK) return DOKAN_ERR_INVALID;
    if (parse_decimal(rate_percent, &rate) != DOKAN_OK)
        return DOKAN_ERR_INVALID;
    if (amt.negative && amt.mantissa != 0) return DOKAN_ERR_INVALID;
    if (rate.negative && rate.mantissa != 0) return DOKAN_ERR_INVALID;
    if (rate.mantissa > 100 * pow10_int(rate.scale))
        return DOKAN_ERR_INVALID; /* rate > 100 */

    if (inclusive) {
        __int128 rs = pow10_int(rate.scale);
        total = decimal_to_paise_rounded(&amt);
        /* base = round(total * 100 / (100 + rate)) */
        base = round_half_up_div(total * 100 * rs, 100 * rs + rate.mantissa);
        gst = total - base;
    } else {
        base = decimal_to_paise_rounded(&amt);
        /* gst = round(base * rate / 100) */
        gst = round_half_up_div(base * rate.mantissa,
                                100 * pow10_int(rate.scale));
        total = base + gst;
    }
    if (base > limit || gst > limit || total > limit)
        return DOKAN_ERR_INVALID;

    cgst = (gst + 1) / 2; /* round_half_up(gst / 2), gst >= 0 */
    out->base_paise = (int64_t)base;
    out->gst_paise = (int64_t)gst;
    out->total_paise = (int64_t)total;
    out->cgst_paise = (int64_t)cgst;
    out->sgst_paise = (int64_t)(gst - cgst);
    return DOKAN_OK;
}

/* ------------------------------------------------------------------ */
/* slugify                                                             */
/* ------------------------------------------------------------------ */

/* Decode one UTF-8 codepoint. Returns bytes consumed (>= 1);
 * invalid bytes yield cp = 0xFFFFFFFF and consume 1 byte. */
static size_t utf8_decode(const unsigned char *s, size_t remaining,
                          uint32_t *cp)
{
    unsigned char c = s[0];
    if (c < 0x80) {
        *cp = c;
        return 1;
    }
    if ((c & 0xE0) == 0xC0 && remaining >= 2 &&
        (s[1] & 0xC0) == 0x80) {
        *cp = ((uint32_t)(c & 0x1F) << 6) | (s[1] & 0x3F);
        if (*cp >= 0x80) return 2;
    } else if ((c & 0xF0) == 0xE0 && remaining >= 3 &&
               (s[1] & 0xC0) == 0x80 && (s[2] & 0xC0) == 0x80) {
        *cp = ((uint32_t)(c & 0x0F) << 12) |
              ((uint32_t)(s[1] & 0x3F) << 6) | (s[2] & 0x3F);
        if (*cp >= 0x800 && !(*cp >= 0xD800 && *cp <= 0xDFFF)) return 3;
    } else if ((c & 0xF8) == 0xF0 && remaining >= 4 &&
               (s[1] & 0xC0) == 0x80 && (s[2] & 0xC0) == 0x80 &&
               (s[3] & 0xC0) == 0x80) {
        *cp = ((uint32_t)(c & 0x07) << 18) |
              ((uint32_t)(s[1] & 0x3F) << 12) |
              ((uint32_t)(s[2] & 0x3F) << 6) | (s[3] & 0x3F);
        if (*cp >= 0x10000 && *cp <= 0x10FFFF) return 4;
    }
    *cp = 0xFFFFFFFFu;
    return 1;
}

/*
 * Fold a non-ASCII codepoint to lowercase ASCII letters, or NULL to
 * drop it (the Python core drops non-ASCII after NFKD). Covers the
 * Latin-1 letters and common Latin Extended-A letters whose NFKD
 * decomposition is an ASCII letter + combining marks, plus a few
 * compatibility forms (fullwidth, ligatures, superscripts).
 * Letters with no NFKD decomposition (æ, ß, ø, ð, þ, œ, đ, ł...)
 * are dropped, exactly as the Python core drops them. Scripts such
 * as Bengali/Devanagari are dropped. This is a documented subset of
 * full Unicode NFKD, not a complete implementation.
 */
static const char *fold_codepoint(uint32_t cp, char single[2])
{
    char ch = 0;
    if (cp >= 0xFF10 && cp <= 0xFF19) ch = (char)('0' + (cp - 0xFF10));
    else if (cp >= 0xFF21 && cp <= 0xFF3A) ch = (char)('a' + (cp - 0xFF21));
    else if (cp >= 0xFF41 && cp <= 0xFF5A) ch = (char)('a' + (cp - 0xFF41));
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
    else return NULL;

    single[0] = ch;
    single[1] = '\0';
    return single;
}

int dokan_slugify(const char *text, char *out, size_t out_cap)
{
    builder b;
    const unsigned char *s;
    size_t n, i = 0;
    int emitted = 0, pending_sep = 0;

    if (text == NULL) return DOKAN_ERR_INVALID;
    if (out == NULL || out_cap == 0) return DOKAN_ERR_BUFFER_TOO_SMALL;

    b.out = out; b.cap = out_cap; b.len = 0; b.overflow = 0;
    s = (const unsigned char *)text;
    n = strlen(text);

    while (i < n) {
        uint32_t cp;
        size_t used = utf8_decode(s + i, n - i, &cp);
        i += used;

        if (cp < 0x80) {
            char c = (char)cp;
            if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
                (c >= 'A' && c <= 'Z')) {
                if (pending_sep && emitted) buf_putc(&b, '-');
                pending_sep = 0;
                buf_putc(&b, ascii_lower(c));
                emitted = 1;
            } else {
                pending_sep = 1;
            }
        } else if (cp >= 0x0300 && cp <= 0x036F) {
            /* combining mark: dropped, like NFKD + ASCII-drop */
        } else {
            char single[2];
            const char *folded = fold_codepoint(cp, single);
            if (folded != NULL) {
                if (pending_sep && emitted) buf_putc(&b, '-');
                pending_sep = 0;
                buf_puts(&b, folded);
                emitted = 1;
            }
            /* other non-ASCII: dropped, NOT a separator (matches
             * the Python core, which drops before hyphenating) */
        }
    }

    if (!emitted) return DOKAN_ERR_INVALID;
    return buf_finish(&b);
}

/* ------------------------------------------------------------------ */
/* tone check                                                          */
/* ------------------------------------------------------------------ */

static const char *const PRESSURE_WORDS[] = {
    "hurry", "last chance", "only today", "offer ends", "buy now",
    "limited offer", "act fast", "jaldi", "taratari", "ajkei",
    "shesh sujog", "miss korben na", "ekhuni kinun"
};
static const char *const SHAME_WORDS[] = {
    "shame", "lojja", "chor", "fraud", "police", "court",
    "threat", "baje lok"
};
static const char *const GREETINGS[] = {
    "namaskar", "namaste", "hello", "hi", "assalamu", "salaam",
    "good morning", "good evening", "dhonnobad", "thank"
};

/* ASCII-case-insensitive substring search over a slice.
 * needle must already be lowercase ASCII. */
static int contains_ci(slice hay, const char *needle)
{
    size_t nlen = strlen(needle), i, j;
    if (nlen == 0 || nlen > hay.len) return 0;
    for (i = 0; i + nlen <= hay.len; i++) {
        for (j = 0; j < nlen; j++) {
            if (ascii_lower(hay.ptr[i + j]) != needle[j]) break;
        }
        if (j == nlen) return 1;
    }
    return 0;
}

int dokan_tone_check(const char *message, dokan_tone_result *out)
{
    slice text;
    size_t i, letters = 0, caps = 0, bangs = 0, chars = 0;
    int score = 100, pressure_hits = 0, shame_hit = 0, greeted = 0;
    const char *grade;

    if (message == NULL || out == NULL) return DOKAN_ERR_INVALID;
    text = trim_slice(message);
    if (text.len == 0) return DOKAN_ERR_INVALID;

    /* ASCII letters/caps (fixtures are ASCII; the Python core counts
     * Unicode letters — documented limitation). Length counts UTF-8
     * codepoints, like Python's len(). */
    for (i = 0; i < text.len; i++) {
        unsigned char c = (unsigned char)text.ptr[i];
        if ((c & 0xC0) != 0x80) chars++;
        if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) {
            letters++;
            if (c >= 'A' && c <= 'Z') caps++;
        } else if (c == '!') {
            bangs++;
        }
    }

    if (letters > 12 && 5 * caps > 2 * letters) score -= 25;
    if (bangs > 2) score -= 15;

    for (i = 0; i < sizeof PRESSURE_WORDS / sizeof PRESSURE_WORDS[0]; i++) {
        if (contains_ci(text, PRESSURE_WORDS[i])) pressure_hits++;
    }
    if (pressure_hits > 0) {
        int penalty = 12 * pressure_hits;
        score -= penalty > 30 ? 30 : penalty;
    }
    for (i = 0; i < sizeof SHAME_WORDS / sizeof SHAME_WORDS[0]; i++) {
        if (contains_ci(text, SHAME_WORDS[i])) shame_hit = 1;
    }
    if (shame_hit) score -= 40;
    for (i = 0; i < sizeof GREETINGS / sizeof GREETINGS[0]; i++) {
        if (contains_ci(text, GREETINGS[i])) greeted = 1;
    }
    if (!greeted) score -= 10;
    if (chars > 600) score -= 10;

    if (score < 0) score = 0;
    grade = score >= 80 ? "warm" :
            score >= 55 ? "okay" :
            score >= 30 ? "pushy" : "harmful";
    out->score = score;
    strcpy(out->grade, grade);
    return DOKAN_OK;
}
