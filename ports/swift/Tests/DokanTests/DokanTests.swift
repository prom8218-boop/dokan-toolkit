// Conformance tests for the dokan-toolkit Swift port (STAGED, see ../../README.md).
//
// XCTest suite (chosen over a plain executable harness: it is the
// standard SwiftPM route, so `swift test` is the one verify command).
// Reads ../../conformance/fixtures.json via Foundation
// JSONSerialization — the path is derived from #filePath, so the suite
// works from any working directory. Every fixture case must match
// exactly, including error cases (which must throw).

import XCTest
@testable import Dokan

final class DokanTests: XCTestCase {

    // Tests/DokanTests/DokanTests.swift -> repo root is five levels up:
    // DokanTests -> Tests -> swift -> ports -> <repo root>.
    private func loadFixtures() throws -> [String: Any] {
        var url = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 {
            url = url.deletingLastPathComponent()
        }
        url = url.appendingPathComponent("conformance")
            .appendingPathComponent("fixtures.json")
        let data = try Data(contentsOf: url)
        let object = try JSONSerialization.jsonObject(with: data)
        guard let fixtures = object as? [String: Any] else {
            XCTFail("fixtures.json is not a JSON object")
            return [:]
        }
        return fixtures
    }

    private func cases(_ fixtures: [String: Any], _ key: String) -> [[String: Any]] {
        guard let list = fixtures[key] as? [[String: Any]] else {
            XCTFail("fixtures missing array '\(key)'")
            return []
        }
        return list
    }

    private func string(_ dict: [String: Any], _ key: String) -> String {
        return dict[key] as? String ?? ""
    }

    private func isErrorCase(_ dict: [String: Any]) -> Bool {
        return (dict["error"] as? NSNumber)?.boolValue ?? false
    }

    private func check(_ label: String, _ dict: [String: Any],
                       _ run: () throws -> String) {
        if isErrorCase(dict) {
            XCTAssertThrowsError(try run(), "\(label): expected an error")
            return
        }
        do {
            XCTAssertEqual(try run(), string(dict, "output"), label)
        } catch {
            XCTFail("\(label): unexpected error \(error)")
        }
    }

    func testNormalizePhone() throws {
        let fixtures = try loadFixtures()
        for c in cases(fixtures, "normalize_phone") {
            let input = string(c, "input")
            check("normalize_phone '\(input)'", c) {
                try Dokan.normalizePhone(input)
            }
        }
    }

    func testWhatsAppLink() throws {
        let fixtures = try loadFixtures()
        for c in cases(fixtures, "whatsapp_link") {
            let phone = string(c, "phone")
            let message = string(c, "message")
            check("whatsapp_link '\(phone)'", c) {
                try Dokan.whatsAppLink(phone: phone, message: message)
            }
        }
    }

    func testUpiLink() throws {
        let fixtures = try loadFixtures()
        for c in cases(fixtures, "upi_link") {
            let vpa = string(c, "vpa")
            let payee = string(c, "payee_name")
            let note = string(c, "note")
            let amount = c["amount"] as? String // JSON null -> nil
            check("upi_link '\(vpa)'", c) {
                try Dokan.upiLink(vpa: vpa, payeeName: payee,
                                  amount: amount, note: note)
            }
        }
    }

    func testGstBreakdown() throws {
        let fixtures = try loadFixtures()
        for c in cases(fixtures, "gst_breakdown") {
            let amount = string(c, "amount")
            let rate = string(c, "rate_percent")
            let inclusive = (c["inclusive"] as? NSNumber)?.boolValue ?? false
            let expected = c["output"] as? [String: Any] ?? [:]
            let label = "gst_breakdown \(amount) @ \(rate)"
                + (inclusive ? " inclusive" : " exclusive")
            let result = try Dokan.gstBreakdown(amount: amount,
                                                ratePercent: rate,
                                                inclusive: inclusive)
            XCTAssertEqual(result.baseText, string(expected, "base_amount"), label)
            XCTAssertEqual(result.gstText, string(expected, "gst_amount"), label)
            XCTAssertEqual(result.totalText, string(expected, "total_amount"), label)
            XCTAssertEqual(result.cgstText, string(expected, "cgst"), label)
            XCTAssertEqual(result.sgstText, string(expected, "sgst"), label)
        }
    }

    func testSlugify() throws {
        let fixtures = try loadFixtures()
        for c in cases(fixtures, "slugify") {
            let input = string(c, "input")
            check("slugify '\(input)'", c) {
                try Dokan.slugify(input)
            }
        }
    }

    func testToneCheck() throws {
        let fixtures = try loadFixtures()
        for c in cases(fixtures, "tone_check") {
            let message = string(c, "message")
            let expectedScore = (c["score"] as? NSNumber)?.intValue ?? -1
            let expectedGrade = string(c, "grade")
            let result = try Dokan.toneCheck(message)
            XCTAssertEqual(result.score, expectedScore, "tone_check '\(message)'")
            XCTAssertEqual(result.grade, expectedGrade, "tone_check '\(message)'")
        }
    }
}
