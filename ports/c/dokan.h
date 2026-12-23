/*
 * dokan.h — dokan-toolkit C11 port.
 *
 * Offline, ethical helpers for Indian small businesses: phone
 * normalisation, WhatsApp / UPI link builders, GST breakdown,
 * slugify and a message tone check.
 *
 * Link builders only: nothing here sends a message or touches money.
 * The customer taps the link and approves in their own app.
 * No network, no API keys, no fake reviews/prices/scarcity.
 *
 * Behaviour is pinned by ../../conformance/fixtures.json (generated
 * from the Python core). Money is integer paise (int64_t); decimal
 * inputs are parsed exactly, never via binary floating point.
 *
 * All functions return DOKAN_OK (0) on success or a dokan_status
 * error code. String outputs are NUL-terminated and written only
 * when they fit in the caller's buffer.
 */
#ifndef DOKAN_H
#define DOKAN_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    DOKAN_OK = 0,
    DOKAN_ERR_INVALID = 1,          /* bad input (see fixtures error cases) */
    DOKAN_ERR_BUFFER_TOO_SMALL = 2  /* output buffer cannot hold the result */
} dokan_status;

/*
 * Normalise an Indian mobile number to 10 digits.
 * Accepts "98765 43210", "+91-98765-43210", "09876543210", "919876543210".
 * out must hold 11 bytes (10 digits + NUL).
 */
int dokan_normalize_phone(const char *phone, char out[11]);

/*
 * Build "https://wa.me/91<10-digit>" plus "?text=<percent-encoded>"
 * when the trimmed message is non-empty. Encoding: unreserved
 * A-Za-z0-9_.-~ and '/' are kept, space is %20 (never '+'),
 * everything else is %XX uppercase hex over the UTF-8 bytes.
 * message may be NULL (treated as empty).
 */
int dokan_whatsapp_link(const char *phone, const char *message,
                        char *out, size_t out_cap);

/*
 * Build a UPI deep link:
 *   upi://pay?pa=<vpa>&pn=<payee>[&am=<2dp>&cu=INR][&tn=<note>]
 * Values are form-encoded: space is '+', unreserved A-Za-z0-9_.-~
 * '*' encoded %2A, everything else %XX uppercase hex UTF-8.
 * amount is a plain decimal string (e.g. "499", "10.5") or NULL for
 * no amount; it must be > 0 with at most two decimal places.
 * note may be NULL/empty. The customer approves in their own UPI
 * app; this only builds the link.
 */
int dokan_upi_link(const char *vpa, const char *payee_name,
                   const char *amount, const char *note,
                   char *out, size_t out_cap);

/* GST split in integer paise. cgst + sgst always equals gst_paise. */
typedef struct {
    int64_t base_paise;
    int64_t gst_paise;
    int64_t total_paise;
    int64_t cgst_paise;
    int64_t sgst_paise;
} dokan_gst_result;

/*
 * GST breakdown with ROUND_HALF_UP to paise.
 * amount / rate_percent are plain decimal strings (e.g. "1234.56",
 * "18", "2.5"). amount must be >= 0, rate between 0 and 100.
 * inclusive != 0 means amount already contains GST.
 * Exclusive: base=round(amount), gst=round(base*rate/100).
 * Inclusive: total=round(amount), base=round(total*100/(100+rate)).
 * cgst=round_half_up(gst/2), sgst=gst-cgst.
 */
int dokan_gst_breakdown(const char *amount, const char *rate_percent,
                        int inclusive, dokan_gst_result *out);

/* Format paise as a 2dp rupee string, e.g. 118050 -> "1180.50". */
int dokan_format_paise(int64_t paise, char *out, size_t out_cap);

/*
 * URL slug: fold common Latin accents to ASCII (see dokan.c for the
 * exact table), lowercase, replace each run of non [a-z0-9] with one
 * '-', trim '-'. Other non-ASCII characters are dropped, matching
 * the Python core's NFKD + ASCII-drop for the covered ranges.
 * Returns DOKAN_ERR_INVALID when nothing slug-able remains.
 * Input is UTF-8.
 */
int dokan_slugify(const char *text, char *out, size_t out_cap);

typedef struct {
    int score;        /* 0..100 */
    char grade[16];   /* "warm" | "okay" | "pushy" | "harmful" */
} dokan_tone_result;

/*
 * People Engine tone check: exact score + grade per the conformance
 * fixtures (caps, '!' count, pressure words, shame words, greeting,
 * length). Word matching is ASCII-case-insensitive substring search.
 * Empty/whitespace message is an error.
 */
int dokan_tone_check(const char *message, dokan_tone_result *out);

#ifdef __cplusplus
}
#endif

#endif /* DOKAN_H */
