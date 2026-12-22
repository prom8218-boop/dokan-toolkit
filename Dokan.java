package in.dokan;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/**
 * dokan-toolkit — Java port (STAGED, not yet verified: see ../README.md
 * in ports/java). Offline ethical helpers for Indian small businesses.
 *
 * <p>Link builders only: this class builds {@code wa.me} and
 * {@code upi://pay} links that a customer taps and approves in their
 * own app. It never sends a message, never touches money, and makes
 * no network calls. Standard library only, Java 17+.
 *
 * <p>Behaviour is defined by {@code conformance/fixtures.json} in the
 * repository root (generated from the Python core). Money uses
 * {@link BigDecimal} with {@link RoundingMode#HALF_UP} to paise —
 * never binary floating point for a final amount.
 */
public final class Dokan {

    private Dokan() {
    }

    // ------------------------------------------------------------------
    // Phone + WhatsApp
    // ------------------------------------------------------------------

    /**
     * Return a 10-digit Indian mobile number, or throw
     * {@link IllegalArgumentException}. Accepts {@code 98765 43210},
     * {@code +91-98765-43210}, {@code 09876543210}, {@code 919876543210}.
     */
    public static String normalizePhone(String phone) {
        if (phone == null || phone.trim().isEmpty()) {
            throw new IllegalArgumentException("phone must be a non-empty string");
        }
        StringBuilder digits = new StringBuilder();
        for (int i = 0; i < phone.length(); i++) {
            char c = phone.charAt(i);
            if (c >= '0' && c <= '9') {
                digits.append(c);
            }
        }
        String d = digits.toString();
        if (d.length() == 12 && d.startsWith("91")) {
            d = d.substring(2);
        } else if (d.length() == 11 && d.startsWith("0")) {
            d = d.substring(1);
        }
        if (d.length() != 10) {
            throw new IllegalArgumentException(
                    "expected a 10-digit Indian mobile number, got " + phone);
        }
        char first = d.charAt(0);
        if (first != '6' && first != '7' && first != '8' && first != '9') {
            throw new IllegalArgumentException(
                    "Indian mobile numbers start with 6, 7, 8 or 9");
        }
        return d;
    }

    /** Build a {@code https://wa.me/91...} link with no prefilled text. */
    public static String whatsappLink(String phone) {
        return whatsappLink(phone, "");
    }

    /**
     * Build a {@code https://wa.me/91...} link with optional prefilled
     * text. The message is trimmed; if non-empty it is percent-encoded
     * as UTF-8 with unreserved {@code A-Za-z0-9_.-~} and {@code '/'}
     * left as-is, space as {@code %20} (never {@code '+'}). This
     * matches Python {@code urllib.parse.quote} with its defaults.
     */
    public static String whatsappLink(String phone, String message) {
        String number = normalizePhone(phone);
        String link = "https://wa.me/91" + number;
        String text = message == null ? "" : message.trim();
        if (!text.isEmpty()) {
            link += "?text=" + percentEncode(text, true);
        }
        return link;
    }

    // ------------------------------------------------------------------
    // UPI
    // ------------------------------------------------------------------

    private static final Pattern VPA =
            Pattern.compile("^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$");

    /** Build a UPI deep link with no amount and no note. */
    public static String upiLink(String vpa, String payeeName) {
        return upiLink(vpa, payeeName, null, "");
    }

    /**
     * Build a UPI deep link ({@code upi://pay?...}) for a virtual
     * payment address. Parameter order is {@code pa}, {@code pn},
     * then {@code am}+{@code cu=INR} if an amount is given, then
     * {@code tn} if a note is given. Values are form-encoded:
     * space as {@code '+'}, unreserved {@code A-Za-z0-9_.-~} and
     *  everything else {@code %XX} uppercase
     * hex UTF-8 (Python {@code urlencode}/{@code quote_plus}).
     *
     * @param amount decimal string such as {@code "499"} or
     *               {@code "10.5"}, or {@code null} for no amount.
     *               Must be &gt; 0 with at most two decimal places;
     *               formatted to two decimal places in the link.
     */
    public static String upiLink(String vpa, String payeeName, String amount, String note) {
        String cleanVpa = vpa == null ? "" : vpa.trim();
        if (!VPA.matcher(cleanVpa).matches()) {
            throw new IllegalArgumentException("invalid UPI id (VPA): " + vpa);
        }
        String cleanName = payeeName == null ? "" : payeeName.trim();
        if (cleanName.isEmpty()) {
            throw new IllegalArgumentException("payee_name must not be empty");
        }
        StringBuilder link = new StringBuilder("upi://pay?");
        link.append("pa=").append(formEncode(cleanVpa));
        link.append("&pn=").append(formEncode(cleanName));
        if (amount != null) {
            link.append("&am=").append(formatUpiAmount(amount));
            link.append("&cu=INR");
        }
        String cleanNote = note == null ? "" : note.trim();
        if (!cleanNote.isEmpty()) {
            link.append("&tn=").append(formEncode(cleanNote));
        }
        return link.toString();
    }

    private static String formatUpiAmount(String amount) {
        BigDecimal value;
        try {
            value = new BigDecimal(amount.trim());
        } catch (NumberFormatException | NullPointerException e) {
            throw new IllegalArgumentException("invalid amount: " + amount);
        }
        if (value.compareTo(BigDecimal.ZERO) <= 0) {
            throw new IllegalArgumentException("amount must be greater than zero");
        }
        BigDecimal rounded = value.setScale(2, RoundingMode.HALF_UP);
        if (value.compareTo(rounded) != 0) {
            throw new IllegalArgumentException(
                    "amount can have at most two decimal places");
        }
        return rounded.toPlainString();
    }

    // ------------------------------------------------------------------
    // GST
    // ------------------------------------------------------------------

    /**
     * GST split. All money fields are two-decimal strings (paise
     * exact); {@code cgst + sgst} always equals {@code gstAmount}.
     */
    public record GstBreakdown(
            String baseAmount,
            String gstAmount,
            String totalAmount,
            String ratePercent,
            String cgst,
            String sgst) {
    }

    /**
     * Split an amount into base + GST (CGST/SGST halves for
     * intra-state supply). Money is decimal, ROUND_HALF_UP to paise.
     * Exclusive: {@code base=round(amount)},
     * {@code gst=round(base*rate/100)}, {@code total=base+gst}.
     * Inclusive: {@code total=round(amount)},
     * {@code base=round(total*100/(100+rate))},
     * {@code gst=total-base}. {@code cgst=round(gst/2)},
     * {@code sgst=gst-cgst}.
     */
    public static GstBreakdown gstBreakdown(String amount, String ratePercent,
                                            boolean inclusive) {
        BigDecimal amt = parseDecimal(amount, "amount");
        BigDecimal rate = parseDecimal(ratePercent, "rate_percent");
        if (amt.compareTo(BigDecimal.ZERO) < 0) {
            throw new IllegalArgumentException("amount must not be negative");
        }
        if (rate.compareTo(BigDecimal.ZERO) < 0
                || rate.compareTo(new BigDecimal("100")) > 0) {
            throw new IllegalArgumentException(
                    "rate_percent must be between 0 and 100");
        }
        BigDecimal base;
        BigDecimal gst;
        BigDecimal total;
        if (inclusive) {
            total = roundPaise(amt);
            // divide(..., 2, HALF_UP) rounds the exact quotient to
            // paise, matching Decimal quantize after division.
            base = total.multiply(new BigDecimal("100"))
                    .divide(new BigDecimal("100").add(rate), 2, RoundingMode.HALF_UP);
            gst = total.subtract(base);
        } else {
            base = roundPaise(amt);
            gst = roundPaise(base.multiply(rate).movePointLeft(2));
            total = base.add(gst);
        }
        BigDecimal cgst = gst.divide(new BigDecimal("2"), 2, RoundingMode.HALF_UP);
        BigDecimal sgst = gst.subtract(cgst);
        return new GstBreakdown(
                money(base), money(gst), money(total),
                rate.toPlainString(), money(cgst), money(sgst));
    }

    private static BigDecimal parseDecimal(String value, String field) {
        try {
            return new BigDecimal(value.trim());
        } catch (NumberFormatException | NullPointerException e) {
            throw new IllegalArgumentException(
                    field + " must be a number, got " + value);
        }
    }

    private static BigDecimal roundPaise(BigDecimal value) {
        return value.setScale(2, RoundingMode.HALF_UP);
    }

    private static String money(BigDecimal value) {
        return roundPaise(value).toPlainString();
    }

    // ------------------------------------------------------------------
    // Slugify
    // ------------------------------------------------------------------

    /**
     * Turn a page/product title into a clean lowercase URL slug:
     * Unicode NFKD, drop non-ASCII, lowercase, replace each run of
     * non {@code [a-z0-9]} with one {@code '-'}, trim {@code '-'}.
     * An empty result is an error.
     */
    public static String slugify(String text) {
        if (text == null) {
            throw new IllegalArgumentException("cannot make a slug from null");
        }
        String normalized = Normalizer.normalize(text, Normalizer.Form.NFKD);
        StringBuilder ascii = new StringBuilder();
        for (int i = 0; i < normalized.length(); i++) {
            char c = normalized.charAt(i);
            if (c < 128) {
                ascii.append(c);
            }
        }
        String lower = ascii.toString().toLowerCase(Locale.ROOT);
        StringBuilder slug = new StringBuilder();
        boolean pendingHyphen = false;
        for (int i = 0; i < lower.length(); i++) {
            char c = lower.charAt(i);
            boolean keep = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
            if (keep) {
                if (pendingHyphen && slug.length() > 0) {
                    slug.append('-');
                }
                pendingHyphen = false;
                slug.append(c);
            } else {
                pendingHyphen = true;
            }
        }
        if (slug.length() == 0) {
            throw new IllegalArgumentException("cannot make a slug from " + text);
        }
        return slug.toString();
    }

    // ------------------------------------------------------------------
    // Tone check (Manush Engine subset)
    // ------------------------------------------------------------------

    private static final String[] PRESSURE_WORDS = {
            "hurry", "last chance", "only today", "offer ends", "buy now",
            "limited offer", "act fast", "jaldi", "taratari", "ajkei",
            "shesh sujog", "miss korben na", "ekhuni kinun"
    };

    private static final String[] SHAME_WORDS = {
            "shame", "lojja", "chor", "fraud", "police", "court",
            "threat", "baje lok"
    };

    private static final String[] GREETINGS = {
            "namaskar", "namaste", "hello", "hi", "assalamu", "salaam",
            "good morning", "good evening", "dhonnobad", "thank"
    };

    /** Tone score (0-100), grade, and human-readable warnings. */
    public record ToneReport(int score, String grade, List<String> warnings) {
    }

    /**
     * Check a customer message for pressure, shouting and missing
     * respect. Score starts at 100: mostly-caps (&gt;40% of letters
     * uppercase and &gt;12 letters) -25; more than two {@code '!'}
     * -15; each pressure word present (substring, lowercase) -12,
     * capped at -30; any shame word -40; no greeting word -10;
     * length &gt; 600 chars -10; floor 0. Grade: &gt;=80 warm,
     * &gt;=55 okay, &gt;=30 pushy, else harmful.
     */
    public static ToneReport toneCheck(String message) {
        String text = message == null ? "" : message.trim();
        if (text.isEmpty()) {
            throw new IllegalArgumentException("message must not be empty");
        }
        String low = text.toLowerCase(Locale.ROOT);
        int score = 100;
        List<String> warnings = new ArrayList<>();

        int letters = 0;
        int caps = 0;
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (Character.isLetter(c)) {
                letters++;
                if (Character.isUpperCase(c)) {
                    caps++;
                }
            }
        }
        // caps / letters > 0.4, in exact integer arithmetic.
        if (letters > 12 && 5 * caps > 2 * letters) {
            score -= 25;
            warnings.add("Mostly CAPITAL letters — reads as shouting.");
        }
        int bangs = 0;
        for (int i = 0; i < text.length(); i++) {
            if (text.charAt(i) == '!') {
                bangs++;
            }
        }
        if (bangs > 2) {
            score -= 15;
            warnings.add("Too many exclamation marks — reads as pressure.");
        }
        List<String> pressure = presentWords(low, PRESSURE_WORDS);
        if (!pressure.isEmpty()) {
            score -= Math.min(30, 12 * pressure.size());
            warnings.add("Pressure words found: " + String.join(", ", pressure) + ".");
        }
        List<String> shame = presentWords(low, SHAME_WORDS);
        if (!shame.isEmpty()) {
            score -= 40;
            warnings.add("Shaming/threatening words found: "
                    + String.join(", ", shame) + ".");
        }
        if (presentWords(low, GREETINGS).isEmpty()) {
            score -= 10;
            warnings.add("No greeting or thanks.");
        }
        if (text.codePointCount(0, text.length()) > 600) {
            score -= 10;
            warnings.add("Very long message; most people will not finish it.");
        }
        score = Math.max(0, score);
        String grade = score >= 80 ? "warm"
                : score >= 55 ? "okay"
                : score >= 30 ? "pushy"
                : "harmful";
        return new ToneReport(score, grade, List.copyOf(warnings));
    }

    private static List<String> presentWords(String low, String[] words) {
        List<String> found = new ArrayList<>();
        for (String word : words) {
            if (low.contains(word)) {
                found.add(word);
            }
        }
        return found;
    }

    // ------------------------------------------------------------------
    // Percent-encoding helpers
    // ------------------------------------------------------------------

    private static final char[] HEX = "0123456789ABCDEF".toCharArray();

    private static boolean isUnreserved(int b) {
        return (b >= 'A' && b <= 'Z')
                || (b >= 'a' && b <= 'z')
                || (b >= '0' && b <= '9')
                || b == '_' || b == '.' || b == '-' || b == '~';
    }

    /**
     * WhatsApp encoding: unreserved and {@code '/'} kept, space as
     * {@code %20}. The {@code keepSlash} flag documents the one
     * difference from form encoding.
     */
    private static String percentEncode(String text, boolean keepSlash) {
        StringBuilder out = new StringBuilder();
        for (byte raw : text.getBytes(StandardCharsets.UTF_8)) {
            int b = raw & 0xFF;
            if (isUnreserved(b) || (keepSlash && b == '/')) {
                out.append((char) b);
            } else {
                out.append('%').append(HEX[b >> 4]).append(HEX[b & 0x0F]);
            }
        }
        return out.toString();
    }

    /** UPI form encoding: space as {@code '+'}, {@code '*'} kept. */
    private static String formEncode(String text) {
        StringBuilder out = new StringBuilder();
        for (byte raw : text.getBytes(StandardCharsets.UTF_8)) {
            int b = raw & 0xFF;
            if (b == ' ') {
                out.append('+');
            } else if (isUnreserved(b)) {
                out.append((char) b);
            } else {
                out.append('%').append(HEX[b >> 4]).append(HEX[b & 0x0F]);
            }
        }
        return out.toString();
    }
}
