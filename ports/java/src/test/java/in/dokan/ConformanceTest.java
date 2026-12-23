package in.dokan;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Plain main-based conformance harness — no JUnit, no external
 * dependencies (none are available offline). It reads the shared
 * {@code conformance/fixtures.json} with the minimal hand-written
 * JSON parser at the bottom of this file and checks every case
 * exactly, including error cases.
 *
 * <p>Usage (from {@code ports/java}):
 * {@code java -cp out in.dokan.ConformanceTest ../../conformance/fixtures.json}
 * With no argument it defaults to that same relative path. Exit code
 * is 0 only if every case passes, 1 otherwise.
 */
public final class ConformanceTest {

    private static int passed;
    private static int failed;

    private ConformanceTest() {
    }

    public static void main(String[] args) throws IOException {
        Path fixturesPath = args.length > 0
                ? Path.of(args[0])
                : Path.of("../../conformance/fixtures.json");
        String json = Files.readString(fixturesPath, StandardCharsets.UTF_8);
        Map<String, Object> root = asMap(new JsonParser(json).parse());

        for (Object raw : asList(root.get("normalize_phone"))) {
            Map<String, Object> c = asMap(raw);
            String input = asString(c.get("input"));
            if (isError(c)) {
                expectError("normalizePhone(" + input + ")",
                        () -> Dokan.normalizePhone(input));
            } else {
                check("normalizePhone(" + input + ")",
                        asString(c.get("output")), Dokan.normalizePhone(input));
            }
        }

        for (Object raw : asList(root.get("whatsapp_link"))) {
            Map<String, Object> c = asMap(raw);
            String phone = asString(c.get("phone"));
            String message = asString(c.get("message"));
            if (isError(c)) {
                expectError("whatsappLink(" + phone + ")",
                        () -> Dokan.whatsappLink(phone, message));
            } else {
                check("whatsappLink(" + phone + ", " + message + ")",
                        asString(c.get("output")),
                        Dokan.whatsappLink(phone, message));
            }
        }

        for (Object raw : asList(root.get("upi_link"))) {
            Map<String, Object> c = asMap(raw);
            String vpa = asString(c.get("vpa"));
            String payee = asString(c.get("payee_name"));
            String amount = asString(c.get("amount")); // may be null
            String note = asString(c.get("note"));
            if (isError(c)) {
                expectError("upiLink(" + vpa + ", " + amount + ")",
                        () -> Dokan.upiLink(vpa, payee, amount, note));
            } else {
                check("upiLink(" + vpa + ", " + amount + ")",
                        asString(c.get("output")),
                        Dokan.upiLink(vpa, payee, amount, note));
            }
        }

        for (Object raw : asList(root.get("gst_breakdown"))) {
            Map<String, Object> c = asMap(raw);
            String amount = asString(c.get("amount"));
            String rate = asString(c.get("rate_percent"));
            boolean inclusive = Boolean.TRUE.equals(c.get("inclusive"));
            Map<String, Object> expected = asMap(c.get("output"));
            Dokan.GstBreakdown actual = Dokan.gstBreakdown(amount, rate, inclusive);
            String label = "gstBreakdown(" + amount + ", " + rate
                    + ", inclusive=" + inclusive + ")";
            check(label + ".base_amount",
                    asString(expected.get("base_amount")), actual.baseAmount());
            check(label + ".gst_amount",
                    asString(expected.get("gst_amount")), actual.gstAmount());
            check(label + ".total_amount",
                    asString(expected.get("total_amount")), actual.totalAmount());
            check(label + ".cgst",
                    asString(expected.get("cgst")), actual.cgst());
            check(label + ".sgst",
                    asString(expected.get("sgst")), actual.sgst());
        }

        for (Object raw : asList(root.get("slugify"))) {
            Map<String, Object> c = asMap(raw);
            String input = asString(c.get("input"));
            if (isError(c)) {
                expectError("slugify(" + input + ")",
                        () -> Dokan.slugify(input));
            } else {
                check("slugify(" + input + ")",
                        asString(c.get("output")), Dokan.slugify(input));
            }
        }

        for (Object raw : asList(root.get("tone_check"))) {
            Map<String, Object> c = asMap(raw);
            String message = asString(c.get("message"));
            Dokan.ToneReport actual = Dokan.toneCheck(message);
            check("toneCheck(" + message + ").score",
                    Integer.toString(asInt(c.get("score"))),
                    Integer.toString(actual.score()));
            check("toneCheck(" + message + ").grade",
                    asString(c.get("grade")), actual.grade());
        }

        System.out.println("conformance: " + passed + " passed, "
                + failed + " failed");
        if (failed > 0) {
            System.exit(1);
        }
    }

    // ------------------------------------------------------------------
    // Assertion helpers
    // ------------------------------------------------------------------

    private static void check(String label, String expected, String actual) {
        if (expected == null ? actual == null : expected.equals(actual)) {
            passed++;
        } else {
            failed++;
            System.out.println("FAIL " + label
                    + "\n  expected: " + expected
                    + "\n  actual:   " + actual);
        }
    }

    private static void expectError(String label, Runnable action) {
        try {
            action.run();
            failed++;
            System.out.println("FAIL " + label
                    + "\n  expected: error\n  actual:   no error");
        } catch (IllegalArgumentException expected) {
            passed++;
        }
    }

    private static boolean isError(Map<String, Object> testCase) {
        return Boolean.TRUE.equals(testCase.get("error"));
    }

    // ------------------------------------------------------------------
    // Typed accessors over the parser's Object tree
    // ------------------------------------------------------------------

    @SuppressWarnings("unchecked")
    private static Map<String, Object> asMap(Object value) {
        return (Map<String, Object>) value;
    }

    @SuppressWarnings("unchecked")
    private static List<Object> asList(Object value) {
        return (List<Object>) value;
    }

    private static String asString(Object value) {
        return value == null ? null : (String) value;
    }

    private static int asInt(Object value) {
        return Integer.parseInt(((JsonNumber) value).raw());
    }

    /** A JSON number kept as its raw token, distinct from a string. */
    private record JsonNumber(String raw) {
    }

    // ------------------------------------------------------------------
    // Minimal JSON parser (objects, arrays, strings, numbers,
    // true/false/null). Enough for fixtures.json; not a general
    // purpose JSON library. String escapes include \\uXXXX with
    // surrogate pairs handled naturally as UTF-16 code units.
    // ------------------------------------------------------------------

    private static final class JsonParser {
        private final String text;
        private int pos;

        JsonParser(String text) {
            this.text = text;
        }

        Object parse() {
            Object value = parseValue();
            skipWhitespace();
            if (pos != text.length()) {
                throw new IllegalArgumentException(
                        "trailing characters at " + pos);
            }
            return value;
        }

        private Object parseValue() {
            skipWhitespace();
            if (pos >= text.length()) {
                throw new IllegalArgumentException("unexpected end of JSON");
            }
            char c = text.charAt(pos);
            switch (c) {
                case '{':
                    return parseObject();
                case '[':
                    return parseArray();
                case '"':
                    return parseString();
                case 't':
                    expectLiteral("true");
                    return Boolean.TRUE;
                case 'f':
                    expectLiteral("false");
                    return Boolean.FALSE;
                case 'n':
                    expectLiteral("null");
                    return null;
                default:
                    return parseNumber();
            }
        }

        private Map<String, Object> parseObject() {
            Map<String, Object> map = new LinkedHashMap<>();
            pos++; // '{'
            skipWhitespace();
            if (peek('}')) {
                pos++;
                return map;
            }
            while (true) {
                skipWhitespace();
                String key = parseString();
                skipWhitespace();
                expect(':');
                map.put(key, parseValue());
                skipWhitespace();
                if (peek(',')) {
                    pos++;
                } else {
                    expect('}');
                    return map;
                }
            }
        }

        private List<Object> parseArray() {
            List<Object> list = new ArrayList<>();
            pos++; // '['
            skipWhitespace();
            if (peek(']')) {
                pos++;
                return list;
            }
            while (true) {
                list.add(parseValue());
                skipWhitespace();
                if (peek(',')) {
                    pos++;
                } else {
                    expect(']');
                    return list;
                }
            }
        }

        private String parseString() {
            expect('"');
            StringBuilder out = new StringBuilder();
            while (pos < text.length()) {
                char c = text.charAt(pos++);
                if (c == '"') {
                    return out.toString();
                }
                if (c == '\\') {
                    if (pos >= text.length()) {
                        break;
                    }
                    char esc = text.charAt(pos++);
                    switch (esc) {
                        case '"':
                            out.append('"');
                            break;
                        case '\\':
                            out.append('\\');
                            break;
                        case '/':
                            out.append('/');
                            break;
                        case 'b':
                            out.append('\b');
                            break;
                        case 'f':
                            out.append('\f');
                            break;
                        case 'n':
                            out.append('\n');
                            break;
                        case 'r':
                            out.append('\r');
                            break;
                        case 't':
                            out.append('\t');
                            break;
                        case 'u':
                            out.append((char) Integer.parseInt(
                                    text.substring(pos, pos + 4), 16));
                            pos += 4;
                            break;
                        default:
                            throw new IllegalArgumentException(
                                    "bad escape \\" + esc + " at " + pos);
                    }
                } else {
                    out.append(c);
                }
            }
            throw new IllegalArgumentException("unterminated string");
        }

        private JsonNumber parseNumber() {
            int start = pos;
            while (pos < text.length()
                    && "-+0123456789.eE".indexOf(text.charAt(pos)) >= 0) {
                pos++;
            }
            if (start == pos) {
                throw new IllegalArgumentException(
                        "unexpected character at " + pos);
            }
            return new JsonNumber(text.substring(start, pos));
        }

        private void expectLiteral(String literal) {
            if (!text.startsWith(literal, pos)) {
                throw new IllegalArgumentException(
                        "expected " + literal + " at " + pos);
            }
            pos += literal.length();
        }

        private boolean peek(char c) {
            return pos < text.length() && text.charAt(pos) == c;
        }

        private void expect(char c) {
            if (!peek(c)) {
                throw new IllegalArgumentException(
                        "expected '" + c + "' at " + pos);
            }
            pos++;
        }

        private void skipWhitespace() {
            while (pos < text.length()) {
                char c = text.charAt(pos);
                if (c == ' ' || c == '\t' || c == '\n' || c == '\r') {
                    pos++;
                } else {
                    return;
                }
            }
        }
    }
}
