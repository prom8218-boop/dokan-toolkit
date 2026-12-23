// Conformance test: every case in ../../conformance/fixtures.json,
// including error cases, must match the Python core exactly.
// Run: node conformance.test.ts   (Node >= 22.6 type stripping; or: npm test)
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  normalizePhone,
  whatsappLink,
  upiLink,
  gstBreakdown,
  slugify,
  toneCheck,
} from "./dokan.ts";
import type { GstBreakdown, ToneReport } from "./dokan.ts";

interface PhoneCase { input: string; output?: string; error?: boolean }
interface WhatsappCase { phone: string; message: string; output?: string; error?: boolean }
interface UpiCase {
  vpa: string;
  payee_name: string;
  amount: string | null;
  note: string;
  output?: string;
  error?: boolean;
}
interface GstCase {
  amount: string;
  rate_percent: string;
  inclusive: boolean;
  output: {
    base_amount: string;
    gst_amount: string;
    total_amount: string;
    cgst: string;
    sgst: string;
  };
}
interface SlugCase { input: string; output?: string; error?: boolean }
interface ToneCase { message: string; score: number; grade: string }

interface Fixtures {
  normalize_phone: PhoneCase[];
  whatsapp_link: WhatsappCase[];
  upi_link: UpiCase[];
  gst_breakdown: GstCase[];
  slugify: SlugCase[];
  tone_check: ToneCase[];
}

const fixtures: Fixtures = JSON.parse(
  readFileSync(new URL("../../conformance/fixtures.json", import.meta.url), "utf8"),
) as Fixtures;

let passed = 0;
let total = 0;

function check(name: string, fn: () => void): void {
  total += 1;
  try {
    fn();
    passed += 1;
  } catch (err) {
    console.error(`FAIL ${name}: ${(err as Error).message}`);
  }
}

fixtures.normalize_phone.forEach((c: PhoneCase, i: number) => {
  check(`normalize_phone[${i}]`, () => {
    if (c.error) assert.throws(() => normalizePhone(c.input));
    else assert.equal(normalizePhone(c.input), c.output);
  });
});

fixtures.whatsapp_link.forEach((c: WhatsappCase, i: number) => {
  check(`whatsapp_link[${i}]`, () => {
    if (c.error) assert.throws(() => whatsappLink(c.phone, c.message));
    else assert.equal(whatsappLink(c.phone, c.message), c.output);
  });
});

fixtures.upi_link.forEach((c: UpiCase, i: number) => {
  check(`upi_link[${i}]`, () => {
    if (c.error) assert.throws(() => upiLink(c.vpa, c.payee_name, c.amount, c.note));
    else assert.equal(upiLink(c.vpa, c.payee_name, c.amount, c.note), c.output);
  });
});

fixtures.gst_breakdown.forEach((c: GstCase, i: number) => {
  check(`gst_breakdown[${i}]`, () => {
    const r: GstBreakdown = gstBreakdown(c.amount, c.rate_percent, {
      inclusive: c.inclusive,
    });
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
});

fixtures.slugify.forEach((c: SlugCase, i: number) => {
  check(`slugify[${i}]`, () => {
    if (c.error) assert.throws(() => slugify(c.input));
    else assert.equal(slugify(c.input), c.output);
  });
});

fixtures.tone_check.forEach((c: ToneCase, i: number) => {
  check(`tone_check[${i}]`, () => {
    const r: ToneReport = toneCheck(c.message);
    assert.equal(r.score, c.score);
    assert.equal(r.grade, c.grade);
  });
});

console.log(`conformance: ${passed}/${total} passed`);
if (passed !== total) process.exit(1);
