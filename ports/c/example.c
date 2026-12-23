/* Example: a small Digha lodge building its own links and bill split.
 * Link builders only — the customer taps and approves in their app. */
#include <stdio.h>

#include "dokan.h"

int main(void)
{
    char phone[11];
    char link[1024];
    char slug[256];
    char money[32];
    dokan_gst_result gst;
    dokan_tone_result tone;

    if (dokan_normalize_phone("+91-98765-43210", phone) == DOKAN_OK)
        printf("phone:    %s\n", phone);

    if (dokan_whatsapp_link(phone, "Hello, is a room available?",
                            link, sizeof link) == DOKAN_OK)
        printf("whatsapp: %s\n", link);

    if (dokan_upi_link("digha.lodge@okaxis", "Digha Lodge", "1500",
                       "Room booking advance", link, sizeof link) ==
        DOKAN_OK)
        printf("upi:      %s\n", link);

    if (dokan_gst_breakdown("1500", "12", 1, &gst) == DOKAN_OK) {
        dokan_format_paise(gst.base_paise, money, sizeof money);
        printf("gst base: Rs %s", money);
        dokan_format_paise(gst.gst_paise, money, sizeof money);
        printf("  gst: Rs %s", money);
        dokan_format_paise(gst.cgst_paise, money, sizeof money);
        printf("  cgst: Rs %s", money);
        dokan_format_paise(gst.sgst_paise, money, sizeof money);
        printf("  sgst: Rs %s\n", money);
    }

    if (dokan_slugify("Digha Lodge — Sea Facing Room!",
                      slug, sizeof slug) == DOKAN_OK)
        printf("slug:     %s\n", slug);

    if (dokan_tone_check("Hello, the room price is 1500 rupees. Thank you!",
                         &tone) == DOKAN_OK)
        printf("tone:     %d (%s)\n", tone.score, tone.grade);

    return 0;
}
