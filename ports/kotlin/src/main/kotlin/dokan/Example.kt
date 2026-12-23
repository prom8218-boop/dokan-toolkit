package dokan

/**
 * Small runnable example. Builds links only — nothing is sent and no
 * money moves; a customer taps a link and approves in their own app.
 */
fun main() {
    println(Dokan.normalizePhone("+91-98765-43210"))
    println(Dokan.whatsappLink("+91 98765 43210", "Hello, is a room available?"))
    println(Dokan.upiLink("myshop@okhdfcbank", "My Shop", "499", "Invoice 12"))
    println(Dokan.gstBreakdown("1180", "18", inclusive = true))
    println(Dokan.slugify("Digha Lodge — Sea Facing Room!"))
    println(Dokan.toneCheck("Hello, the room price is 1500 rupees. Thank you!"))
}
