/*
 * Conformance test: runs every case from
 * ../../conformance/fixtures.json (via the generated cases.h table)
 * against the C library and prints the pass count.
 * Exit code 0 only when every case passes.
 */
#include <stdio.h>
#include <string.h>

#include "cases.h"
#include "dokan.h"

static int passed = 0;
static int total = 0;

static void report(const char *fn, size_t idx, int ok, const char *detail)
{
    total++;
    if (ok) {
        passed++;
    } else {
        printf("FAIL %s[%zu]: %s\n", fn, idx, detail);
    }
}

int main(void)
{
    char buf[4096];
    char detail[4400];
    size_t i;

    for (i = 0; i < sizeof PHONE_CASES / sizeof PHONE_CASES[0]; i++) {
        char out[11];
        int rc = dokan_normalize_phone(PHONE_CASES[i].input, out);
        if (PHONE_CASES[i].error) {
            snprintf(detail, sizeof detail, "expected error, got rc=%d", rc);
            report("normalize_phone", i, rc != DOKAN_OK, detail);
        } else {
            snprintf(detail, sizeof detail, "got '%s' rc=%d, want '%s'",
                     rc == DOKAN_OK ? out : "(error)", rc,
                     PHONE_CASES[i].output);
            report("normalize_phone", i,
                   rc == DOKAN_OK && strcmp(out, PHONE_CASES[i].output) == 0,
                   detail);
        }
    }

    for (i = 0; i < sizeof WHATSAPP_CASES / sizeof WHATSAPP_CASES[0]; i++) {
        int rc = dokan_whatsapp_link(WHATSAPP_CASES[i].phone,
                                     WHATSAPP_CASES[i].message,
                                     buf, sizeof buf);
        if (WHATSAPP_CASES[i].error) {
            snprintf(detail, sizeof detail, "expected error, got rc=%d", rc);
            report("whatsapp_link", i, rc != DOKAN_OK, detail);
        } else {
            snprintf(detail, sizeof detail, "got '%s' rc=%d, want '%s'",
                     rc == DOKAN_OK ? buf : "(error)", rc,
                     WHATSAPP_CASES[i].output);
            report("whatsapp_link", i,
                   rc == DOKAN_OK &&
                       strcmp(buf, WHATSAPP_CASES[i].output) == 0,
                   detail);
        }
    }

    for (i = 0; i < sizeof UPI_CASES / sizeof UPI_CASES[0]; i++) {
        int rc = dokan_upi_link(UPI_CASES[i].vpa, UPI_CASES[i].payee_name,
                                UPI_CASES[i].amount, UPI_CASES[i].note,
                                buf, sizeof buf);
        if (UPI_CASES[i].error) {
            snprintf(detail, sizeof detail, "expected error, got rc=%d", rc);
            report("upi_link", i, rc != DOKAN_OK, detail);
        } else {
            snprintf(detail, sizeof detail, "got '%s' rc=%d, want '%s'",
                     rc == DOKAN_OK ? buf : "(error)", rc,
                     UPI_CASES[i].output);
            report("upi_link", i,
                   rc == DOKAN_OK && strcmp(buf, UPI_CASES[i].output) == 0,
                   detail);
        }
    }

    for (i = 0; i < sizeof GST_CASES / sizeof GST_CASES[0]; i++) {
        dokan_gst_result r;
        char base[32], gst[32], tot[32], cgst[32], sgst[32];
        int rc = dokan_gst_breakdown(GST_CASES[i].amount,
                                     GST_CASES[i].rate_percent,
                                     GST_CASES[i].inclusive, &r);
        int ok = rc == DOKAN_OK &&
                 dokan_format_paise(r.base_paise, base, sizeof base) ==
                     DOKAN_OK &&
                 dokan_format_paise(r.gst_paise, gst, sizeof gst) ==
                     DOKAN_OK &&
                 dokan_format_paise(r.total_paise, tot, sizeof tot) ==
                     DOKAN_OK &&
                 dokan_format_paise(r.cgst_paise, cgst, sizeof cgst) ==
                     DOKAN_OK &&
                 dokan_format_paise(r.sgst_paise, sgst, sizeof sgst) ==
                     DOKAN_OK &&
                 strcmp(base, GST_CASES[i].base_amount) == 0 &&
                 strcmp(gst, GST_CASES[i].gst_amount) == 0 &&
                 strcmp(tot, GST_CASES[i].total_amount) == 0 &&
                 strcmp(cgst, GST_CASES[i].cgst) == 0 &&
                 strcmp(sgst, GST_CASES[i].sgst) == 0;
        snprintf(detail, sizeof detail,
                 "rc=%d got base=%s gst=%s total=%s cgst=%s sgst=%s, "
                 "want base=%s gst=%s total=%s cgst=%s sgst=%s",
                 rc, rc == DOKAN_OK ? base : "?", rc == DOKAN_OK ? gst : "?",
                 rc == DOKAN_OK ? tot : "?", rc == DOKAN_OK ? cgst : "?",
                 rc == DOKAN_OK ? sgst : "?",
                 GST_CASES[i].base_amount, GST_CASES[i].gst_amount,
                 GST_CASES[i].total_amount, GST_CASES[i].cgst,
                 GST_CASES[i].sgst);
        report("gst_breakdown", i, ok, detail);
    }

    for (i = 0; i < sizeof SLUG_CASES / sizeof SLUG_CASES[0]; i++) {
        int rc = dokan_slugify(SLUG_CASES[i].input, buf, sizeof buf);
        if (SLUG_CASES[i].error) {
            snprintf(detail, sizeof detail, "expected error, got rc=%d", rc);
            report("slugify", i, rc != DOKAN_OK, detail);
        } else {
            snprintf(detail, sizeof detail, "got '%s' rc=%d, want '%s'",
                     rc == DOKAN_OK ? buf : "(error)", rc,
                     SLUG_CASES[i].output);
            report("slugify", i,
                   rc == DOKAN_OK && strcmp(buf, SLUG_CASES[i].output) == 0,
                   detail);
        }
    }

    for (i = 0; i < sizeof TONE_CASES / sizeof TONE_CASES[0]; i++) {
        dokan_tone_result t;
        int rc = dokan_tone_check(TONE_CASES[i].message, &t);
        snprintf(detail, sizeof detail,
                 "rc=%d got score=%d grade=%s, want score=%d grade=%s",
                 rc, rc == DOKAN_OK ? t.score : -1,
                 rc == DOKAN_OK ? t.grade : "?",
                 TONE_CASES[i].score, TONE_CASES[i].grade);
        report("tone_check", i,
               rc == DOKAN_OK && t.score == TONE_CASES[i].score &&
                   strcmp(t.grade, TONE_CASES[i].grade) == 0,
               detail);
    }

    printf("conformance (C): %d/%d passed\n", passed, total);
    return passed == total ? 0 : 1;
}
