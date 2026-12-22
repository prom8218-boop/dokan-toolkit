<?php

declare(strict_types=1);

namespace DokanToolkit;

use InvalidArgumentException;

/**
 * dokan-toolkit — PHP port (STAGED, not yet verified: see ../README.md).
 *
 * Offline ethical helpers for Indian small businesses. Link builders
 * only: this library never sends a message and never touches money.
 * The customer taps the link and approves in their own app.
 *
 * Behaviour is defined by ../../conformance/fixtures.json, generated
 * from the Python core. Money is integer paise throughout — no float
 * ever decides a paise result.
 *
 * Requires PHP 8.1+. Standard library only, no Composer packages.
 * PCRE (preg_*) is used; mbstring is used only if present.
 */
final class Dokan
{
    /** @var list<string> */
    private const PRESSURE_WORDS = [
        'hurry', 'last chance', 'only today', 'offer ends', 'buy now',
        'limited offer', 'act fast', 'jaldi', 'taratari',
        'ajkei', 'shesh sujog', 'miss korben na', 'ekhuni kinun',
    ];

    /** @var list<string> */
    private const GREETINGS = [
        'namaskar', 'namaste', 'hello', 'hi', 'assalamu', 'salaam',
        'good morning', 'good evening', 'dhonnobad', 'thank',
    ];

    /** @var list<string> */
    private const SHAME_WORDS = [
        'shame', 'lojja', 'chor', 'fraud', 'police', 'court',
        'threat', 'baje lok',
    ];

    private const VPA_PATTERN = '/\A[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}\z/';

    /**
     * Return a 10-digit Indian mobile number, or throw.
     *
     * Accepts "98765 43210", "+91-98765-43210", "09876543210",
     * "919876543210". Must end up 10 digits starting 6/7/8/9.
     */
    public static function normalizePhone(string $phone): string
    {
        if (trim($phone) === '') {
            throw new InvalidArgumentException('phone must be a non-empty string');
        }
        $digits = preg_replace('/\D+/', '', $phone) ?? '';
        if (strlen($digits) === 12 && str_starts_with($digits, '91')) {
            $digits = substr($digits, 2);
        } elseif (strlen($digits) === 11 && str_starts_with($digits, '0')) {
            $digits = substr($digits, 1);
        }
        if (strlen($digits) !== 10) {
            throw new InvalidArgumentException(
                "expected a 10-digit Indian mobile number, got '{$phone}'"
            );
        }
        if (!str_contains('6789', $digits[0])) {
            throw new InvalidArgumentException(
                'Indian mobile numbers start with 6, 7, 8 or 9'
            );
        }
        return $digits;
    }

    /**
     * Build a https://wa.me/91... link with optional prefilled text.
     *
     * Encoding matches Python urllib.parse.quote with its default
     * safe='/': unreserved A-Za-z0-9_.-~ and '/' stay as-is, space is
     * %20 (never +), everything else is %XX uppercase hex of UTF-8.
     */
    public static function whatsappLink(string $phone, string $message = ''): string
    {
        $link = 'https://wa.me/91' . self::normalizePhone($phone);
        $message = trim($message);
        if ($message !== '') {
            $link .= '?text=' . self::percentEncode($message, keepSlash: true, spaceAsPlus: false);
        }
        return $link;
    }

    /**
     * Build a UPI deep link (upi://pay). The customer approves the
     * payment in their own UPI app; this never touches money.
     *
     * Parameter order: pa, pn, then am + cu=INR if an amount is
     * given, then tn if a note is given. Values are form-encoded
     * (Python urlencode/quote_plus): space is +, unreserved
     * A-Za-z0-9_.-~ '*' encoded %2A, the rest is %XX uppercase
     * hex of UTF-8. Amount must be > 0 with at most 2 decimal
     * places and is formatted to 2dp from integer paise.
     */
    public static function upiLink(
        string $vpa,
        string $payeeName,
        string|int|null $amount = null,
        string $note = ''
    ): string {
        $vpa = trim($vpa);
        if (preg_match(self::VPA_PATTERN, $vpa) !== 1) {
            throw new InvalidArgumentException("invalid UPI id (VPA): '{$vpa}'");
        }
        $payeeName = trim($payeeName);
        if ($payeeName === '') {
            throw new InvalidArgumentException('payee_name must not be empty');
        }

        $params = [
            'pa=' . self::percentEncode($vpa, keepSlash: false, spaceAsPlus: true),
            'pn=' . self::percentEncode($payeeName, keepSlash: false, spaceAsPlus: true),
        ];
        if ($amount !== null) {
            $params[] = 'am=' . self::formatPaise(self::amountToPaiseExact($amount));
            $params[] = 'cu=INR';
        }
        $note = trim($note);
        if ($note !== '') {
            $params[] = 'tn=' . self::percentEncode($note, keepSlash: false, spaceAsPlus: true);
        }
        return 'upi://pay?' . implode('&', $params);
    }

    /**
     * Split an amount into base + GST (CGST/SGST halves, intra-state).
     *
     * Integer paise with ROUND_HALF_UP, mirroring the Python Decimal
     * core: exclusive base=round(amount), gst=round(base*rate/100),
     * total=base+gst; inclusive total=round(amount),
     * base=round(total*100/(100+rate)), gst=total-base;
     * cgst=round_half_up(gst/2), sgst=gst-cgst.
     *
     * @return array{base_amount: string, gst_amount: string,
     *               total_amount: string, rate_percent: string,
     *               cgst: string, sgst: string} 2dp strings
     */
    public static function gstBreakdown(
        string|int $amount,
        string|int $ratePercent = 18,
        bool $inclusive = false
    ): array {
        [$amountScaled, $amountScale] = self::parseDecimal($amount, 'amount');
        [$rateScaled, $rateScale] = self::parseDecimal($ratePercent, 'rate_percent');
        if ($amountScaled < 0) {
            throw new InvalidArgumentException('amount must not be negative');
        }
        if ($rateScaled < 0 || $rateScaled > 100 * self::pow10($rateScale)) {
            throw new InvalidArgumentException('rate_percent must be between 0 and 100');
        }

        // Amount in paise, ROUND_HALF_UP from the exact decimal.
        $amountPaise = self::roundHalfUpDiv($amountScaled * 100, self::pow10($amountScale));

        if ($inclusive) {
            $totalPaise = $amountPaise;
            // base = total * 100 / (100 + rate), rate = rateScaled / 10^rateScale
            $basePaise = self::roundHalfUpDiv(
                $totalPaise * 100 * self::pow10($rateScale),
                100 * self::pow10($rateScale) + $rateScaled
            );
            $gstPaise = $totalPaise - $basePaise;
        } else {
            $basePaise = $amountPaise;
            // gst = base * rate / 100
            $gstPaise = self::roundHalfUpDiv(
                $basePaise * $rateScaled,
                100 * self::pow10($rateScale)
            );
            $totalPaise = $basePaise + $gstPaise;
        }

        $cgstPaise = self::roundHalfUpDiv($gstPaise, 2);
        $sgstPaise = $gstPaise - $cgstPaise;

        return [
            'base_amount' => self::formatPaise($basePaise),
            'gst_amount' => self::formatPaise($gstPaise),
            'total_amount' => self::formatPaise($totalPaise),
            'rate_percent' => self::formatDecimal($rateScaled, $rateScale),
            'cgst' => self::formatPaise($cgstPaise),
            'sgst' => self::formatPaise($sgstPaise),
        ];
    }

    /**
     * Turn a page/product title into a clean lowercase URL slug.
     *
     * The Python core uses Unicode NFKD + drop non-ASCII. PHP has no
     * guaranteed transliterator/iconv, so this port folds Latin-1 and
     * common Latin Extended-A accented letters to their ASCII base
     * with a manual map (only letters that actually decompose under
     * NFKD, e.g. é->e, ü->u, ñ->n; ß, æ, ø, đ, ł are dropped, as in
     * Python), then drops every remaining non-ASCII byte. Combining
     * marks are dropped too, so decomposed input folds correctly.
     * Limitation: scripts beyond Latin (Bengali, Devanagari, CJK…)
     * and compatibility characters (fullwidth, ligatures) are
     * dropped rather than folded — a title with no Latin letters or
     * digits raises, exactly like the Python core.
     */
    public static function slugify(string $text): string
    {
        $folded = strtr($text, self::accentFoldMap());
        $ascii = preg_replace('/[^\x00-\x7F]/', '', $folded) ?? '';
        $slug = preg_replace('/[^a-z0-9]+/', '-', strtolower($ascii)) ?? '';
        $slug = trim($slug, '-');
        if ($slug === '') {
            throw new InvalidArgumentException("cannot make a slug from '{$text}'");
        }
        return $slug;
    }

    /**
     * Check a customer message for pressure, shouting and missing
     * respect. Score starts at 100; grade warm/okay/pushy/harmful.
     * Score and grade match the Python core exactly; warning wording
     * may be localised.
     *
     * @return array{score: int, grade: string,
     *               warnings: list<string>, suggestions: list<string>}
     */
    public static function toneCheck(string $message): array
    {
        $text = trim($message);
        if ($text === '') {
            throw new InvalidArgumentException('message must not be empty');
        }
        $low = function_exists('mb_strtolower')
            ? mb_strtolower($text, 'UTF-8')
            : strtolower($text);

        $score = 100;
        $warnings = [];
        $suggestions = [];

        $letters = self::countPattern('/\p{L}/u', $text, '/[A-Za-z]/');
        $caps = self::countPattern('/\p{Lu}/u', $text, '/[A-Z]/');
        if ($letters > 12 && $caps / $letters > 0.4) {
            $score -= 25;
            $warnings[] = 'Mostly CAPITAL letters — reads as shouting.';
            $suggestions[] = 'Write normally; use one short headline if needed.';
        }
        if (substr_count($text, '!') > 2) {
            $score -= 15;
            $warnings[] = 'Too many exclamation marks — reads as pressure.';
            $suggestions[] = "One '!' is enough for a friendly message.";
        }
        $pressure = self::wordsPresent(self::PRESSURE_WORDS, $low);
        if ($pressure !== []) {
            $score -= min(30, 12 * count($pressure));
            $warnings[] = 'Pressure words found: ' . implode(', ', $pressure) . '.';
            $suggestions[] = 'Replace pressure with a real reason + a real date, or drop it.';
        }
        $shame = self::wordsPresent(self::SHAME_WORDS, $low);
        if ($shame !== []) {
            $score -= 40;
            $warnings[] = 'Shaming/threatening words found: ' . implode(', ', $shame) . '.';
            $suggestions[] = 'Never shame a customer; reputation travels faster than ads.';
        }
        if (self::wordsPresent(self::GREETINGS, $low) === []) {
            $score -= 10;
            $warnings[] = 'No greeting or thanks.';
            $suggestions[] = 'Start with Namaskar/Hello and end with Dhonnobad/Thank you.';
        }
        if (self::charLength($text) > 600) {
            $score -= 10;
            $warnings[] = 'Very long message; most people will not finish it.';
            $suggestions[] = 'Keep the first message short: need, price, next step.';
        }
        if (!str_contains($text, '₹')
            && !str_contains($low, 'rs')
            && !str_contains($low, 'taka')
            && !str_contains($low, 'price')
            && !str_contains($low, 'dam')) {
            $suggestions[] = 'If this is an offer, add a clear starting price.';
        }

        $score = max(0, $score);
        $grade = $score >= 80 ? 'warm'
            : ($score >= 55 ? 'okay'
            : ($score >= 30 ? 'pushy' : 'harmful'));

        return [
            'score' => $score,
            'grade' => $grade,
            'warnings' => $warnings,
            'suggestions' => $suggestions,
        ];
    }

    // ------------------------------------------------------------------
    // Internals
    // ------------------------------------------------------------------

    /**
     * Percent-encode UTF-8 bytes. Unreserved A-Za-z0-9_.-~ always
     * stay; '/' stays only when $keepSlash (WhatsApp), '*' encoded
     * only in form mode (UPI); space is %20 or '+' per $spaceAsPlus.
     */
    private static function percentEncode(string $value, bool $keepSlash, bool $spaceAsPlus): string
    {
        $out = '';
        $length = strlen($value);
        for ($i = 0; $i < $length; $i++) {
            $byte = ord($value[$i]);
            $unreserved = ($byte >= 0x41 && $byte <= 0x5A)   // A-Z
                || ($byte >= 0x61 && $byte <= 0x7A)          // a-z
                || ($byte >= 0x30 && $byte <= 0x39)          // 0-9
                || $byte === 0x5F                            // _
                || $byte === 0x2E                            // .
                || $byte === 0x2D                            // -
                || $byte === 0x7E;                           // ~
            if ($unreserved
                || ($keepSlash && $byte === 0x2F)            // /
                ) {       // *
                $out .= $value[$i];
            } elseif ($spaceAsPlus && $byte === 0x20) {
                $out .= '+';
            } else {
                $out .= sprintf('%%%02X', $byte);
            }
        }
        return $out;
    }

    /**
     * Parse a plain decimal string/int into [scaled int, scale],
     * e.g. "10.5" -> [105, 1], "-3" -> [-3, 0]. No floats involved.
     *
     * @return array{0: int, 1: int}
     */
    private static function parseDecimal(string|int $value, string $field): array
    {
        $text = trim((string) $value);
        if (preg_match('/\A[+-]?(?:\d+(?:\.\d*)?|\.\d+)\z/', $text) !== 1) {
            throw new InvalidArgumentException("{$field} must be a number, got '{$text}'");
        }
        $negative = str_starts_with($text, '-');
        $text = ltrim($text, '+-');
        $dot = strpos($text, '.');
        if ($dot === false) {
            $intPart = $text;
            $fracPart = '';
        } else {
            $intPart = substr($text, 0, $dot);
            $fracPart = substr($text, $dot + 1);
        }
        if (strlen($fracPart) > 9 || strlen(ltrim($intPart, '0')) > 15) {
            throw new InvalidArgumentException("{$field} is too large: '{$text}'");
        }
        $scaled = (int) ($intPart === '' ? '0' : $intPart) * self::pow10(strlen($fracPart))
            + (int) ($fracPart === '' ? '0' : $fracPart);
        return [$negative ? -$scaled : $scaled, strlen($fracPart)];
    }

    /** UPI amount: > 0, at most 2 decimal places, as integer paise. */
    private static function amountToPaiseExact(string|int $amount): int
    {
        [$scaled, $scale] = self::parseDecimal($amount, 'amount');
        if ($scaled <= 0) {
            throw new InvalidArgumentException('amount must be greater than zero');
        }
        $numerator = $scaled * 100;
        $denominator = self::pow10($scale);
        if ($numerator % $denominator !== 0) {
            throw new InvalidArgumentException('amount can have at most two decimal places');
        }
        return intdiv($numerator, $denominator);
    }

    /** ROUND_HALF_UP division for non-negative $numerator. */
    private static function roundHalfUpDiv(int $numerator, int $denominator): int
    {
        $quotient = intdiv($numerator, $denominator);
        if (2 * ($numerator % $denominator) >= $denominator) {
            $quotient++;
        }
        return $quotient;
    }

    private static function pow10(int $exponent): int
    {
        $result = 1;
        for ($i = 0; $i < $exponent; $i++) {
            $result *= 10;
        }
        return $result;
    }

    private static function formatPaise(int $paise): string
    {
        return sprintf('%d.%02d', intdiv($paise, 100), $paise % 100);
    }

    /** Plain decimal string for a scaled int, trailing zeros trimmed. */
    private static function formatDecimal(int $scaled, int $scale): string
    {
        if ($scale === 0) {
            return (string) $scaled;
        }
        $digits = str_pad((string) abs($scaled), $scale + 1, '0', STR_PAD_LEFT);
        $intPart = substr($digits, 0, -$scale);
        $fracPart = rtrim(substr($digits, -$scale), '0');
        $sign = $scaled < 0 ? '-' : '';
        return $fracPart === '' ? $sign . $intPart : "{$sign}{$intPart}.{$fracPart}";
    }

    /**
     * @param list<string> $words
     * @return list<string> words present as substrings of $low
     */
    private static function wordsPresent(array $words, string $low): array
    {
        $found = [];
        foreach ($words as $word) {
            if (str_contains($low, $word)) {
                $found[] = $word;
            }
        }
        return $found;
    }

    /** Count Unicode-pattern matches, ASCII fallback on invalid UTF-8. */
    private static function countPattern(string $unicode, string $text, string $ascii): int
    {
        $count = preg_match_all($unicode, $text);
        if ($count === false) {
            $count = preg_match_all($ascii, $text);
        }
        return $count === false ? 0 : $count;
    }

    /** Character (code point) length, byte length on invalid UTF-8. */
    private static function charLength(string $text): int
    {
        $count = preg_match_all('/./us', $text);
        return $count === false ? strlen($text) : $count;
    }

    /**
     * Latin-1 / Latin Extended-A accent fold for slugify. Only
     * letters with an NFKD decomposition to an ASCII base are mapped
     * (matching the Python core); the rest are dropped later.
     *
     * @return array<string, string>
     */
    private static function accentFoldMap(): array
    {
        /** @var array<string, string>|null $map */
        static $map = null;
        if ($map !== null) {
            return $map;
        }
        $groups = [
            'a' => 'ÀÁÂÃÄÅĀĂĄǍȀȂẠẢẤẦẨẪẬẮẰẲẴẶª'
                 . 'àáâãäåāăąǎȁȃạảấầẩẫậắằẳẵặ',
            'c' => 'ÇĆĈĊČçćĉċč',
            'd' => 'Ďď',
            'e' => 'ÈÉÊËĒĔĖĘĚȄȆẸẺẼẾỀỂỄỆ'
                 . 'èéêëēĕėęěȅȇẹẻẽếềểễệ',
            'g' => 'ĜĞĠĢĝğġģ',
            'h' => 'ĤȞḤĥȟḥ',
            'i' => 'ÌÍÎÏĨĪĬĮİȈȊỊỈ'
                 . 'ìíîïĩīĭįȉȋịỉ',
            'j' => 'Ĵĵ',
            'k' => 'Ķķ',
            'l' => 'ĹĻĽĿĺļľŀ',
            'n' => 'ÑŃŅŇñńņň',
            'o' => 'ÒÓÔÕÖŌŎŐƠǑȌȎỌỎỐỒỔỖỘỚỜỞỠỢº'
                 . 'òóôõöōŏőơǒȍȏọỏốồổỗộớờởỡợ',
            'r' => 'ŔŖŘȐȒŕŗřȑȓ',
            's' => 'ŚŜŞŠȘṢśŝşšșṣſ',
            't' => 'ŢŤȚṬţťțṭ',
            'u' => 'ÙÚÛÜŨŪŬŮŰŲƯǓȔȖỤỦỨỪỬỮỰ'
                 . 'ùúûüũūŭůűųưǔȕȗụủứừửữự',
            'w' => 'Ŵŵ',
            'y' => 'ÝŶŸỲỴỶỸýÿŷỳỵỷỹ',
            'z' => 'ŹŻŽźżž',
            '1' => '¹',
            '2' => '²',
            '3' => '³',
        ];
        $map = [];
        foreach ($groups as $ascii => $chars) {
            // Split the UTF-8 group into individual characters.
            $split = preg_split('//u', $chars, -1, PREG_SPLIT_NO_EMPTY);
            if ($split === false) {
                continue;
            }
            foreach ($split as $char) {
                $map[$char] = $ascii;
            }
        }
        return $map;
    }
}
