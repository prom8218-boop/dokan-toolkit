package dokan

import (
	"fmt"
	"strings"
	"unicode"
)

// Slugify turns a page or product title into a clean lowercase URL
// slug: ASCII-fold, lowercase, replace each run of non [a-z0-9] with
// one '-', and trim '-'. It returns an error when nothing slug-able
// remains (for example a title written only in local script).
//
// The Python core uses full Unicode NFKD normalisation. Go's standard
// library has no NFKD, and golang.org/x/text is not available offline,
// so this port folds Latin-1 and common Latin Extended-A accented
// letters manually (é -> e, ü -> u, ë -> e, æ -> ae, ß -> ss, ...)
// and drops combining marks, which covers decomposed accents too.
// Characters outside that table (other scripts, symbols, compatibility
// forms such as ①) are dropped, which can differ from NFKD; see the
// README limitation note.
func Slugify(text string) (string, error) {
	var b strings.Builder
	lastWasDash := true // also trims a leading '-'
	for _, r := range text {
		for _, lower := range strings.ToLower(string(r)) {
			folded, ok := foldRune(lower)
			if !ok {
				// Combining marks are dropped silently so a
				// decomposed accent (e + U+0301) folds like é;
				// anything else unmapped is a separator.
				if unicode.Is(unicode.Mn, lower) {
					continue
				}
				if !lastWasDash {
					b.WriteByte('-')
					lastWasDash = true
				}
				continue
			}
			b.WriteString(folded)
			lastWasDash = false
		}
	}
	slug := strings.TrimSuffix(b.String(), "-")
	if slug == "" {
		return "", fmt.Errorf("cannot make a slug from %q", text)
	}
	return slug, nil
}

// foldRune maps one already-lowercased rune to its ASCII fold. The
// second result is false for runes with no fold in the table.
func foldRune(r rune) (string, bool) {
	if r < 128 {
		if (r >= 'a' && r <= 'z') || (r >= '0' && r <= '9') {
			return string(r), true
		}
		return "", false
	}
	folded, ok := latinFold[r]
	return folded, ok
}

// latinFold covers Latin-1 Supplement and the common Latin Extended-A
// letters, plus a few ligatures and ordinal/superscript forms that
// NFKD would fold. Keys are lowercase; Slugify lowercases first.
var latinFold = map[rune]string{
	'à': "a", 'á': "a", 'â': "a", 'ã': "a", 'ä': "a", 'å': "a",
	'ā': "a", 'ă': "a", 'ą': "a", 'ǎ': "a", 'ȁ': "a", 'ȃ': "a",
	'ạ': "a", 'ả': "a", 'ấ': "a", 'ầ': "a", 'ẩ': "a", 'ẫ': "a",
	'ậ': "a", 'ắ': "a", 'ằ': "a", 'ẳ': "a", 'ẵ': "a", 'ặ': "a",
	'æ': "ae", 'ǽ': "ae",
	'ç': "c", 'ć': "c", 'ĉ': "c", 'ċ': "c", 'č': "c",
	'ď': "d", 'đ': "d", 'ð': "d",
	'è': "e", 'é': "e", 'ê': "e", 'ë': "e", 'ē': "e", 'ĕ': "e",
	'ė': "e", 'ę': "e", 'ě': "e", 'ȅ': "e", 'ȇ': "e", 'ẹ': "e",
	'ẻ': "e", 'ẽ': "e", 'ế': "e", 'ề': "e", 'ể': "e", 'ễ': "e",
	'ệ': "e",
	'ƒ': "f",
	'ĝ': "g", 'ğ': "g", 'ġ': "g", 'ģ': "g", 'ǧ': "g",
	'ĥ': "h", 'ħ': "h", 'ȟ': "h", 'ḥ': "h",
	'ì': "i", 'í': "i", 'î': "i", 'ï': "i", 'ĩ': "i", 'ī': "i",
	'ĭ': "i", 'į': "i", 'ı': "i", 'ǐ': "i", 'ȉ': "i", 'ȋ': "i",
	'ị': "i", 'ỉ': "i",
	'ĳ': "ij",
	'ĵ': "j", 'ǰ': "j",
	'ķ': "k", 'ǩ': "k",
	'ĺ': "l", 'ļ': "l", 'ľ': "l", 'ŀ': "l", 'ł': "l",
	'ñ': "n", 'ń': "n", 'ņ': "n", 'ň': "n", 'ŋ': "n", 'ǹ': "n",
	'ò': "o", 'ó': "o", 'ô': "o", 'õ': "o", 'ö': "o", 'ø': "o",
	'ō': "o", 'ŏ': "o", 'ő': "o", 'ǒ': "o", 'ȍ': "o", 'ȏ': "o",
	'ọ': "o", 'ỏ': "o", 'ố': "o", 'ồ': "o", 'ổ': "o", 'ỗ': "o",
	'ộ': "o", 'ớ': "o", 'ờ': "o", 'ở': "o", 'ỡ': "o", 'ợ': "o",
	'œ': "oe",
	'ŕ': "r", 'ŗ': "r", 'ř': "r", 'ȑ': "r", 'ȓ': "r",
	'ś': "s", 'ŝ': "s", 'ş': "s", 'š': "s", 'ș': "s",
	'ß': "ss",
	'ţ': "t", 'ť': "t", 'ŧ': "t", 'ț': "t",
	'ù': "u", 'ú': "u", 'û': "u", 'ü': "u", 'ũ': "u", 'ū': "u",
	'ŭ': "u", 'ů': "u", 'ű': "u", 'ų': "u", 'ǔ': "u", 'ȕ': "u",
	'ȗ': "u", 'ụ': "u", 'ủ': "u", 'ứ': "u", 'ừ': "u", 'ử': "u",
	'ữ': "u", 'ự': "u",
	'ý': "y", 'ÿ': "y", 'ŷ': "y", 'ỳ': "y", 'ỵ': "y", 'ỷ': "y",
	'ỹ': "y",
	'þ': "th",
	'ź': "z", 'ż': "z", 'ž': "z",
	'ª': "a", 'º': "o",
	'¹': "1", '²': "2", '³': "3",
	'ﬁ': "fi", 'ﬂ': "fl", 'ﬀ': "ff", 'ﬃ': "ffi", 'ﬄ': "ffl",
}
