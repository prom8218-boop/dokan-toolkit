package in.dokan;

/**
 * Small runnable example. Builds links only — nothing is sent and no
 * money moves; a customer taps a link and approves in their own app.
 */
public final class Example {

    private Example() {
    }

    public static void main(String[] args) {
        System.out.println(Dokan.normalizePhone("+91-98765-43210"));
        System.out.println(Dokan.whatsappLink(
                "+91 98765 43210", "Hello, is a room available?"));
        System.out.println(Dokan.upiLink(
                "myshop@okhdfcbank", "My Shop", "499", "Invoice 12"));
        System.out.println(Dokan.gstBreakdown("1180", "18", true));
        System.out.println(Dokan.slugify("Digha Lodge — Sea Facing Room!"));
        System.out.println(Dokan.toneCheck(
                "Hello, the room price is 1500 rupees. Thank you!"));
    }
}
