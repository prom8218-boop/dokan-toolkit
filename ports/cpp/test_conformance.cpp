// Conformance test: runs every case from
// ../../conformance/fixtures.json (via the generated cases.h table)
// against the C++ library and prints the pass count.
// Exit code 0 only when every case passes.
#include <cstdio>
#include <optional>
#include <stdexcept>
#include <string>

#include "cases.h"
#include "dokan.hpp"

namespace {

int passed = 0;
int total = 0;

void report(const char* fn, std::size_t idx, bool ok,
            const std::string& detail) {
    ++total;
    if (ok) {
        ++passed;
    } else {
        std::printf("FAIL %s[%zu]: %s\n", fn, idx, detail.c_str());
    }
}

// Run f; return its result, or mark threw=true on invalid_argument.
template <typename F>
std::string attempt(F&& f, bool& threw) {
    threw = false;
    try {
        return f();
    } catch (const std::invalid_argument&) {
        threw = true;
        return {};
    }
}

void check_string(const char* fn, std::size_t idx, bool expect_error,
                  const char* expected, const std::string& got,
                  bool threw) {
    if (expect_error) {
        report(fn, idx, threw, "expected error, got '" + got + "'");
    } else {
        report(fn, idx, !threw && got == expected,
               "got '" + (threw ? std::string("(error)") : got) +
                   "', want '" + expected + "'");
    }
}

}  // namespace

int main() {
    for (std::size_t i = 0;
         i < sizeof PHONE_CASES / sizeof PHONE_CASES[0]; ++i) {
        bool threw;
        const std::string got = attempt(
            [&] { return dokan::normalize_phone(PHONE_CASES[i].input); },
            threw);
        check_string("normalize_phone", i, PHONE_CASES[i].error != 0,
                     PHONE_CASES[i].output, got, threw);
    }

    for (std::size_t i = 0;
         i < sizeof WHATSAPP_CASES / sizeof WHATSAPP_CASES[0]; ++i) {
        bool threw;
        const std::string got = attempt(
            [&] {
                return dokan::whatsapp_link(WHATSAPP_CASES[i].phone,
                                            WHATSAPP_CASES[i].message);
            },
            threw);
        check_string("whatsapp_link", i, WHATSAPP_CASES[i].error != 0,
                     WHATSAPP_CASES[i].output, got, threw);
    }

    for (std::size_t i = 0;
         i < sizeof UPI_CASES / sizeof UPI_CASES[0]; ++i) {
        bool threw;
        const std::string got = attempt(
            [&] {
                std::optional<std::string> amount;
                if (UPI_CASES[i].amount != nullptr)
                    amount = UPI_CASES[i].amount;
                return dokan::upi_link(UPI_CASES[i].vpa,
                                       UPI_CASES[i].payee_name, amount,
                                       UPI_CASES[i].note);
            },
            threw);
        check_string("upi_link", i, UPI_CASES[i].error != 0,
                     UPI_CASES[i].output, got, threw);
    }

    for (std::size_t i = 0;
         i < sizeof GST_CASES / sizeof GST_CASES[0]; ++i) {
        bool ok = false;
        std::string detail;
        try {
            const dokan::GstBreakdown r = dokan::gst_breakdown(
                GST_CASES[i].amount, GST_CASES[i].rate_percent,
                GST_CASES[i].inclusive != 0);
            ok = r.base_amount() == GST_CASES[i].base_amount &&
                 r.gst_amount() == GST_CASES[i].gst_amount &&
                 r.total_amount() == GST_CASES[i].total_amount &&
                 r.cgst() == GST_CASES[i].cgst &&
                 r.sgst() == GST_CASES[i].sgst;
            detail = "got base=" + r.base_amount() +
                     " gst=" + r.gst_amount() +
                     " total=" + r.total_amount() + " cgst=" + r.cgst() +
                     " sgst=" + r.sgst() + ", want base=" +
                     GST_CASES[i].base_amount +
                     " gst=" + GST_CASES[i].gst_amount +
                     " total=" + GST_CASES[i].total_amount +
                     " cgst=" + GST_CASES[i].cgst +
                     " sgst=" + GST_CASES[i].sgst;
        } catch (const std::invalid_argument& e) {
            detail = std::string("threw: ") + e.what();
        }
        report("gst_breakdown", i, ok, detail);
    }

    for (std::size_t i = 0;
         i < sizeof SLUG_CASES / sizeof SLUG_CASES[0]; ++i) {
        bool threw;
        const std::string got = attempt(
            [&] { return dokan::slugify(SLUG_CASES[i].input); }, threw);
        check_string("slugify", i, SLUG_CASES[i].error != 0,
                     SLUG_CASES[i].output, got, threw);
    }

    for (std::size_t i = 0;
         i < sizeof TONE_CASES / sizeof TONE_CASES[0]; ++i) {
        bool ok = false;
        std::string detail;
        try {
            const dokan::ToneReport t =
                dokan::tone_check(TONE_CASES[i].message);
            ok = t.score == TONE_CASES[i].score &&
                 t.grade == TONE_CASES[i].grade;
            detail = "got score=" + std::to_string(t.score) +
                     " grade=" + t.grade + ", want score=" +
                     std::to_string(TONE_CASES[i].score) +
                     " grade=" + TONE_CASES[i].grade;
        } catch (const std::invalid_argument& e) {
            detail = std::string("threw: ") + e.what();
        }
        report("tone_check", i, ok, detail);
    }

    std::printf("conformance (C++): %d/%d passed\n", passed, total);
    return passed == total ? 0 : 1;
}
