package dokan

import java.text.Normalizer
import java.util.Locale

/**
 * dokan-toolkit — Kotlin port (STAGED, not yet verified: see the
 * README in ports/kotlin). Offline ethical helpers for Indian small
 * businesses.
 *
 * Link builders only: this object builds `wa.me` and `upi://pay`
 * links that a customer taps and approves in their own app. It never
 * sends a message, never touches money, and makes no network calls.
 * Kotlin standard library only (plus `java.text.Normalizer`).
 *
 * Behaviour is defined by `conformance/fixtures.json` in the
 * repository root (generated from the Python core). Money is integer
 * paise in [Long] with ROUND_HALF_UP — never binary floating point
 * for a final amount. Overflow in intermediate arithmetic throws
 * [ArithmeticException] rather than silently producing a wrong
 * amount.
 */

/** GST split; money fields are two-decimal strings, paise exact. */
data class GstBreakdown(
    val baseAmount: String,
    val gstAmount: String,
    val totalAmount: String,
    val ratePercent: String,
    val cgst: String,
    val sgst: String,
)

/** Tone score (0-100), grade, and human-readable warnings. */
data class ToneReport(
    val score: Int,
    val grade: String,
    val warnings: List<String>,
)

object Dokan {

    // ------------------------------------------------------------------
    // Phone + WhatsApp
    // ------------------------------------------------------------------

    /**
     * Return a 10-digit Indian mobile number, or throw
     * [IllegalArgumentException]. Accepts `98765 43210`,
     * `+91-98765-43210`, `09876543210`, `919876543210`.
     */
    fun normalizePhone(phone: String): String {
        require(phone.isNotBlank()) { "phone must be a non-empty string" }
        var digits = phone.filter { it in '0'..'9' }
        if (digits.length == 12 && digits.startsWith("91")) {
            digits = digits.substring(2)
        } else if (digits.length == 11 && digits.startsWith("0")) {
            digits = digits.substring(1)
        }
        require(digits.length == 10) {
            "expected a 10-digit Indian mobile number, got $phone"
        }
        require(digits[0] in "6789") {
            "Indian mobile numbers start with 6, 7, 8 or 9"
        }
        return digits
    }

    /**
     * Build a `https://wa.me/91...` link with optional prefilled
     * text. The message is trimmed; if non-empty it is
     * percent-encoded as UTF-8 with unreserved `A-Za-z0-9_.-~` and
     * `/` left as-is, space as `%20` (never `+`). This matches
     * Python `urllib.parse.quote` with its defaults.
     */
    fun whatsappLink(phone: String, message: String = ""): String {
        val link = "https://wa.me/91" + normalizePhone(phone)
        val text = message.trim()
        return if (text.isEmpty()) link else link + "?text=" + percentEncode(text)
    }

    // ------------------------------------------------------------------
    // UPI
    // ------------------------------------------------------------------

    private val vpaRegex =
        Regex("""^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$""")

    /**
     * Build a UPI deep link (`upi://pay?...`) for a virtual payment
     * address. Parameter order is `pa`, `pn`, then `am`+`cu=INR` if
     * an amount is given, then `tn` if a note is given. Values are
     * form-encoded: space as `+`, unreserved `A-Za-z0-9_.-~` and
     * `*` left as-is, everything else `%XX` uppercase hex UTF-8
     * (Python `urlencode`/`quote_plus`).
     *
     * @param amount decimal string such as `"499"` or `"10.5"`, or
     *   null for no amount. Must be > 0 with at most two decimal
     *   places; formatted to two decimal places in the link.
     */
    fun upiLink(
        vpa: String,
        payeeName: String,
        amount: String? = null,
        note: String = "",
    ): String {
        val cleanVpa = vpa.trim()
        require(vpaRegex.matches(cleanVpa)) { "invalid UPI id (VPA): $vpa" }
        val cleanName = payeeName.trim()
        require(cleanName.isNotEmpty()) { "payee_name must not be empty" }
        val link = StringBuilder("upi://pay?")
        link.append("pa=").append(formEncode(cleanVpa))
        link.append("&pn=").append(formEncode(cleanName))
        if (amount != null) {
            link.append("&am=").append(formatUpiAmount(amount))
            link.append("&cu=INR")
        }
        val cleanNote = note.trim()
        if (cleanNote.isNotEmpty()) {
            link.append("&tn=").append(formEncode(cleanNote))
        }
        return link.toString()
    }

    private fun formatUpiAmount(amount: String): String {
        val parts = parseDecimal(amount, "amount")
        require(parts.unscaled > 0) { "amount must be greater than zero" }
        val paise: Long = if (parts.scale <= 2) {
            mulExact(parts.unscaled, pow10(2 - parts.scale))
        } else {
            val divisor = pow10(parts.scale - 2)
            require(parts.unscaled % divisor == 0L) {
                "amount can have at most two decimal places"
            }
            parts.unscaled / divisor
        }
        return formatPaise(paise)
    }

    // ------------------------------------------------------------------
    // GST (integer paise)
    // ------------------------------------------------------------------

    /**
     * Split an amount into base + GST (CGST/SGST halves for
     * intra-state supply). Money is integer paise, ROUND_HALF_UP.
     * Exclusive: `base=round(amount)`, `gst=round(base*rate/100)`,
     * `total=base+gst`. Inclusive: `total=round(amount)`,
     * `base=round(total*100/(100+rate))`, `gst=total-base`.
     * `cgst=round(gst/2)`, `sgst=gst-cgst`, so the halves always
     * add back up to the GST amount.
     */
    fun gstBreakdown(
        amount: String,
        ratePercent: String,
        inclusive: Boolean,
    ): GstBreakdown {
        val amt = parseDecimal(amount, "amount")
        val rate = parseDecimal(ratePercent, "rate_percent")
        require(amt.unscaled >= 0) { "amount must not be negative" }
        // rate = rate.unscaled / 10^rate.scale, must be within 0..100.
        val rateDen = pow10(rate.scale)
        require(rate.unscaled >= 0 && rate.unscaled <= mulExact(100, rateDen)) {
            "rate_percent must be between 0 and 100"
        }
        val amountPaise = toPaiseRounded(amt)
        val basePaise: Long
        val gstPaise: Long
        val totalPaise: Long
        if (inclusive) {
            totalPaise = amountPaise
            // round(total * 100 / (100 + rate)) with rate as a fraction:
            // total*100*rateDen / (100*rateDen + rate.unscaled)
            basePaise = halfUpDiv(
                mulExact(mulExact(totalPaise, 100), rateDen),
                addExact(mulExact(100, rateDen), rate.unscaled),
            )
            gstPaise = totalPaise - basePaise
        } else {
            basePaise = amountPaise
            // round(base * rate / 100) with rate as a fraction.
            gstPaise = halfUpDiv(
                mulExact(basePaise, rate.unscaled),
                mulExact(100, rateDen),
            )
            totalPaise = addExact(basePaise, gstPaise)
        }
        val cgstPaise = halfUpDiv(gstPaise, 2)
        val sgstPaise = gstPaise - cgstPaise
        return GstBreakdown(
            baseAmount = formatPaise(basePaise),
            gstAmount = formatPaise(gstPaise),
            totalAmount = formatPaise(totalPaise),
            ratePercent = ratePercent.trim(),
            cgst = formatPaise(cgstPaise),
            sgst = formatPaise(sgstPaise),
        )
    }

    /** Decimal value as `unscaled / 10^scale`, with `scale >= 0`. */
    private class DecimalParts(val unscaled: Long, val scale: Int)

    private val decimalRegex =
        Regex("""^([+-]?)(\d*)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$""")

    private fun parseDecimal(value: String, field: String): DecimalParts {
        val match = decimalRegex.matchEntire(value.trim())
            ?: throw IllegalArgumentException("$field must be a number, got $value")
        val sign = match.groupValues[1]
        val intPart = match.groupValues[2]
        val fracPart = match.groupValues[3]
        val exponentText = match.groupValues[4]
        require(intPart.isNotEmpty() || fracPart.isNotEmpty()) {
            "$field must be a number, got $value"
        }
        val exponent = if (exponentText.isEmpty()) 0
            else exponentText.toIntOrNull()
                ?: throw IllegalArgumentException("$field must be a number, got $value")
        var unscaled = (intPart + fracPart).toLongOrNull()
            ?: throw IllegalArgumentException("$field is too large, got $value")
        var scale = fracPart.length - exponent
        if (scale < 0) {
            unscaled = mulExact(unscaled, pow10(-scale))
            scale = 0
        }
        if (sign == "-") unscaled = -unscaled
        return DecimalParts(unscaled, scale)
    }

    private fun toPaiseRounded(parts: DecimalParts): Long =
        if (parts.scale <= 2) {
            mulExact(parts.unscaled, pow10(2 - parts.scale))
        } else {
            halfUpDiv(parts.unscaled, pow10(parts.scale - 2))
        }

    /** `round(n / d)` with halves rounding up; requires `n >= 0`, `d > 0`. */
    private fun halfUpDiv(n: Long, d: Long): Long {
        require(n >= 0 && d > 0) { "halfUpDiv needs n >= 0 and d > 0" }
        // floor(n/d + 1/2), in exact integer arithmetic.
        return addExact(mulExact(2, n), d) / mulExact(2, d)
    }

    private fun pow10(n: Int): Long {
        require(n >= 0) { "pow10 needs n >= 0" }
        var result = 1L
        repeat(n) { result = mulExact(result, 10) }
        return result
    }

    private fun mulExact(a: Long, b: Long): Long {
        if ((a == -1L && b == Long.MIN_VALUE) ||
            (b == -1L && a == Long.MIN_VALUE)
        ) {
            throw ArithmeticException("money value too large: $a * $b")
        }
        val result = a * b
        if (a != 0L && result / a != b) {
            throw ArithmeticException("money value too large: $a * $b")
        }
        return result
    }

    private fun addExact(a: Long, b: Long): Long {
        val result = a + b
        if ((a xor result) and (b xor result) < 0) {
            throw ArithmeticException("money value too large: $a + $b")
        }
        return result
    }

    private fun formatPaise(paise: Long): String {
        require(paise >= 0) { "paise must not be negative" }
        val rupees = paise / 100
        val rest = (paise % 100).toString().padStart(2, '0')
        return "$rupees.$rest"
    }

    // ------------------------------------------------------------------
    // Slugify
    // ------------------------------------------------------------------

    /**
     * Turn a page/product title into a clean lowercase URL slug:
     * Unicode NFKD, drop non-ASCII, lowercase, replace each run of
     * non `[a-z0-9]` with one `-`, trim `-`. An empty result is an
     * error.
     */
    fun slugify(text: String): String {
        val normalized = Normalizer.normalize(text, Normalizer.Form.NFKD)
        val lower = normalized.filter { it.code < 128 }.lowercase(Locale.ROOT)
        val slug = StringBuilder()
        var pendingHyphen = false
        for (c in lower) {
            if (c in 'a'..'z' || c in '0'..'9') {
                if (pendingHyphen && slug.isNotEmpty()) slug.append('-')
                pendingHyphen = false
                slug.append(c)
            } else {
                pendingHyphen = true
            }
        }
        require(slug.isNotEmpty()) { "cannot make a slug from $text" }
        return slug.toString()
    }

    // ------------------------------------------------------------------
    // Tone check (Manush Engine subset)
    // ------------------------------------------------------------------

    private val pressureWords = listOf(
        "hurry", "last chance", "only today", "offer ends", "buy now",
        "limited offer", "act fast", "jaldi", "taratari", "ajkei",
        "shesh sujog", "miss korben na", "ekhuni kinun",
    )

    private val shameWords = listOf(
        "shame", "lojja", "chor", "fraud", "police", "court",
        "threat", "baje lok",
    )

    private val greetings = listOf(
        "namaskar", "namaste", "hello", "hi", "assalamu", "salaam",
        "good morning", "good evening", "dhonnobad", "thank",
    )

    /**
     * Check a customer message for pressure, shouting and missing
     * respect. Score starts at 100: mostly-caps (>40% of letters
     * uppercase and >12 letters) -25; more than two `!` -15; each
     * pressure word present (substring, lowercase) -12, capped at
     * -30; any shame word -40; no greeting word -10; length > 600
     * chars -10; floor 0. Grade: >=80 warm, >=55 okay, >=30 pushy,
     * else harmful.
     */
    fun toneCheck(message: String): ToneReport {
        val text = message.trim()
        require(text.isNotEmpty()) { "message must not be empty" }
        val low = text.lowercase(Locale.ROOT)
        var score = 100
        val warnings = mutableListOf<String>()

        val letters = text.count { it.isLetter() }
        val caps = text.count { it.isLetter() && it.isUpperCase() }
        // caps / letters > 0.4, in exact integer arithmetic.
        if (letters > 12 && 5 * caps > 2 * letters) {
            score -= 25
            warnings.add("Mostly CAPITAL letters — reads as shouting.")
        }
        if (text.count { it == '!' } > 2) {
            score -= 15
            warnings.add("Too many exclamation marks — reads as pressure.")
        }
        val pressure = pressureWords.filter { it in low }
        if (pressure.isNotEmpty()) {
            score -= minOf(30, 12 * pressure.size)
            warnings.add("Pressure words found: ${pressure.joinToString(", ")}.")
        }
        val shame = shameWords.filter { it in low }
        if (shame.isNotEmpty()) {
            score -= 40
            warnings.add(
                "Shaming/threatening words found: ${shame.joinToString(", ")}.",
            )
        }
        if (greetings.none { it in low }) {
            score -= 10
            warnings.add("No greeting or thanks.")
        }
        // Code-point count, matching Python len() on str.
        if (text.count { !it.isLowSurrogate() } > 600) {
            score -= 10
            warnings.add("Very long message; most people will not finish it.")
        }
        score = maxOf(0, score)
        val grade = when {
            score >= 80 -> "warm"
            score >= 55 -> "okay"
            score >= 30 -> "pushy"
            else -> "harmful"
        }
        return ToneReport(score, grade, warnings.toList())
    }

    // ------------------------------------------------------------------
    // Percent-encoding helpers
    // ------------------------------------------------------------------

    private const val HEX = "0123456789ABCDEF"

    private fun isUnreserved(b: Int): Boolean =
        b in 'A'.code..'Z'.code ||
            b in 'a'.code..'z'.code ||
            b in '0'.code..'9'.code ||
            b == '_'.code || b == '.'.code || b == '-'.code || b == '~'.code

    /** WhatsApp encoding: unreserved and `/` kept, space as `%20`. */
    private fun percentEncode(text: String): String {
        val out = StringBuilder()
        for (raw in text.toByteArray(Charsets.UTF_8)) {
            val b = raw.toInt() and 0xFF
            if (isUnreserved(b) || b == '/'.code) {
                out.append(b.toChar())
            } else {
                out.append('%').append(HEX[b shr 4]).append(HEX[b and 0x0F])
            }
        }
        return out.toString()
    }

    /** UPI form encoding: space as `+`, `*` kept. */
    private fun formEncode(text: String): String {
        val out = StringBuilder()
        for (raw in text.toByteArray(Charsets.UTF_8)) {
            val b = raw.toInt() and 0xFF
            when {
                b == ' '.code -> out.append('+')
                isUnreserved(b) -> out.append(b.toChar())
                else -> out.append('%').append(HEX[b shr 4]).append(HEX[b and 0x0F])
            }
        }
        return out.toString()
    }
}
