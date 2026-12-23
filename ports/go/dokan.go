// Package dokan is the Go port of dokan-toolkit: small, offline,
// ethical helpers for Indian small businesses.
//
// Everything here is a pure function. The link builders only build a
// link that a customer taps themselves — they never send a message and
// never touch money or credentials. Behaviour matches the shared
// conformance contract in ../../conformance/fixtures.json exactly,
// including the percent-encoding rules and error cases.
package dokan

import (
	"errors"
	"fmt"
	"regexp"
	"strings"
)

// NormalizePhone returns a 10-digit Indian mobile number, or an error.
//
// It accepts common ways people write a number: "98765 43210",
// "+91-98765-43210", "09876543210" and "919876543210". All non-digits
// are stripped; a 12-digit number starting with 91 drops the 91, an
// 11-digit number starting with 0 drops the 0. The result must be
// 10 digits starting with 6, 7, 8 or 9.
func NormalizePhone(phone string) (string, error) {
	if strings.TrimSpace(phone) == "" {
		return "", errors.New("phone must be a non-empty string")
	}
	var b strings.Builder
	for _, r := range phone {
		if r >= '0' && r <= '9' {
			b.WriteRune(r)
		}
	}
	digits := b.String()
	switch {
	case len(digits) == 12 && strings.HasPrefix(digits, "91"):
		digits = digits[2:]
	case len(digits) == 11 && strings.HasPrefix(digits, "0"):
		digits = digits[1:]
	}
	if len(digits) != 10 {
		return "", fmt.Errorf("expected a 10-digit Indian mobile number, got %q", phone)
	}
	if !strings.ContainsRune("6789", rune(digits[0])) {
		return "", errors.New("Indian mobile numbers start with 6, 7, 8 or 9")
	}
	return digits, nil
}

// WhatsAppLink builds a https://wa.me/91... click-to-chat link with an
// optional prefilled message. The message is trimmed; if non-empty it
// is appended as ?text= with UTF-8 percent-encoding where the
// unreserved characters A-Za-z0-9_.-~ and '/' are left as-is and a
// space becomes %20 (never '+'). This only builds a link — it never
// sends anything.
func WhatsAppLink(phone, message string) (string, error) {
	number, err := NormalizePhone(phone)
	if err != nil {
		return "", err
	}
	link := "https://wa.me/91" + number
	if message = strings.TrimSpace(message); message != "" {
		link += "?text=" + quoteWhatsApp(message)
	}
	return link, nil
}

// quoteWhatsApp percent-encodes s byte-wise over its UTF-8 encoding,
// keeping A-Za-z0-9_.-~ and '/' as-is (Python urllib.parse.quote
// default) and encoding a space as %20.
func quoteWhatsApp(s string) string {
	return percentEncode(s, func(c byte) bool { return c == '/' }, false)
}

// quoteUPI form-encodes s byte-wise over its UTF-8 encoding, keeping
// A-Za-z0-9_.-~ ('*' encoded %2A) and encoding a space as '+'.
func quoteUPI(s string) string {
	return percentEncode(s, func(c byte) bool { return false }, true) // no extra safe chars
}

func percentEncode(s string, extraSafe func(byte) bool, spaceAsPlus bool) string {
	const hex = "0123456789ABCDEF"
	var b strings.Builder
	b.Grow(len(s))
	for i := 0; i < len(s); i++ {
		c := s[i]
		switch {
		case c >= 'A' && c <= 'Z', c >= 'a' && c <= 'z', c >= '0' && c <= '9',
			c == '_' || c == '.' || c == '-' || c == '~', extraSafe(c):
			b.WriteByte(c)
		case c == ' ' && spaceAsPlus:
			b.WriteByte('+')
		default:
			b.WriteByte('%')
			b.WriteByte(hex[c>>4])
			b.WriteByte(hex[c&0x0F])
		}
	}
	return b.String()
}

// vpaPattern is the same UPI virtual payment address shape the Python
// core accepts: a local part of at least two characters, '@', then a
// handle starting with a letter.
var vpaPattern = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$`)

// UPILink builds a upi://pay deep link for a virtual payment address
// (VPA). The generated link can sit behind a button or QR code on an
// invoice or website; the customer still approves the payment in their
// own UPI app — this library never touches money or credentials.
//
// amount is a decimal string such as "499" or "10.50"; pass "" for no
// fixed amount. A given amount must be greater than zero with at most
// two decimal places, and is formatted with two decimal places.
// Parameters appear in pa, pn, am, cu, tn order, form-encoded with a
// space as '+'.
func UPILink(vpa, payeeName, amount, note string) (string, error) {
	vpa = strings.TrimSpace(vpa)
	if !vpaPattern.MatchString(vpa) {
		return "", fmt.Errorf("invalid UPI id (VPA): %q", vpa)
	}
	payeeName = strings.TrimSpace(payeeName)
	if payeeName == "" {
		return "", errors.New("payee_name must not be empty")
	}

	params := [][2]string{{"pa", vpa}, {"pn", payeeName}}
	if amount != "" {
		paise, err := parseAmountPaise(amount)
		if err != nil {
			return "", err
		}
		params = append(params, [2]string{"am", formatPaise(paise)}, [2]string{"cu", "INR"})
	}
	if note = strings.TrimSpace(note); note != "" {
		params = append(params, [2]string{"tn", note})
	}

	parts := make([]string, len(params))
	for i, p := range params {
		parts[i] = p[0] + "=" + quoteUPI(p[1])
	}
	return "upi://pay?" + strings.Join(parts, "&"), nil
}
