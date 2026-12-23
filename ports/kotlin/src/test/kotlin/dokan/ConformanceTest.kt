package dokan

import java.io.File
import kotlin.system.exitProcess

/**
 * Plain main-based conformance harness — no JUnit, no external
 * dependencies (none are available offline). It reads the shared
 * `conformance/fixtures.json` with the minimal hand-written JSON
 * parser at the bottom of this file and checks every case exactly,
 * including error cases.
 *
 * Usage (from `ports/kotlin`):
 * `java -cp dokan.jar dokan.ConformanceTestKt ../../conformance/fixtures.json`
 * With no argument it defaults to that same relative path. Exit code
 * is 0 only if every case passes, 1 otherwise.
 */

private var passed = 0
private var failed = 0

fun main(args: Array<String>) {
    val fixturesPath = args.getOrElse(0) { "../../conformance/fixtures.json" }
    val json = File(fixturesPath).readText(Charsets.UTF_8)
    val root = asMap(JsonParser(json).parse())

    for (raw in asList(root["normalize_phone"])) {
        val c = asMap(raw)
        val input = asString(c["input"]) ?: ""
        if (isError(c)) {
            expectError("normalizePhone($input)") { Dokan.normalizePhone(input) }
        } else {
            check("normalizePhone($input)", asString(c["output"]),
                Dokan.normalizePhone(input))
        }
    }

    for (raw in asList(root["whatsapp_link"])) {
        val c = asMap(raw)
        val phone = asString(c["phone"]) ?: ""
        val message = asString(c["message"]) ?: ""
        if (isError(c)) {
            expectError("whatsappLink($phone)") {
                Dokan.whatsappLink(phone, message)
            }
        } else {
            check("whatsappLink($phone, $message)", asString(c["output"]),
                Dokan.whatsappLink(phone, message))
        }
    }

    for (raw in asList(root["upi_link"])) {
        val c = asMap(raw)
        val vpa = asString(c["vpa"]) ?: ""
        val payee = asString(c["payee_name"]) ?: ""
        val amount = asString(c["amount"]) // may be null
        val note = asString(c["note"]) ?: ""
        if (isError(c)) {
            expectError("upiLink($vpa, $amount)") {
                Dokan.upiLink(vpa, payee, amount, note)
            }
        } else {
            check("upiLink($vpa, $amount)", asString(c["output"]),
                Dokan.upiLink(vpa, payee, amount, note))
        }
    }

    for (raw in asList(root["gst_breakdown"])) {
        val c = asMap(raw)
        val amount = asString(c["amount"]) ?: ""
        val rate = asString(c["rate_percent"]) ?: ""
        val inclusive = c["inclusive"] == true
        val expected = asMap(c["output"])
        val actual = Dokan.gstBreakdown(amount, rate, inclusive)
        val label = "gstBreakdown($amount, $rate, inclusive=$inclusive)"
        check("$label.base_amount", asString(expected["base_amount"]),
            actual.baseAmount)
        check("$label.gst_amount", asString(expected["gst_amount"]),
            actual.gstAmount)
        check("$label.total_amount", asString(expected["total_amount"]),
            actual.totalAmount)
        check("$label.cgst", asString(expected["cgst"]), actual.cgst)
        check("$label.sgst", asString(expected["sgst"]), actual.sgst)
    }

    for (raw in asList(root["slugify"])) {
        val c = asMap(raw)
        val input = asString(c["input"]) ?: ""
        if (isError(c)) {
            expectError("slugify($input)") { Dokan.slugify(input) }
        } else {
            check("slugify($input)", asString(c["output"]), Dokan.slugify(input))
        }
    }

    for (raw in asList(root["tone_check"])) {
        val c = asMap(raw)
        val message = asString(c["message"]) ?: ""
        val actual = Dokan.toneCheck(message)
        check("toneCheck($message).score", asInt(c["score"]).toString(),
            actual.score.toString())
        check("toneCheck($message).grade", asString(c["grade"]), actual.grade)
    }

    println("conformance: $passed passed, $failed failed")
    if (failed > 0) exitProcess(1)
}

// ----------------------------------------------------------------------
// Assertion helpers
// ----------------------------------------------------------------------

private fun check(label: String, expected: String?, actual: String?) {
    if (expected == actual) {
        passed++
    } else {
        failed++
        println("FAIL $label\n  expected: $expected\n  actual:   $actual")
    }
}

private fun expectError(label: String, action: () -> Unit) {
    try {
        action()
        failed++
        println("FAIL $label\n  expected: error\n  actual:   no error")
    } catch (expected: IllegalArgumentException) {
        passed++
    }
}

private fun isError(testCase: Map<String, Any?>): Boolean =
    testCase["error"] == true

// ----------------------------------------------------------------------
// Typed accessors over the parser's Any? tree
// ----------------------------------------------------------------------

@Suppress("UNCHECKED_CAST")
private fun asMap(value: Any?): Map<String, Any?> =
    value as Map<String, Any?>

@Suppress("UNCHECKED_CAST")
private fun asList(value: Any?): List<Any?> = value as List<Any?>

private fun asString(value: Any?): String? = value as String?

private fun asInt(value: Any?): Int = (value as JsonNumber).raw.toInt()

/** A JSON number kept as its raw token, distinct from a string. */
private data class JsonNumber(val raw: String)

// ----------------------------------------------------------------------
// Minimal JSON parser (objects, arrays, strings, numbers,
// true/false/null). Enough for fixtures.json; not a general purpose
// JSON library. String escapes include \uXXXX, with surrogate pairs
// handled naturally as UTF-16 code units.
// ----------------------------------------------------------------------

private class JsonParser(private val text: String) {
    private var pos = 0

    fun parse(): Any? {
        val value = parseValue()
        skipWhitespace()
        require(pos == text.length) { "trailing characters at $pos" }
        return value
    }

    private fun parseValue(): Any? {
        skipWhitespace()
        require(pos < text.length) { "unexpected end of JSON" }
        return when (text[pos]) {
            '{' -> parseObject()
            '[' -> parseArray()
            '"' -> parseString()
            't' -> {
                expectLiteral("true")
                true
            }
            'f' -> {
                expectLiteral("false")
                false
            }
            'n' -> {
                expectLiteral("null")
                null
            }
            else -> parseNumber()
        }
    }

    private fun parseObject(): Map<String, Any?> {
        val map = LinkedHashMap<String, Any?>()
        pos++ // '{'
        skipWhitespace()
        if (peek('}')) {
            pos++
            return map
        }
        while (true) {
            skipWhitespace()
            val key = parseString()
            skipWhitespace()
            expect(':')
            map[key] = parseValue()
            skipWhitespace()
            if (peek(',')) {
                pos++
            } else {
                expect('}')
                return map
            }
        }
    }

    private fun parseArray(): List<Any?> {
        val list = mutableListOf<Any?>()
        pos++ // '['
        skipWhitespace()
        if (peek(']')) {
            pos++
            return list
        }
        while (true) {
            list.add(parseValue())
            skipWhitespace()
            if (peek(',')) {
                pos++
            } else {
                expect(']')
                return list
            }
        }
    }

    private fun parseString(): String {
        expect('"')
        val out = StringBuilder()
        while (pos < text.length) {
            val c = text[pos++]
            when {
                c == '"' -> return out.toString()
                c == '\\' -> {
                    require(pos < text.length) { "unterminated escape" }
                    when (val esc = text[pos++]) {
                        '"' -> out.append('"')
                        '\\' -> out.append('\\')
                        '/' -> out.append('/')
                        'b' -> out.append('\b')
                        'f' -> out.append('\u000C')
                        'n' -> out.append('\n')
                        'r' -> out.append('\r')
                        't' -> out.append('\t')
                        'u' -> {
                            out.append(
                                text.substring(pos, pos + 4).toInt(16).toChar(),
                            )
                            pos += 4
                        }
                        else -> throw IllegalArgumentException(
                            "bad escape \\$esc at $pos",
                        )
                    }
                }
                else -> out.append(c)
            }
        }
        throw IllegalArgumentException("unterminated string")
    }

    private fun parseNumber(): JsonNumber {
        val start = pos
        while (pos < text.length && text[pos] in "-+0123456789.eE") {
            pos++
        }
        require(start != pos) { "unexpected character at $pos" }
        return JsonNumber(text.substring(start, pos))
    }

    private fun expectLiteral(literal: String) {
        require(text.startsWith(literal, pos)) {
            "expected $literal at $pos"
        }
        pos += literal.length
    }

    private fun peek(c: Char): Boolean = pos < text.length && text[pos] == c

    private fun expect(c: Char) {
        require(peek(c)) { "expected '$c' at $pos" }
        pos++
    }

    private fun skipWhitespace() {
        while (pos < text.length &&
            (text[pos] == ' ' || text[pos] == '\t' ||
                text[pos] == '\n' || text[pos] == '\r')
        ) {
            pos++
        }
    }
}
