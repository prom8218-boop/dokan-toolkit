// Example: links and numbers a small shop can put on its page/invoice.
// Run: node example.mjs
import {
  normalizePhone,
  whatsappLink,
  upiLink,
  gstBreakdown,
  slugify,
  toneCheck,
} from "./dokan.mjs";

console.log(normalizePhone("+91-98765-43210"));
console.log(whatsappLink("98765 43210", "Hello, is a room available?"));
console.log(upiLink("myshop@okhdfcbank", "My Shop", "499", "Invoice 12"));
console.log(gstBreakdown("1180", "18", { inclusive: true }));
console.log(slugify("Digha Lodge — Sea Facing Room!"));
console.log(toneCheck("Hello, the room price is 1500 rupees. Thank you!"));
