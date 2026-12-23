// Conformance test: every case in ../../conformance/fixtures.json,
// including error cases, must match the Python core exactly.
// Run: node conformance.test.mjs   (or: npm test)
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  normalizePhone,
  whatsappLink,
  upiLink,
  gstBreakdown,
  slugify,
  toneCheck,
} from "./dokan.mjs";

const fixtures = JSON.parse(
  readFileSync(new URL("../../conformance/fixtures.json", import.meta.url), "utf8"),
);

let passed = 0;
let total = 0;

function check(name, fn) {
  total += 1;
  try {
    fn();
    passed += 1;
  } catch (err) {
    console.error(`FAIL ${name}: ${err.message}`);
  }
}

for (const [i, c] of fixtures.normalize_phone.entries()) {
  check(`normalize_phone[${i}]`, () =>
    c.error
      ? assert.throws(() => normalizePhone(c.input))
      : assert.equal(normalizePhone(c.input), c.output),
  );
}

for (const [i, c] of fixtures.whatsapp_link.entries()) {
  check(`whatsapp_link[${i}]`, () =>
    c.error
      ? assert.throws(() => whatsappLink(c.phone, c.message))
      : assert.equal(whatsappLink(c.phone, c.message), c.output),
  );
}

for (const [i, c] of fixtures.upi_link.entries()) {
  check(`upi_link[${i}]`, () =>
    c.error
      ? assert.throws(() => upiLink(c.vpa, c.payee_name, c.amount, c.note))
      : assert.equal(upiLink(c.vpa, c.payee_name, c.amount, c.note), c.output),
  );
}

for (const [i, c] of fixtures.gst_breakdown.entries()) {
  check(`gst_breakdown[${i}]`, () => {
    const r = gstBreakdown(c.amount, c.rate_percent, { inclusive: c.inclusive });
    assert.deepEqual(
      {
        base_amount: r.baseAmount,
        gst_amount: r.gstAmount,
        total_amount: r.totalAmount,
        cgst: r.cgst,
        sgst: r.sgst,
      },
      c.output,
    );
  });
}

for (const [i, c] of fixtures.slugify.entries()) {
  check(`slugify[${i}]`, () =>
    c.error
      ? assert.throws(() => slugify(c.input))
      : assert.equal(slugify(c.input), c.output),
  );
}

for (const [i, c] of fixtures.tone_check.entries()) {
  check(`tone_check[${i}]`, () => {
    const r = toneCheck(c.message);
    assert.equal(r.score, c.score);
    assert.equal(r.grade, c.grade);
  });
}

console.log(`conformance: ${passed}/${total} passed`);
if (passed !== total) process.exit(1);
