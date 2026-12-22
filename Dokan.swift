// dokan-toolkit — Swift port (STAGED, not yet verified: see ../../README.md).
//
// Offline ethical helpers for Indian small businesses, matching the
// shared contract in conformance/fixtures.json exactly:
//   normalizePhone, whatsAppLink, upiLink, gstBreakdown, slugify, toneCheck
// (Swift camelCase spellings of NormalizePhone / WhatsAppLink / UpiLink /
// GstBreakdown / Slugify / ToneCheck.)
//
// Link builders only: this code never sends a message and never touches
// money. The customer taps the link and approves in their own app.
// No network, no API keys, no fake reviews/prices/scarcity.
//
// Money is integer paise (Int64) end to end — never binary floating
// point — with ROUND_HALF_UP when a value lands between paise.
// Amounts are passed as plain decimal strings ("499", "10.50") so no
// Double ever enters the calculation. Foundation only, no dependencies.

import Foundation

/// Error thrown by every Dokan helper on invalid input. Error cases in
/// the fixtures must throw, never guess.
public enum DokanError: Error, CustomStringConvertible {
    case invalid(String)

    public var description: String {
        switch self {
        case .invalid(let message):
            return message
        }
    }
}

/// Result of `Dokan.gstBreakdown`. All amounts are integer paise;
/// the `*Text` properties format them as 2dp rupee strings ("499.00").
public struct GstBreakdown: Equatable {
    public let basePaise: Int64
    public let gstPaise: Int64
    public let totalPaise: Int64
    public let cgstPaise: Int64
    public let sgstPaise: Int64

    public init(basePaise: Int64, gstPaise: Int64, totalPaise: Int64,
                cgstPaise: Int64, sgstPaise: Int64) {
        self.basePaise = basePaise
        self.gstPaise = gstPaise
        self.totalPaise = totalPaise
        self.cgstPaise = cgstPaise
        self.sgstPaise = sgstPaise
    }

    public var baseText: String { Dokan.formatPaise(basePaise) }
    public var gstText: String { Dokan.formatPaise(gstPaise) }
    public var totalText: String { Dokan.formatPaise(totalPaise) }
    public var cgstText: String { Dokan.formatPaise(cgstPaise) }
    public var sgstText: String { Dokan.formatPaise(sgstPaise) }
}

/// Result of `Dokan.toneCheck`.
public struct ToneReport: Equatable {
    public let score: Int
    public let grade: String
    public let warnings: [String]
    public let suggestions: [String]

    public init(score: Int, grade: String, warnings: [String], suggestions: [String]) {
        self.score = score
        self.grade = grade
        self.warnings = warnings
        self.suggestions = suggestions
    }
}

public enum Dokan {

    // MARK: - Phone + WhatsApp

    /// Return a 10-digit Indian mobile number, or throw.
    /// Accepts "98765 43210", "+91-98765-43210", "09876543210",
    /// "919876543210".
    public static func normalizePhone(_ phone: String) throws -> String {
        if phone.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            throw DokanError.invalid("phone must be a non-empty string")
        }
        var digits = ""
        for scalar in phone.unicodeScalars where scalar.value >= 48 && scalar.value <= 57 {
            digits.unicodeScalars.append(scalar)
        }
        if digits.count == 12 && digits.hasPrefix("91") {
            digits = String(digits.dropFirst(2))
        } else if digits.count == 11 && digits.hasPrefix("0") {
            digits = String(digits.dropFirst(1))
        }
        guard digits.count == 10 else {
            throw DokanError.invalid(
                "expected a 10-digit Indian mobile number, got '\(phone)'")
        }
        guard let first = digits.first, "6789".contains(first) else {
            throw DokanError.invalid("Indian mobile numbers start with 6, 7, 8 or 9")
        }
        return digits
    }

    /// Build a https://wa.me/91... link with optional prefilled text.
    /// Encoding (fixtures contract): percent-encode UTF-8, unreserved
    /// A-Za-z0-9_.-~ and '/' left as-is, space = %20 (never '+').
    /// Message is trimmed; empty message adds no ?text=.
    public static func whatsAppLink(phone: String, message: String = "") throws -> String {
        let number = try normalizePhone(phone)
        var link = "https://wa.me/91" + number
        let text = message.trimmingCharacters(in: .whitespacesAndNewlines)
        if !text.isEmpty {
            link += "?text=" + percentEncode(text, keepSlash: true, spaceAsPlus: false)
        }
        return link
    }

    // MARK: - UPI

    /// Build a upi://pay deep link. The customer still approves in their
    /// own UPI app; this never touches money or credentials.
    /// Parameter order: pa, pn, [am, cu=INR], [tn]. Values are
    /// form-encoded: space = '+', unreserved A-Za-z0-9_.-~ and '*'
    /// left as-is, everything else %XX uppercase hex UTF-8.
    /// Amount (when given) is a plain decimal string, must be > 0 with
    /// at most 2 decimal places, and is formatted with 2dp.
    public static func upiLink(vpa: String, payeeName: String,
                               amount: String? = nil, note: String = "") throws -> String {
        let id = vpa.trimmingCharacters(in: .whitespacesAndNewlines)
        guard isValidVpa(id) else {
            throw DokanError.invalid("invalid UPI id (VPA): '\(vpa)'")
        }
        let name = payeeName.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty else {
            throw DokanError.invalid("payee_name must not be empty")
        }

        var link = "upi://pay?"
        link += "pa=" + percentEncode(id, keepSlash: false, spaceAsPlus: true)
        link += "&pn=" + percentEncode(name, keepSlash: false, spaceAsPlus: true)
        if let amount = amount {
            let paise = try exactPaise(amount, field: "amount")
            guard paise > 0 else {
                throw DokanError.invalid("amount must be greater than zero")
            }
            link += "&am=" + formatPaise(paise)
            link += "&cu=INR"
        }
        let trimmedNote = note.trimmingCharacters(in: .whitespacesAndNewlines)
        if !trimmedNote.isEmpty {
            link += "&tn=" + percentEncode(trimmedNote, keepSlash: false, spaceAsPlus: true)
        }
        return link
    }

    // Same rule as the Python core:
    // ^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$
    private static func isValidVpa(_ vpa: String) -> Bool {
        let parts = vpa.split(separator: "@", omittingEmptySubsequences: false)
        guard parts.count == 2 else { return false }
        let local = parts[0]
        let domain = parts[1]
        guard local.count >= 2, domain.count >= 2 else { return false }
        guard let firstLocal = local.first, isAsciiAlphaNumeric(firstLocal) else {
            return false
        }
        for c in local where !(isAsciiAlphaNumeric(c) || c == "." || c == "_" || c == "-") {
            return false
        }
        guard let firstDomain = domain.first, isAsciiLetter(firstDomain) else {
            return false
        }
        for c in domain where !isAsciiAlphaNumeric(c) {
            return false
        }
        return true
    }

    // MARK: - GST (integer paise, ROUND_HALF_UP)

    /// Split an amount into base + GST (CGST/SGST halves for
    /// intra-state), ROUND_HALF_UP to paise.
    /// Exclusive: base=round(amount), gst=round(base*rate/100),
    /// total=base+gst. Inclusive: total=round(amount),
    /// base=round(total*100/(100+rate)), gst=total-base.
    /// cgst=round_half_up(gst/2), sgst=gst-cgst.
    /// `amount` and `ratePercent` are plain decimal strings.
    public static func gstBreakdown(amount: String, ratePercent: String = "18",
                                    inclusive: Bool = false) throws -> GstBreakdown {
        let amountPaise = try roundedPaise(amount, field: "amount")
        guard amountPaise >= 0 else {
            throw DokanError.invalid("amount must not be negative")
        }
        // Rate as an exact rational rn/rd (e.g. "2.5" -> 25/10).
        let rate = try parseDecimal(ratePercent, field: "rate_percent")
        guard !rate.negative, rate.scale <= 6 else {
            throw DokanError.invalid("rate_percent must be between 0 and 100")
        }
        let rd = pow10(rate.scale)
        let rn = rate.value
        guard rn <= 100 * rd else {
            throw DokanError.invalid("rate_percent must be between 0 and 100")
        }

        let base: Int64
        let gst: Int64
        let total: Int64
        if inclusive {
            total = amountPaise
            // base = round(total * 100 / (100 + rate))
            //      = round(total * 100 * rd / (100 * rd + rn))
            let scaled = total.multipliedReportingOverflow(by: 100 * rd)
            guard !scaled.overflow else {
                throw DokanError.invalid("amount is too large")
            }
            base = try roundHalfUpDiv(scaled.partialValue, 100 * rd + rn)
            gst = total - base
        } else {
            base = amountPaise
            // gst = round(base * rate / 100) = round(base * rn / (rd * 100))
            let scaled = base.multipliedReportingOverflow(by: rn)
            guard !scaled.overflow else {
                throw DokanError.invalid("amount is too large")
            }
            gst = try roundHalfUpDiv(scaled.partialValue, rd * 100)
            total = base + gst
        }
        let cgst = (gst + 1) / 2 // round_half_up(gst / 2), gst >= 0
        let sgst = gst - cgst     // halves always add back up
        return GstBreakdown(basePaise: base, gstPaise: gst, totalPaise: total,
                            cgstPaise: cgst, sgstPaise: sgst)
    }

    /// Format integer paise as a 2dp rupee string, e.g. 49900 -> "499.00".
    public static func formatPaise(_ paise: Int64) -> String {
        let sign = paise < 0 ? "-" : ""
        let absPaise = paise < 0 ? -paise : paise
        let rupees = absPaise / 100
        let rem = absPaise % 100
        let remText = rem < 10 ? "0\(rem)" : "\(rem)"
        return "\(sign)\(rupees).\(remText)"
    }

    // MARK: - Slugify

    /// Turn a page/product title into a clean lowercase URL slug:
    /// Unicode NFKD, drop non-ASCII, lowercase, replace each run of
    /// non [a-z0-9] with one '-', trim '-'. Empty result throws.
    /// NFKD is NSString's decomposedStringWithCompatibilityMapping
    /// (canonical mapping alone would miss ligatures and similar
    /// compatibility characters); diacritic folding is deliberately
    /// not used, as it folds some letters NFKD would drop.
    public static func slugify(_ text: String) throws -> String {
        let decomposed = (text as NSString).decomposedStringWithCompatibilityMapping
        var slug = ""
        var lastWasHyphen = true // also trims a leading '-'
        for scalar in decomposed.unicodeScalars {
            guard scalar.value < 128 else { continue } // drop non-ASCII
            let c = Character(scalar)
            let lower = Character(String(c).lowercased())
            if (lower >= "a" && lower <= "z") || (lower >= "0" && lower <= "9") {
                slug.append(lower)
                lastWasHyphen = false
            } else if !lastWasHyphen {
                slug.append("-")
                lastWasHyphen = true
            }
        }
        while slug.hasSuffix("-") {
            slug.removeLast()
        }
        guard !slug.isEmpty else {
            throw DokanError.invalid("cannot make a slug from '\(text)'")
        }
        return slug
    }

    // MARK: - Tone check (Manush Engine subset: exact score + grade)

    private static let pressureWords = [
        "hurry", "last chance", "only today", "offer ends", "buy now",
        "limited offer", "act fast", "jaldi", "taratari",
        "ajkei", "shesh sujog", "miss korben na", "ekhuni kinun",
    ]

    private static let shameWords = [
        "shame", "lojja", "chor", "fraud", "police", "court",
        "threat", "baje lok",
    ]

    private static let greetings = [
        "namaskar", "namaste", "hello", "hi", "assalamu", "salaam",
        "good morning", "good evening", "dhonnobad", "thank",
    ]

    /// Check a customer message for pressure, shouting and missing
    /// respect. Score starts at 100: caps >40% of letters and >12
    /// letters -25; '!' count >2 -15; each pressure word present
    /// (substring, lowercase) -12 capped at -30; any shame word -40;
    /// no greeting word -10; length >600 chars -10; floor 0.
    /// Grade: >=80 warm, >=55 okay, >=30 pushy, else harmful.
    public static func toneCheck(_ message: String) throws -> ToneReport {
        let text = message.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else {
            throw DokanError.invalid("message must not be empty")
        }
        let low = text.lowercased()
        var score = 100
        var warnings: [String] = []
        var suggestions: [String] = []

        var letters = 0
        var caps = 0
        for scalar in text.unicodeScalars {
            if CharacterSet.letters.contains(scalar) {
                letters += 1
                if CharacterSet.uppercaseLetters.contains(scalar) {
                    caps += 1
                }
            }
        }
        if letters > 12 && Double(caps) / Double(letters) > 0.4 {
            score -= 25
            warnings.append("Mostly CAPITAL letters — reads as shouting.")
            suggestions.append("Write normally; use one short headline if needed.")
        }

        let bangs = text.filter { $0 == "!" }.count
        if bangs > 2 {
            score -= 15
            warnings.append("Too many exclamation marks — reads as pressure.")
            suggestions.append("One '!' is enough for a friendly message.")
        }

        let pressure = pressureWords.filter { low.contains($0) }
        if !pressure.isEmpty {
            score -= min(30, 12 * pressure.count)
            warnings.append("Pressure words found: " + pressure.joined(separator: ", ") + ".")
            suggestions.append("Replace pressure with a real reason + a real date, or drop it.")
        }

        let shame = shameWords.filter { low.contains($0) }
        if !shame.isEmpty {
            score -= 40
            warnings.append("Shaming/threatening words found: " + shame.joined(separator: ", ") + ".")
            suggestions.append("Never shame a customer; reputation travels faster than ads.")
        }

        if !greetings.contains(where: { low.contains($0) }) {
            score -= 10
            warnings.append("No greeting or thanks.")
            suggestions.append("Start with Namaskar/Hello and end with Dhonnobad/Thank you.")
        }

        if text.unicodeScalars.count > 600 {
            score -= 10
            warnings.append("Very long message; most people will not finish it.")
            suggestions.append("Keep the first message short: need, price, next step.")
        }

        if !text.contains("₹") && !low.contains("rs") && !low.contains("taka")
            && !low.contains("price") && !low.contains("dam") {
            suggestions.append("If this is an offer, add a clear starting price.")
        }

        score = max(0, score)
        let grade: String
        if score >= 80 {
            grade = "warm"
        } else if score >= 55 {
            grade = "okay"
        } else if score >= 30 {
            grade = "pushy"
        } else {
            grade = "harmful"
        }
        return ToneReport(score: score, grade: grade,
                          warnings: warnings, suggestions: suggestions)
    }

    // MARK: - Percent-encoding (byte-wise over UTF-8, uppercase hex)

    // WhatsApp mode: unreserved A-Za-z0-9_.-~ plus '/', space %20.
    // UPI form mode:  unreserved A-Za-z0-9_.-~ '*' encoded %2A, space '+'.
    private static func percentEncode(_ value: String, keepSlash: Bool,
                                      spaceAsPlus: Bool) -> String {
        let hexDigits: [Character] = Array("0123456789ABCDEF")
        var out = ""
        for byte in value.utf8 {
            let isUnreserved =
                (byte >= 65 && byte <= 90) ||    // A-Z
                (byte >= 97 && byte <= 122) ||   // a-z
                (byte >= 48 && byte <= 57) ||    // 0-9
                byte == 95 || byte == 46 ||      // _ .
                byte == 45 || byte == 126 ||     // - ~
                (keepSlash && byte == 47)        // /
            if isUnreserved {
                out.append(Character(UnicodeScalar(byte)))
            } else if spaceAsPlus && byte == 32 {
                out.append("+")
            } else {
                out.append("%")
                out.append(hexDigits[Int(byte >> 4)])
                out.append(hexDigits[Int(byte & 15)])
            }
        }
        return out
    }

    // MARK: - Decimal-string parsing (integer arithmetic only)

    private struct ParsedDecimal {
        let negative: Bool
        let value: Int64 // digits with the point removed
        let scale: Int   // number of digits after the point
    }

    /// Parse a plain decimal string: optional '-', digits, optional
    /// '.' + digits. No exponent notation, no grouping separators.
    private static func parseDecimal(_ text: String, field: String) throws -> ParsedDecimal {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        var negative = false
        var digits = ""
        var scale = 0
        var seenDot = false
        var seenDigit = false
        for (index, c) in trimmed.enumerated() {
            if index == 0 && c == "-" {
                negative = true
            } else if c == "." && !seenDot {
                seenDot = true
            } else if c >= "0" && c <= "9" {
                seenDigit = true
                digits.append(c)
                if seenDot { scale += 1 }
            } else {
                throw DokanError.invalid("\(field) must be a number, got '\(text)'")
            }
        }
        guard seenDigit, scale <= 15 else {
            throw DokanError.invalid("\(field) must be a number, got '\(text)'")
        }
        var value: Int64 = 0
        for c in digits {
            guard let digit = c.wholeNumberValue else {
                throw DokanError.invalid("\(field) must be a number, got '\(text)'")
            }
            let multiplied = value.multipliedReportingOverflow(by: 10)
            let added = multiplied.partialValue.addingReportingOverflow(Int64(digit))
            guard !multiplied.overflow && !added.overflow else {
                throw DokanError.invalid("\(field) is too large: '\(text)'")
            }
            value = added.partialValue
        }
        return ParsedDecimal(negative: negative, value: value, scale: scale)
    }

    /// Paise value of a decimal string, ROUND_HALF_UP to 2dp
    /// (the GST amount rule). Sign is preserved for validation.
    private static func roundedPaise(_ text: String, field: String) throws -> Int64 {
        let parsed = try parseDecimal(text, field: field)
        let paise: Int64
        if parsed.scale <= 2 {
            guard parsed.value <= Int64.max / 100 else {
                throw DokanError.invalid("\(field) is too large: '\(text)'")
            }
            paise = parsed.value * pow10(2 - parsed.scale)
        } else {
            paise = try roundHalfUpDiv(parsed.value, pow10(parsed.scale - 2))
        }
        return parsed.negative ? -paise : paise
    }

    /// Paise value of a decimal string that must have at most 2
    /// decimal places (the UPI amount rule; trailing zeros beyond
    /// 2dp such as "10.500" are still exact and accepted, matching
    /// the Python core's Decimal comparison).
    private static func exactPaise(_ text: String, field: String) throws -> Int64 {
        let parsed = try parseDecimal(text, field: field)
        let paise: Int64
        if parsed.scale <= 2 {
            guard parsed.value <= Int64.max / 100 else {
                throw DokanError.invalid("\(field) is too large: '\(text)'")
            }
            paise = parsed.value * pow10(2 - parsed.scale)
        } else {
            let divisor = pow10(parsed.scale - 2)
            guard parsed.value % divisor == 0 else {
                throw DokanError.invalid("\(field) can have at most two decimal places")
            }
            paise = parsed.value / divisor
        }
        return parsed.negative ? -paise : paise
    }

    /// round(numerator / denominator) with halves rounding up.
    /// Both operands must be non-negative; denominator > 0.
    private static func roundHalfUpDiv(_ numerator: Int64,
                                       _ denominator: Int64) throws -> Int64 {
        guard denominator > 0 && numerator >= 0 else {
            throw DokanError.invalid("internal rounding error")
        }
        let quotient = numerator / denominator
        let remainder = numerator % denominator
        return remainder * 2 >= denominator ? quotient + 1 : quotient
    }

    private static func pow10(_ exponent: Int) -> Int64 {
        var result: Int64 = 1
        for _ in 0..<exponent {
            result *= 10
        }
        return result
    }

    private static func isAsciiLetter(_ c: Character) -> Bool {
        return (c >= "A" && c <= "Z") || (c >= "a" && c <= "z")
    }

    private static func isAsciiAlphaNumeric(_ c: Character) -> Bool {
        return isAsciiLetter(c) || (c >= "0" && c <= "9")
    }
}
