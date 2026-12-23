// Example: links and numbers a small shop can put on its page/invoice.
// Run: node example.ts   (Node >= 22.6 type stripping)
import {
  normalizePhone,
  whatsappLink,
  upiLink,
  gstBreakdown,
  slugify,
  toneCheck,
} from "./dokan.ts";
import type { GstBreakdown, ToneReport } from "./dokan.ts";

const gst: GstBreakdown = gstBreakdown("1180", "18", { inclusive: true });
const tone: ToneReport = toneCheck("Hello, the room price is 1500 rupees. Thank you!");

console.log(normalizePhone("+91-98765-43210"));
console.log(whatsappLink("98765 43210", "Hello, is a room available?"));
console.log(upiLink("myshop@okhdfcbank", "My Shop", "499", "Invoice 12"));
console.log(gst);
console.log(slugify("Digha Lodge — Sea Facing Room!"));
console.log(tone);
