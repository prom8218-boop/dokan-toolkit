// dokan-toolkit — C#/.NET port (STAGED, not yet verified: see README.md).
//
// Offline ethical helpers for Indian small businesses, matching the
// shared contract in ../../conformance/fixtures.json exactly:
//   NormalizePhone, WhatsAppLink, UpiLink, GstBreakdown, Slugify, ToneCheck.
//
// Link builders only: this code never sends a message and never touches
// money. The customer taps the link and approves in their own app.
// No network, no API keys, no fake reviews/prices/scarcity.
//
// Money uses System.Decimal (never binary floating point) and rounds
// ROUND_HALF_UP to paise. Amounts/rates here are non-negative, so
// MidpointRounding.AwayFromZero is exactly ROUND_HALF_UP.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace DokanToolkit
{
    /// <summary>Result of <see cref="Dokan.GstBreakdown"/>. All values are
    /// decimals already rounded to paise (2 decimal places).</summary>
    public readonly struct GstBreakdownResult
    {
        public GstBreakdownResult(decimal baseAmount, decimal gstAmount,
            decimal totalAmount, decimal ratePercent, decimal cgst, decimal sgst)
        {
            BaseAmount = baseAmount;
            GstAmount = gstAmount;
            TotalAmount = totalAmount;
            RatePercent = ratePercent;
            Cgst = cgst;
            Sgst = sgst;
        }

        public decimal BaseAmount { get; }
        public decimal GstAmount { get; }
        public decimal TotalAmount { get; }
        public decimal RatePercent { get; }
        public decimal Cgst { get; }
        public decimal Sgst { get; }

        /// <summary>Format a paise-rounded decimal as a 2dp string, e.g. "499.00".</summary>
        public static string Format(decimal value)
        {
            return value.ToString("0.00", CultureInfo.InvariantCulture);
        }
    }

    /// <summary>Result of <see cref="Dokan.ToneCheck"/>.</summary>
    public readonly struct ToneReport
    {
        public ToneReport(int score, string grade, IReadOnlyList<string> warnings,
            IReadOnlyList<string> suggestions)
        {
            Score = score;
            Grade = grade;
            Warnings = warnings;
            Suggestions = suggestions;
        }

        public int Score { get; }
        public string Grade { get; }
        public IReadOnlyList<string> Warnings { get; }
        public IReadOnlyList<string> Suggestions { get; }
    }

    public static class Dokan
    {
        // ----------------------------------------------------------------
        // Phone + WhatsApp
        // ----------------------------------------------------------------

        /// <summary>Return a 10-digit Indian mobile number, or throw
        /// <see cref="ArgumentException"/>. Accepts "98765 43210",
        /// "+91-98765-43210", "09876543210", "919876543210".</summary>
        public static string NormalizePhone(string phone)
        {
            if (phone == null || phone.Trim().Length == 0)
                throw new ArgumentException("phone must be a non-empty string", nameof(phone));

            var digits = new StringBuilder();
            foreach (char c in phone)
            {
                if (c >= '0' && c <= '9')
                    digits.Append(c);
            }
            string d = digits.ToString();

            if (d.Length == 12 && d.StartsWith("91", StringComparison.Ordinal))
                d = d.Substring(2);
            else if (d.Length == 11 && d.StartsWith("0", StringComparison.Ordinal))
                d = d.Substring(1);

            if (d.Length != 10)
                throw new ArgumentException(
                    "expected a 10-digit Indian mobile number, got '" + phone + "'", nameof(phone));
            if (d[0] != '6' && d[0] != '7' && d[0] != '8' && d[0] != '9')
                throw new ArgumentException(
                    "Indian mobile numbers start with 6, 7, 8 or 9", nameof(phone));
            return d;
        }

        /// <summary>Build a https://wa.me/91... link with optional prefilled
        /// text. Encoding (fixtures contract): percent-encode UTF-8,
        /// unreserved A-Za-z0-9_.-~ and '/' left as-is, space = %20
        /// (never '+'). Message is trimmed; empty message adds no ?text=.</summary>
        public static string WhatsAppLink(string phone, string message = "")
        {
            string number = NormalizePhone(phone);
            string link = "https://wa.me/91" + number;
            string text = (message ?? "").Trim();
            if (text.Length > 0)
                link += "?text=" + PercentEncode(text, keepSlash: true, spaceAsPlus: false);
            return link;
        }

        // ----------------------------------------------------------------
        // UPI
        // ----------------------------------------------------------------

        /// <summary>Build a upi://pay deep link. The customer still approves
        /// in their own UPI app; this never touches money or credentials.
        /// Parameter order: pa, pn, [am, cu=INR], [tn]. Values are
        /// form-encoded: space = '+', unreserved A-Za-z0-9_.-~ and '*'
        /// left as-is, everything else %XX uppercase hex UTF-8.
        /// Amount (when given) must be &gt; 0 with at most 2 decimal
        /// places and is formatted with 2dp.</summary>
        public static string UpiLink(string vpa, string payeeName,
            decimal? amount = null, string note = "")
        {
            string id = (vpa ?? "").Trim();
            if (!IsValidVpa(id))
                throw new ArgumentException("invalid UPI id (VPA): '" + vpa + "'", nameof(vpa));

            string name = (payeeName ?? "").Trim();
            if (name.Length == 0)
                throw new ArgumentException("payee_name must not be empty", nameof(payeeName));

            var sb = new StringBuilder("upi://pay?");
            sb.Append("pa=").Append(PercentEncode(id, keepSlash: false, spaceAsPlus: true));
            sb.Append("&pn=").Append(PercentEncode(name, keepSlash: false, spaceAsPlus: true));
            if (amount.HasValue)
            {
                decimal value = amount.Value;
                if (value <= 0m)
                    throw new ArgumentException("amount must be greater than zero", nameof(amount));
                if (value != Math.Round(value, 2))
                    throw new ArgumentException(
                        "amount can have at most two decimal places", nameof(amount));
                sb.Append("&am=").Append(value.ToString("0.00", CultureInfo.InvariantCulture));
                sb.Append("&cu=INR");
            }
            string trimmedNote = (note ?? "").Trim();
            if (trimmedNote.Length > 0)
                sb.Append("&tn=").Append(PercentEncode(trimmedNote, keepSlash: false, spaceAsPlus: true));
            return sb.ToString();
        }

        // Same rule as the Python core:
        // ^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$
        private static bool IsValidVpa(string vpa)
        {
            int at = vpa.IndexOf('@');
            if (at < 2 || at != vpa.LastIndexOf('@'))
                return false;
            string local = vpa.Substring(0, at);
            string domain = vpa.Substring(at + 1);
            if (domain.Length < 2)
                return false;
            if (!IsAsciiAlphaNumeric(local[0]))
                return false;
            foreach (char c in local)
            {
                if (!IsAsciiAlphaNumeric(c) && c != '.' && c != '_' && c != '-')
                    return false;
            }
            if (!IsAsciiLetter(domain[0]))
                return false;
            foreach (char c in domain)
            {
                if (!IsAsciiAlphaNumeric(c))
                    return false;
            }
            return true;
        }

        // ----------------------------------------------------------------
        // GST
        // ----------------------------------------------------------------

        /// <summary>Split an amount into base + GST (CGST/SGST halves for
        /// intra-state), ROUND_HALF_UP to paise.
        /// Exclusive: base=round(amount), gst=round(base*rate/100),
        /// total=base+gst. Inclusive: total=round(amount),
        /// base=round(total*100/(100+rate)), gst=total-base.
        /// cgst=round_half_up(gst/2), sgst=gst-cgst.</summary>
        public static GstBreakdownResult GstBreakdown(decimal amount,
            decimal ratePercent = 18m, bool inclusive = false)
        {
            if (amount < 0m)
                throw new ArgumentException("amount must not be negative", nameof(amount));
            if (ratePercent < 0m || ratePercent > 100m)
                throw new ArgumentException(
                    "rate_percent must be between 0 and 100", nameof(ratePercent));

            decimal baseAmount, gstAmount, totalAmount;
            if (inclusive)
            {
                totalAmount = RoundPaise(amount);
                baseAmount = RoundPaise(totalAmount * 100m / (100m + ratePercent));
                gstAmount = totalAmount - baseAmount;
            }
            else
            {
                baseAmount = RoundPaise(amount);
                gstAmount = RoundPaise(baseAmount * ratePercent / 100m);
                totalAmount = baseAmount + gstAmount;
            }

            decimal cgst = RoundPaise(gstAmount / 2m);
            decimal sgst = gstAmount - cgst; // halves always add back up
            return new GstBreakdownResult(baseAmount, gstAmount, totalAmount,
                ratePercent, cgst, sgst);
        }

        private static decimal RoundPaise(decimal value)
        {
            // Non-negative inputs only (validated above), so AwayFromZero
            // is identical to Python Decimal ROUND_HALF_UP.
            return Math.Round(value, 2, MidpointRounding.AwayFromZero);
        }

        // ----------------------------------------------------------------
        // Slugify
        // ----------------------------------------------------------------

        /// <summary>Turn a page/product title into a clean lowercase URL
        /// slug: Unicode NFKD, drop non-ASCII, lowercase, replace each run
        /// of non [a-z0-9] with one '-', trim '-'. Empty result throws.
        /// (.NET calls NFKD <see cref="NormalizationForm.FormKD"/> — the
        /// compatibility decomposition; plain FormD would miss ligatures
        /// and similar compatibility characters that NFKD folds.)</summary>
        public static string Slugify(string text)
        {
            if (text == null)
                throw new ArgumentNullException(nameof(text));

            string decomposed = text.Normalize(NormalizationForm.FormKD);
            var ascii = new StringBuilder(decomposed.Length);
            foreach (char c in decomposed)
            {
                if (c < 128)
                    ascii.Append(char.ToLowerInvariant(c));
                // Non-ASCII (combining marks, other scripts, symbols) is
                // dropped, exactly as the fixtures contract specifies.
            }

            var slug = new StringBuilder(ascii.Length);
            bool lastWasHyphen = true; // also trims a leading '-'
            foreach (char c in ascii.ToString())
            {
                bool keep = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
                if (keep)
                {
                    slug.Append(c);
                    lastWasHyphen = false;
                }
                else if (!lastWasHyphen)
                {
                    slug.Append('-');
                    lastWasHyphen = true;
                }
            }
            // Trim a trailing '-'.
            while (slug.Length > 0 && slug[slug.Length - 1] == '-')
                slug.Length--;

            if (slug.Length == 0)
                throw new ArgumentException(
                    "cannot make a slug from '" + text + "'", nameof(text));
            return slug.ToString();
        }

        // ----------------------------------------------------------------
        // Tone check (Manush Engine subset: exact score + grade)
        // ----------------------------------------------------------------

        private static readonly string[] PressureWords =
        {
            "hurry", "last chance", "only today", "offer ends", "buy now",
            "limited offer", "act fast", "jaldi", "taratari",
            "ajkei", "shesh sujog", "miss korben na", "ekhuni kinun",
        };

        private static readonly string[] ShameWords =
        {
            "shame", "lojja", "chor", "fraud", "police", "court",
            "threat", "baje lok",
        };

        private static readonly string[] Greetings =
        {
            "namaskar", "namaste", "hello", "hi", "assalamu", "salaam",
            "good morning", "good evening", "dhonnobad", "thank",
        };

        /// <summary>Check a customer message for pressure, shouting and
        /// missing respect. Score starts at 100: caps &gt;40% of letters
        /// and &gt;12 letters -25; '!' count &gt;2 -15; each pressure word
        /// present (substring, lowercase) -12 capped at -30; any shame
        /// word -40; no greeting word -10; length &gt;600 chars -10;
        /// floor 0. Grade: &gt;=80 warm, &gt;=55 okay, &gt;=30 pushy,
        /// else harmful.</summary>
        public static ToneReport ToneCheck(string message)
        {
            string text = (message ?? "").Trim();
            if (text.Length == 0)
                throw new ArgumentException("message must not be empty", nameof(message));

            string low = text.ToLowerInvariant();
            int score = 100;
            var warnings = new List<string>();
            var suggestions = new List<string>();

            int letters = 0;
            int caps = 0;
            int runeCount = 0;
            foreach (Rune rune in text.EnumerateRunes())
            {
                runeCount++;
                if (Rune.IsLetter(rune))
                {
                    letters++;
                    if (Rune.IsUpper(rune))
                        caps++;
                }
            }
            if (letters > 12 && caps * 1.0 / letters > 0.4)
            {
                score -= 25;
                warnings.Add("Mostly CAPITAL letters — reads as shouting.");
                suggestions.Add("Write normally; use one short headline if needed.");
            }

            int bangs = 0;
            foreach (char c in text)
            {
                if (c == '!')
                    bangs++;
            }
            if (bangs > 2)
            {
                score -= 15;
                warnings.Add("Too many exclamation marks — reads as pressure.");
                suggestions.Add("One '!' is enough for a friendly message.");
            }

            var pressure = new List<string>();
            foreach (string word in PressureWords)
            {
                if (low.Contains(word))
                    pressure.Add(word);
            }
            if (pressure.Count > 0)
            {
                score -= Math.Min(30, 12 * pressure.Count);
                warnings.Add("Pressure words found: " + string.Join(", ", pressure) + ".");
                suggestions.Add("Replace pressure with a real reason + a real date, or drop it.");
            }

            var shame = new List<string>();
            foreach (string word in ShameWords)
            {
                if (low.Contains(word))
                    shame.Add(word);
            }
            if (shame.Count > 0)
            {
                score -= 40;
                warnings.Add("Shaming/threatening words found: " + string.Join(", ", shame) + ".");
                suggestions.Add("Never shame a customer; reputation travels faster than ads.");
            }

            bool hasGreeting = false;
            foreach (string greeting in Greetings)
            {
                if (low.Contains(greeting))
                {
                    hasGreeting = true;
                    break;
                }
            }
            if (!hasGreeting)
            {
                score -= 10;
                warnings.Add("No greeting or thanks.");
                suggestions.Add("Start with Namaskar/Hello and end with Dhonnobad/Thank you.");
            }

            if (runeCount > 600)
            {
                score -= 10;
                warnings.Add("Very long message; most people will not finish it.");
                suggestions.Add("Keep the first message short: need, price, next step.");
            }

            if (!text.Contains("₹") && !low.Contains("rs") && !low.Contains("taka")
                && !low.Contains("price") && !low.Contains("dam"))
            {
                suggestions.Add("If this is an offer, add a clear starting price.");
            }

            if (score < 0)
                score = 0;
            string grade = score >= 80 ? "warm"
                : score >= 55 ? "okay"
                : score >= 30 ? "pushy"
                : "harmful";
            return new ToneReport(score, grade, warnings, suggestions);
        }

        // ----------------------------------------------------------------
        // Percent-encoding (byte-wise over UTF-8, uppercase hex)
        // ----------------------------------------------------------------

        // WhatsApp mode: unreserved A-Za-z0-9_.-~ plus '/', space %20.
        // UPI form mode:  unreserved A-Za-z0-9_.-~ '*' encoded %2A, space '+'.
        private static string PercentEncode(string value, bool keepSlash, bool spaceAsPlus)
        {
            byte[] bytes = Encoding.UTF8.GetBytes(value);
            var sb = new StringBuilder(bytes.Length);
            foreach (byte b in bytes)
            {
                char c = (char)b;
                bool unreserved =
                    (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
                    (c >= '0' && c <= '9') ||
                    c == '_' || c == '.' || c == '-' || c == '~' ||
                    (keepSlash && c == '/');
                if (b < 128 && unreserved)
                {
                    sb.Append(c);
                }
                else if (spaceAsPlus && b == (byte)' ')
                {
                    sb.Append('+');
                }
                else
                {
                    sb.Append('%');
                    sb.Append(b.ToString("X2", CultureInfo.InvariantCulture));
                }
            }
            return sb.ToString();
        }

        private static bool IsAsciiLetter(char c)
        {
            return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
        }

        private static bool IsAsciiAlphaNumeric(char c)
        {
            return IsAsciiLetter(c) || (c >= '0' && c <= '9');
        }
    }
}
