// Example: a small Digha lodge building its own links and bill split.
// Link builders only — the customer taps and approves in their app.
#include <iostream>

#include "dokan.hpp"

int main() {
    const std::string phone = dokan::normalize_phone("+91-98765-43210");
    std::cout << "phone:    " << phone << '\n';

    std::cout << "whatsapp: "
              << dokan::whatsapp_link(phone, "Hello, is a room available?")
              << '\n';

    std::cout << "upi:      "
              << dokan::upi_link("digha.lodge@okaxis", "Digha Lodge",
                                 "1500", "Room booking advance")
              << '\n';

    const dokan::GstBreakdown gst =
        dokan::gst_breakdown("1500", "12", /*inclusive=*/true);
    std::cout << "gst base: Rs " << gst.base_amount()
              << "  gst: Rs " << gst.gst_amount()
              << "  cgst: Rs " << gst.cgst()
              << "  sgst: Rs " << gst.sgst() << '\n';

    std::cout << "slug:     "
              << dokan::slugify("Digha Lodge — Sea Facing Room!") << '\n';

    const dokan::ToneReport tone =
        dokan::tone_check("Hello, the room price is 1500 rupees. Thank you!");
    std::cout << "tone:     " << tone.score << " (" << tone.grade
              << ")\n";
    return 0;
}
