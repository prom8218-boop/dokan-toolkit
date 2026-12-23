// Example program for the dokan-toolkit Swift port (STAGED, see ../../README.md).
//
//   swift run DokanExample
//
// Link builders only: nothing is sent and no money moves. The customer
// taps a link and approves in their own app.

import Dokan
import Foundation

do {
    print("Phone:    " + (try Dokan.normalizePhone("+91-98765-43210")))
    print("WhatsApp: " + (try Dokan.whatsAppLink(
        phone: "+91 98765 43210", message: "Hello, is a room available?")))
    print("UPI:      " + (try Dokan.upiLink(
        vpa: "myshop@okhdfcbank", payeeName: "My Shop",
        amount: "499", note: "Invoice 12")))

    let gst = try Dokan.gstBreakdown(amount: "499", ratePercent: "5")
    print("GST:      base " + gst.baseText
        + " + gst " + gst.gstText
        + " (cgst " + gst.cgstText + " + sgst " + gst.sgstText + ")"
        + " = " + gst.totalText)

    print("Slug:     " + (try Dokan.slugify("Digha Lodge — Sea Facing Room!")))

    let tone = try Dokan.toneCheck("Hello, the room price is 1500 rupees. Thank you!")
    print("Tone:     \(tone.score) (\(tone.grade))")
} catch {
    FileHandle.standardError.write(Data("error: \(error)\n".utf8))
    exit(1)
}
