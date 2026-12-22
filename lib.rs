//! dokan-toolkit — small, offline, ethical helpers for Indian small
//! businesses.
//!
//! Everything here is a pure function using only the Rust standard
//! library. The link builders only build a link that a customer taps
//! themselves — they never send a message and never touch money or
//! credentials. Behaviour matches the shared conformance contract in
//! `../../conformance/fixtures.json` exactly, including the
//! percent-encoding rules and error cases.
//!
//! Money is handled as integer paise (1 rupee = 100 paise) with exact
//! rational arithmetic, so no binary floating point ever touches a
//! final amount.

use std::fmt;

/// Error returned by every fallible function in this crate. The
/// message is a plain, human-readable reason.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Error(String);

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for Error {}

/// Result type for this crate.
pub type Result<T> = std::result::Result<T, Error>;

fn err<T>(message: impl Into<String>) -> Result<T> {
    Err(Error(message.into()))
}

/// Return a 10-digit Indian mobile number, or an error.
///
/// Accepts common ways people write a number: `98765 43210`,
/// `+91-98765-43210`, `09876543210` and `919876543210`. All
/// non-digits are stripped; a 12-digit number starting with `91`
/// drops the `91`, an 11-digit number starting with `0` drops the
/// `0`. The result must be 10 digits starting with 6, 7, 8 or 9.
pub fn normalize_phone(phone: &str) -> Result<String> {
    if phone.trim().is_empty() {
        return err("phone must be a non-empty string");
    }
    let mut digits: String = phone.chars().filter(|c| c.is_ascii_digit()).collect();
    if digits.len() == 12 && digits.starts_with("91") {
        digits = digits[2..].to_string();
    } else if digits.len() == 11 && digits.starts_with('0') {
        digits = digits[1..].to_string();
    }
    if digits.len() != 10 {
        return err(format!(
            "expected a 10-digit Indian mobile number, got {phone:?}"
        ));
    }
    if !matches!(digits.as_bytes()[0], b'6' | b'7' | b'8' | b'9') {
        return err("Indian mobile numbers start with 6, 7, 8 or 9");
    }
    Ok(digits)
}

/// Percent-encode `s` byte-wise over its UTF-8 encoding. The
/// unreserved characters `A-Za-z0-9_.-~` and any byte accepted by
/// `extra_safe` are left as-is; a space becomes `+` when
/// `space_as_plus` is true and `%20` otherwise.
fn percent_encode(s: &str, extra_safe: fn(u8) -> bool, space_as_plus: bool) -> String {
    const HEX: &[u8; 16] = b"0123456789ABCDEF";
    let mut out = String::with_capacity(s.len());
    for &c in s.as_bytes() {
        match c {
            b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'_' | b'.' | b'-' | b'~' => {
                out.push(c as char);
            }
            b' ' if space_as_plus => out.push('+'),
            _ if extra_safe(c) => out.push(c as char),
            _ => {
                out.push('%');
                out.push(HEX[(c >> 4) as usize] as char);
                out.push(HEX[(c & 0x0F) as usize] as char);
            }
        }
    }
    out
}

/// Build a `https://wa.me/91...` click-to-chat link with an optional
/// prefilled message. The message is trimmed; if non-empty it is
/// appended as `?text=` with UTF-8 percent-encoding where the
/// unreserved characters `A-Za-z0-9_.-~` and `/` are left as-is and a
/// space becomes `%20` (never `+`). This only builds a link — it
/// never sends anything.
pub fn whatsapp_link(phone: &str, message: &str) -> Result<String> {
    let number = normalize_phone(phone)?;
    let mut link = format!("https://wa.me/91{number}");
    let message = message.trim();
    if !message.is_empty() {
        link.push_str("?text=");
        link.push_str(&percent_encode(message, |c| c == b'/', false));
    }
    Ok(link)
}

/// The same UPI virtual payment address shape the Python core
/// accepts: a local part of at least two characters, `@`, then a
/// handle starting with a letter.
fn is_valid_vpa(vpa: &str) -> bool {
    let mut parts = vpa.split('@');
    let local = match parts.next() {
        Some(part) => part,
        None => return false,
    };
    let handle = match parts.next() {
        Some(part) => part,
        None => return false,
    };
    if parts.next().is_some() {
        return false;
    }
    let local_ok = local.len() >= 2
        && local
            .chars()
            .next()
            .map(|c| c.is_ascii_alphanumeric())
            .unwrap_or(false)
        && local
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-'));
    let handle_ok = handle.len() >= 2
        && handle
            .chars()
            .next()
            .map(|c| c.is_ascii_alphabetic())
            .unwrap_or(false)
        && handle.chars().all(|c| c.is_ascii_alphanumeric());
    local_ok && handle_ok
}

/// Build a `upi://pay` deep link for a virtual payment address
/// (VPA). The generated link can sit behind a button or QR code on an
/// invoice or website; the customer still approves the payment in
/// their own UPI app — this library never touches money or
/// credentials.
///
/// `amount` is a decimal string such as `"499"` or `"10.50"`; pass
/// `None` for no fixed amount. A given amount must be greater than
/// zero with at most two decimal places, and is formatted with two
/// decimal places. Parameters appear in `pa`, `pn`, `am`, `cu`, `tn`
/// order, form-encoded with a space as `+`.
pub fn upi_link(
    vpa: &str,
    payee_name: &str,
    amount: Option<&str>,
    note: &str,
) -> Result<String> {
    let vpa = vpa.trim();
    if !is_valid_vpa(vpa) {
        return err(format!("invalid UPI id (VPA): {vpa:?}"));
    }
    let payee_name = payee_name.trim();
    if payee_name.is_empty() {
        return err("payee_name must not be empty");
    }

    let mut params: Vec<(&str, String)> = vec![
        ("pa", vpa.to_string()),
        ("pn", payee_name.to_string()),
    ];
    if let Some(amount) = amount {
        let paise = parse_amount_paise(amount)?;
        params.push(("am", format_paise(paise)));
        params.push(("cu", "INR".to_string()));
    }
    let note = note.trim();
    if !note.is_empty() {
        params.push(("tn", note.to_string()));
    }

    let query: Vec<String> = params
        .iter()
        .map(|(key, value)| format!("{key}={}", percent_encode(value, |_| false, true)))
        .collect();
    Ok(format!("upi://pay?{}", query.join("&")))
}

/// An exact decimal number as a rational `num / den` with `den > 0`.
struct Decimal {
    num: i128,
    den: i128,
}

/// Parse a plain decimal number, optionally signed and optionally
/// with an exponent, e.g. `499`, `10.50`, `.5`, `1e2`.
fn parse_decimal(value: &str, field: &str) -> Result<Decimal> {
    let invalid = || Error(format!("{field} must be a number, got {value:?}"));
    let bytes = value.as_bytes();
    let mut i = 0usize;

    let mut negative = false;
    if i < bytes.len() && (bytes[i] == b'+' || bytes[i] == b'-') {
        negative = bytes[i] == b'-';
        i += 1;
    }

    let mut digits = String::new();
    while i < bytes.len() && bytes[i].is_ascii_digit() {
        digits.push(bytes[i] as char);
        i += 1;
    }
    let mut frac_len: i64 = 0;
    if i < bytes.len() && bytes[i] == b'.' {
        i += 1;
        while i < bytes.len() && bytes[i].is_ascii_digit() {
            digits.push(bytes[i] as char);
            frac_len += 1;
            i += 1;
        }
    }
    if digits.is_empty() {
        return Err(invalid());
    }

    let mut exponent: i64 = 0;
    if i < bytes.len() && (bytes[i] == b'e' || bytes[i] == b'E') {
        i += 1;
        let mut exp_negative = false;
        if i < bytes.len() && (bytes[i] == b'+' || bytes[i] == b'-') {
            exp_negative = bytes[i] == b'-';
            i += 1;
        }
        let exp_start = i;
        let mut exp_value: i64 = 0;
        while i < bytes.len() && bytes[i].is_ascii_digit() {
            exp_value = match exp_value
                .checked_mul(10)
                .and_then(|v| v.checked_add((bytes[i] - b'0') as i64))
            {
                Some(v) => v,
                None => return Err(invalid()),
            };
            i += 1;
        }
        if i == exp_start {
            return Err(invalid());
        }
        exponent = if exp_negative { -exp_value } else { exp_value };
    }
    if i != bytes.len() {
        return Err(invalid());
    }

    let mantissa: i128 = match digits.parse() {
        Ok(v) => v,
        Err(_) => return err("amount is too large"),
    };
    // value = mantissa * 10^(exponent - frac_len)
    let scale = match frac_len.checked_sub(exponent) {
        Some(v) => v,
        None => return err("amount is too large"),
    };
    let (num, den) = if scale >= 0 {
        let den = match pow10(scale) {
            Some(v) => v,
            None => return err("amount is too large"),
        };
        (mantissa, den)
    } else {
        let factor = match scale.checked_neg().and_then(pow10) {
            Some(v) => v,
            None => return err("amount is too large"),
        };
        let num = match mantissa.checked_mul(factor) {
            Some(v) => v,
            None => return err("amount is too large"),
        };
        (num, 1)
    };
    Ok(Decimal {
        num: if negative { -num } else { num },
        den,
    })
}

fn pow10(n: i64) -> Option<i128> {
    if n < 0 || n > 38 {
        return None;
    }
    10i128.checked_pow(n as u32)
}

/// `num / den` rounded to the nearest integer, halves rounding up.
/// Requires `num >= 0` and `den > 0`, which holds for every money
/// value here (negatives are rejected before this is called).
fn round_half_up_div(num: i128, den: i128) -> i128 {
    let quotient = num / den;
    let remainder = num % den;
    if remainder >= den - remainder {
        quotient + 1
    } else {
        quotient
    }
}

fn checked_mul(a: i128, b: i128) -> Result<i128> {
    match a.checked_mul(b) {
        Some(v) => Ok(v),
        None => err("amount is too large"),
    }
}

fn checked_add(a: i128, b: i128) -> Result<i128> {
    match a.checked_add(b) {
        Some(v) => Ok(v),
        None => err("amount is too large"),
    }
}

/// Round a non-negative rupee amount to integer paise, ROUND_HALF_UP.
fn decimal_to_paise(amount: &Decimal) -> Result<i128> {
    Ok(round_half_up_div(checked_mul(amount.num, 100)?, amount.den))
}

/// Validate a UPI amount: greater than zero, at most two decimal
/// places. Returns the amount in integer paise.
fn parse_amount_paise(value: &str) -> Result<i128> {
    let amount = match parse_decimal(value, "amount") {
        Ok(v) => v,
        Err(_) => return err(format!("invalid amount: {value:?}")),
    };
    if amount.num <= 0 {
        return err("amount must be greater than zero");
    }
    let paise_num = checked_mul(amount.num, 100)?;
    if paise_num % amount.den != 0 {
        return err("amount can have at most two decimal places");
    }
    Ok(paise_num / amount.den)
}

/// Render integer paise as a two-decimal rupee string, e.g.
/// `49900 -> "499.00"`, `5 -> "0.05"`.
fn format_paise(paise: i128) -> String {
    let sign = if paise < 0 { "-" } else { "" };
    let abs = paise.abs();
    format!("{sign}{}.{:02}", abs / 100, abs % 100)
}

/// The result of splitting an amount into base + GST. Every field is
/// a two-decimal string, matching the conformance fixtures; the CGST
/// and SGST halves always add back up to `gst_amount`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GstBreakdown {
    pub base_amount: String,
    pub gst_amount: String,
    pub total_amount: String,
    pub cgst: String,
    pub sgst: String,
}

/// Split an amount into base + GST (CGST/SGST halves for intra-state
/// supply).
///
/// `amount` and `rate_percent` are decimal strings such as `"1180"`
/// and `"18"` (`rate_percent` may itself be fractional, e.g.
/// `"2.5"`). With `inclusive` true the amount already contains GST,
/// which is the usual case when a shop quotes a final shelf price;
/// otherwise GST is added on top. Rounding is ROUND_HALF_UP to paise
/// at each step, exactly as the conformance fixtures specify:
///
/// ```text
/// exclusive: base = round(amount), gst = round(base*rate/100), total = base+gst
/// inclusive: total = round(amount), base = round(total*100/(100+rate)), gst = total-base
/// cgst = round_half_up(gst/2), sgst = gst-cgst
/// ```
pub fn gst_breakdown(amount: &str, rate_percent: &str, inclusive: bool) -> Result<GstBreakdown> {
    let amount = parse_decimal(amount, "amount")?;
    let rate = parse_decimal(rate_percent, "rate_percent")?;
    if amount.num < 0 {
        return err("amount must not be negative");
    }
    let rate_over_100 = match 100i128.checked_mul(rate.den) {
        Some(limit) => rate.num > limit,
        None => false,
    };
    if rate.num < 0 || rate_over_100 {
        return err("rate_percent must be between 0 and 100");
    }

    let (base_paise, gst_paise, total_paise) = if inclusive {
        let total_paise = decimal_to_paise(&amount)?;
        // base = round(total * 100 / (100 + rate)), in paise.
        let numerator = checked_mul(checked_mul(total_paise, 100)?, rate.den)?;
        let denominator = checked_add(checked_mul(100, rate.den)?, rate.num)?;
        let base_paise = round_half_up_div(numerator, denominator);
        (base_paise, total_paise - base_paise, total_paise)
    } else {
        let base_paise = decimal_to_paise(&amount)?;
        // gst = round(base * rate / 100), in paise.
        let numerator = checked_mul(base_paise, rate.num)?;
        let denominator = checked_mul(rate.den, 100)?;
        let gst_paise = round_half_up_div(numerator, denominator);
        (base_paise, gst_paise, checked_add(base_paise, gst_paise)?)
    };

    // cgst = round_half_up(gst/2); gst is never negative here, so
    // integer (gst+1)/2 is exact. sgst takes the remainder so the
    // halves always add back up to the GST amount.
    let cgst_paise = checked_add(gst_paise, 1)? / 2;
    let sgst_paise = gst_paise - cgst_paise;

    Ok(GstBreakdown {
        base_amount: format_paise(base_paise),
        gst_amount: format_paise(gst_paise),
        total_amount: format_paise(total_paise),
        cgst: format_paise(cgst_paise),
        sgst: format_paise(sgst_paise),
    })
}

/// Turn a page or product title into a clean lowercase URL slug:
/// ASCII-fold, lowercase, replace each run of non `[a-z0-9]` with one
/// `-`, and trim `-`. Returns an error when nothing slug-able
/// remains (for example a title written only in Bengali script).
///
/// The Python core uses full Unicode NFKD normalisation. The Rust
/// standard library has no NFKD, and this crate takes no external
/// dependencies, so Latin-1 and common Latin Extended-A accented
/// letters are folded manually (`é -> e`, `ü -> u`, `ë -> e`,
/// `æ -> ae`, `ß -> ss`, ...) and combining marks are dropped, which
/// covers decomposed accents too. Characters outside that table
/// (other scripts, symbols, compatibility forms such as `①`) are
/// dropped, which can differ from NFKD; see the README limitation
/// note.
pub fn slugify(text: &str) -> Result<String> {
    let mut slug = String::new();
    let mut last_was_dash = true; // also trims a leading '-'
    for ch in text.chars() {
        for lower in ch.to_lowercase() {
            match fold_char(lower) {
                Some(folded) => {
                    slug.push_str(folded);
                    last_was_dash = false;
                }
                None => {
                    // Combining marks are dropped silently so a
                    // decomposed accent (e + U+0301) folds like é;
                    // anything else unmapped is a separator.
                    if is_combining_mark(lower) {
                        continue;
                    }
                    if !last_was_dash {
                        slug.push('-');
                        last_was_dash = true;
                    }
                }
            }
        }
    }
    if slug.ends_with('-') {
        slug.pop();
    }
    if slug.is_empty() {
        return err(format!("cannot make a slug from {text:?}"));
    }
    Ok(slug)
}

fn is_combining_mark(c: char) -> bool {
    matches!(c as u32,
        0x0300..=0x036F | 0x1AB0..=0x1AFF | 0x1DC0..=0x1DFF
        | 0x20D0..=0x20FF | 0xFE20..=0xFE2F)
}

/// Map one already-lowercased char to its ASCII fold, or `None` for
/// chars with no fold in the table.
fn fold_char(c: char) -> Option<&'static str> {
    let folded = match c {
        'a'..='z' | '0'..='9' => return Some(match c {
            'a' => "a", 'b' => "b", 'c' => "c", 'd' => "d", 'e' => "e",
            'f' => "f", 'g' => "g", 'h' => "h", 'i' => "i", 'j' => "j",
            'k' => "k", 'l' => "l", 'm' => "m", 'n' => "n", 'o' => "o",
            'p' => "p", 'q' => "q", 'r' => "r", 's' => "s", 't' => "t",
            'u' => "u", 'v' => "v", 'w' => "w", 'x' => "x", 'y' => "y",
            'z' => "z", '0' => "0", '1' => "1", '2' => "2", '3' => "3",
            '4' => "4", '5' => "5", '6' => "6", '7' => "7", '8' => "8",
            _ => "9",
        }),
        'à' | 'á' | 'â' | 'ã' | 'ä' | 'å' | 'ā' | 'ă' | 'ą' | 'ǎ' | 'ȁ' | 'ȃ'
        | 'ạ' | 'ả' | 'ấ' | 'ầ' | 'ẩ' | 'ẫ' | 'ậ' | 'ắ' | 'ằ' | 'ẳ' | 'ẵ'
        | 'ặ' | 'ª' => "a",
        'æ' | 'ǽ' => "ae",
        'ç' | 'ć' | 'ĉ' | 'ċ' | 'č' => "c",
        'ď' | 'đ' | 'ð' => "d",
        'è' | 'é' | 'ê' | 'ë' | 'ē' | 'ĕ' | 'ė' | 'ę' | 'ě' | 'ȅ' | 'ȇ'
        | 'ẹ' | 'ẻ' | 'ẽ' | 'ế' | 'ề' | 'ể' | 'ễ' | 'ệ' => "e",
        'ƒ' => "f",
        'ĝ' | 'ğ' | 'ġ' | 'ģ' | 'ǧ' => "g",
        'ĥ' | 'ħ' | 'ȟ' | 'ḥ' => "h",
        'ì' | 'í' | 'î' | 'ï' | 'ĩ' | 'ī' | 'ĭ' | 'į' | 'ı' | 'ǐ' | 'ȉ'
        | 'ȋ' | 'ị' | 'ỉ' => "i",
        'ĳ' => "ij",
        'ĵ' | 'ǰ' => "j",
        'ķ' | 'ǩ' => "k",
        'ĺ' | 'ļ' | 'ľ' | 'ŀ' | 'ł' => "l",
        'ñ' | 'ń' | 'ņ' | 'ň' | 'ŋ' | 'ǹ' => "n",
        'ò' | 'ó' | 'ô' | 'õ' | 'ö' | 'ø' | 'ō' | 'ŏ' | 'ő' | 'ǒ' | 'ȍ'
        | 'ȏ' | 'ọ' | 'ỏ' | 'ố' | 'ồ' | 'ổ' | 'ỗ' | 'ộ' | 'ớ' | 'ờ' | 'ở'
        | 'ỡ' | 'ợ' | 'º' => "o",
        'œ' => "oe",
        'ŕ' | 'ŗ' | 'ř' | 'ȑ' | 'ȓ' => "r",
        'ś' | 'ŝ' | 'ş' | 'š' | 'ș' => "s",
        'ß' => "ss",
        'ţ' | 'ť' | 'ŧ' | 'ț' => "t",
        'ù' | 'ú' | 'û' | 'ü' | 'ũ' | 'ū' | 'ŭ' | 'ů' | 'ű' | 'ų' | 'ǔ'
        | 'ȕ' | 'ȗ' | 'ụ' | 'ủ' | 'ứ' | 'ừ' | 'ử' | 'ữ' | 'ự' => "u",
        'ý' | 'ÿ' | 'ŷ' | 'ỳ' | 'ỵ' | 'ỷ' | 'ỹ' => "y",
        'þ' => "th",
        'ź' | 'ż' | 'ž' => "z",
        '¹' => "1",
        '²' => "2",
        '³' => "3",
        'ﬁ' => "fi",
        'ﬂ' => "fl",
        'ﬀ' => "ff",
        'ﬃ' => "ffi",
        'ﬄ' => "ffl",
        _ => return None,
    };
    Some(folded)
}

// The word lists below are the Manush Engine subset from the shared
// conformance contract: English plus romanised Bengali (Banglish)
// pressure, shame/threat and greeting words, matched as lowercase
// substrings.
const PRESSURE_WORDS: &[&str] = &[
    "hurry", "last chance", "only today", "offer ends", "buy now",
    "limited offer", "act fast", "jaldi", "taratari", "ajkei",
    "shesh sujog", "miss korben na", "ekhuni kinun",
];

const SHAME_WORDS: &[&str] = &[
    "shame", "lojja", "chor", "fraud", "police", "court", "threat",
    "baje lok",
];

const GREETINGS: &[&str] = &[
    "namaskar", "namaste", "hello", "hi", "assalamu", "salaam",
    "good morning", "good evening", "dhonnobad", "thank",
];

/// The result of [`tone_check`]. `score` is 0-100 and `grade` is one
/// of `"warm"`, `"okay"`, `"pushy"` or `"harmful"`. `warnings` and
/// `suggestions` explain the score in plain words.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ToneReport {
    pub score: i32,
    pub grade: &'static str,
    pub warnings: Vec<String>,
    pub suggestions: Vec<String>,
}

/// Check a customer message for pressure, shouting and missing
/// respect. Local customers read tone before price: a message that
/// shouts, threatens or pushes like a stranger gets ignored — or
/// screenshotted and shared in the para for the wrong reason.
///
/// Scoring (exact, from the conformance contract): start at 100;
/// more than 40% uppercase letters (with more than 12 letters) -25;
/// more than two `!` -15; each pressure word present -12, capped at
/// -30; any shame/threat word -40; no greeting word -10; longer than
/// 600 characters -10; floor 0. Grades: >=80 warm, >=55 okay,
/// >=30 pushy, otherwise harmful.
pub fn tone_check(message: &str) -> Result<ToneReport> {
    let text = message.trim();
    if text.is_empty() {
        return err("message must not be empty");
    }
    let low = text.to_lowercase();
    let mut score: i32 = 100;
    let mut warnings: Vec<String> = Vec::new();
    let mut suggestions: Vec<String> = Vec::new();

    let letters = text.chars().filter(|c| c.is_alphabetic()).count();
    let caps = text
        .chars()
        .filter(|c| c.is_alphabetic() && c.is_uppercase())
        .count();
    if letters > 12 && (caps as f64) / (letters as f64) > 0.4 {
        score -= 25;
        warnings.push("Mostly CAPITAL letters — reads as shouting.".to_string());
        suggestions.push("Write normally; use one short headline if needed.".to_string());
    }
    if text.matches('!').count() > 2 {
        score -= 15;
        warnings.push("Too many exclamation marks — reads as pressure.".to_string());
        suggestions.push("One '!' is enough for a friendly message.".to_string());
    }
    let pressure = present_words(PRESSURE_WORDS, &low);
    if !pressure.is_empty() {
        score -= std::cmp::min(30, 12 * pressure.len() as i32);
        warnings.push(format!("Pressure words found: {}.", pressure.join(", ")));
        suggestions.push(
            "Replace pressure with a real reason + a real date, or drop it.".to_string(),
        );
    }
    let shame = present_words(SHAME_WORDS, &low);
    if !shame.is_empty() {
        score -= 40;
        warnings.push(format!(
            "Shaming/threatening words found: {}.",
            shame.join(", ")
        ));
        suggestions.push(
            "Never shame a customer; reputation travels faster than ads.".to_string(),
        );
    }
    if present_words(GREETINGS, &low).is_empty() {
        score -= 10;
        warnings.push("No greeting or thanks.".to_string());
        suggestions.push(
            "Start with Namaskar/Hello and end with Dhonnobad/Thank you.".to_string(),
        );
    }
    if text.chars().count() > 600 {
        score -= 10;
        warnings.push("Very long message; most people will not finish it.".to_string());
        suggestions.push("Keep the first message short: need, price, next step.".to_string());
    }
    if !text.contains('₹')
        && !low.contains("rs")
        && !low.contains("taka")
        && !low.contains("price")
        && !low.contains("dam")
    {
        suggestions.push("If this is an offer, add a clear starting price.".to_string());
    }

    if score < 0 {
        score = 0;
    }
    let grade = if score >= 80 {
        "warm"
    } else if score >= 55 {
        "okay"
    } else if score >= 30 {
        "pushy"
    } else {
        "harmful"
    };
    Ok(ToneReport {
        score,
        grade,
        warnings,
        suggestions,
    })
}

fn present_words<'a>(words: &[&'a str], low: &str) -> Vec<&'a str> {
    words.iter().copied().filter(|w| low.contains(w)).collect()
}
