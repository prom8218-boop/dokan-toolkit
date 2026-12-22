// dokan-toolkit — TypeScript port (zero dependencies, offline).
//
// Ethical helpers for Indian small businesses: phone normalisation,
// WhatsApp / UPI link builders, GST breakdown, slugify and a tone check.
// Link builders only — this library never sends a message and never
// touches money; the customer taps and approves in their own app.
//
// Behaviour matches the Python core exactly; see
// ../../conformance/fixtures.json (the shared contract for every port).
// Money is handled as integer paise (BigInt) parsed from decimal
// strings, so binary floating point never decides a final paise value.
//
// Only erasable type syntax is used (annotations, interfaces, type
// aliases — no enums or parameter properties), so Node >= 22.6 can run
// this file directly via type stripping, and any TypeScript compiler
// can also build it unchanged.

export type DecimalInput = string | number;

export interface GstBreakdown {
  baseAmount: string;
  gstAmount: string;
  totalAmount: string;
  cgst: string;
  sgst: string;
}

export interface GstOptions {
  inclusive?: boolean;
}

export type ToneGrade = "warm" | "okay" | "pushy" | "harmful";

export interface ToneReport {
  score: number;
  grade: ToneGrade;
  warnings: string[];
  suggestions: string[];
}

const VPA_RE: RegExp = /^[A-Za-z0-9][A-Za-z0-9._-]{1,}@[A-Za-z][A-Za-z0-9]{1,}$/;
const DECIMAL_RE: RegExp = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;

// ---------------------------------------------------------------------
// Decimal helpers (string -> BigInt units at a decimal scale)
// ---------------------------------------------------------------------

interface Decimal {
  units: bigint;
  scale: number;
}

/**
 * Parse a decimal string/number into { units, scale } where the value
 * is units / 10**scale. Numbers go through String() first, so pass a
 * string for values a double cannot represent exactly.
 */
function parseDecimal(value: DecimalInput, field: string): Decimal {
  const text: unknown = typeof value === "number" ? String(value) : value;
  if (typeof text !== "string" || !DECIMAL_RE.test(text.trim())) {
    throw new Error(`${field} must be a number, got ${JSON.stringify(value)}`);
  }
  let s: string = text.trim();
  let exponent = 0;
  const eAt: number = s.search(/[eE]/);
  if (eAt !== -1) {
    exponent = Number(s.slice(eAt + 1));
    s = s.slice(0, eAt);
  }
  const negative: boolean = s.startsWith("-");
  s = s.replace(/^[+-]/, "");
  const parts: string[] = s.split(".");
  const whole: string = parts[0] ?? "";
  const fraction: string = parts[1] ?? "";
  let units: bigint = BigInt((whole || "0") + fraction);
  let scale: number = fraction.length - exponent;
  if (scale < 0) {
    units *= 10n ** BigInt(-scale);
    scale = 0;
  }
  return { units: negative ? -units : units, scale };
}

/** Round numerator/denominator (both >= 0) to the nearest integer, half up. */
function roundHalfUpDiv(numerator: bigint, denominator: bigint): bigint {
  return (2n * numerator + denominator) / (2n * denominator);
}

/** Decimal value -> integer paise, ROUND_HALF_UP. Value must be >= 0. */
function toPaise(value: Decimal): bigint {
  if (value.scale <= 2) return value.units * 10n ** BigInt(2 - value.scale);
  return roundHalfUpDiv(value.units, 10n ** BigInt(value.scale - 2));
}

/** Integer paise -> "1234.56" string. */
function formatPaise(paise: bigint): string {
  const sign: string = paise < 0n ? "-" : "";
  const abs: bigint = paise < 0n ? -paise : paise;
  return `${sign}${abs / 100n}.${String(abs % 100n).padStart(2, "0")}`;
}

// ---------------------------------------------------------------------
// Percent-encoding, byte-exact with Python's urllib (see fixtures)
// ---------------------------------------------------------------------

const utf8: TextEncoder = new TextEncoder();

interface EncodeOptions {
  spaceAsPlus: boolean;
  extraSafe: string;
}

function percentEncode(text: string, options: EncodeOptions): string {
  const safe: Set<string> = new Set(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-~" +
      options.extraSafe,
  );
  let out = "";
  for (const byte of utf8.encode(text)) {
    const ch: string = String.fromCharCode(byte);
    if (byte < 128 && safe.has(ch)) out += ch;
    else if (ch === " " && options.spaceAsPlus) out += "+";
    else out += "%" + byte.toString(16).toUpperCase().padStart(2, "0");
  }
  return out;
}

// Python urllib.parse.quote: space = %20, '/' kept as-is.
const quote = (text: string): string =>
  percentEncode(text, { spaceAsPlus: false, extraSafe: "/" });

// Python urlencode/quote_plus: space = +, '*' encoded %2A.
const quotePlus = (text: string): string =>
  percentEncode(text, { spaceAsPlus: true, extraSafe: "" });

// ---------------------------------------------------------------------
// Phone + WhatsApp
// ---------------------------------------------------------------------

/**
 * Return a 10-digit Indian mobile number, or throw.
 * Accepts "98765 43210", "+91-98765-43210", "09876543210", "919876543210".
 */
export function normalizePhone(phone: string): string {
  if (typeof phone !== "string" || !phone.trim()) {
    throw new Error("phone must be a non-empty string");
  }
  let digits: string = phone.replace(/\D+/g, "");
  if (digits.length === 12 && digits.startsWith("91")) digits = digits.slice(2);
  else if (digits.length === 11 && digits.startsWith("0")) digits = digits.slice(1);

  if (digits.length !== 10) {
    throw new Error(
      `expected a 10-digit Indian mobile number, got ${JSON.stringify(phone)}`,
    );
  }
  if (!"6789".includes(digits[0] as string)) {
    throw new Error("Indian mobile numbers start with 6, 7, 8 or 9");
  }
  return digits;
}

/** Build a https://wa.me/91... link with an optional prefilled text. */
export function whatsappLink(phone: string, message: string = ""): string {
  const link: string = `https://wa.me/91${normalizePhone(phone)}`;
  const text: string = String(message ?? "").trim();
  return text ? `${link}?text=${quote(text)}` : link;
}

// ---------------------------------------------------------------------
// UPI
// ---------------------------------------------------------------------

/**
 * Build a UPI deep link for a virtual payment address (VPA).
 * The customer still approves the payment in their own UPI app.
 *
 * upiLink("myshop@okhdfcbank", "My Shop", "499", "Invoice 12")
 * // "upi://pay?pa=myshop%40okhdfcbank&pn=My+Shop&am=499.00&cu=INR&tn=Invoice+12"
 */
export function upiLink(
  vpa: string,
  payeeName: string,
  amount: DecimalInput | null = null,
  note: string = "",
): string {
  const cleanVpa: string = typeof vpa === "string" ? vpa.trim() : "";
  if (!VPA_RE.test(cleanVpa)) {
    throw new Error(`invalid UPI id (VPA): ${JSON.stringify(vpa)}`);
  }
  const cleanName: string = typeof payeeName === "string" ? payeeName.trim() : "";
  if (!cleanName) throw new Error("payee_name must not be empty");

  const params: Array<[string, string]> = [
    ["pa", cleanVpa],
    ["pn", cleanName],
  ];
  if (amount !== null && amount !== undefined) {
    const parsed: Decimal = parseDecimal(amount, "amount");
    if (parsed.units <= 0n) throw new Error("amount must be greater than zero");
    // At most two decimal places: value * 100 must be a whole paise count.
    if (
      parsed.scale > 2 &&
      parsed.units % 10n ** BigInt(parsed.scale - 2) !== 0n
    ) {
      throw new Error("amount can have at most two decimal places");
    }
    params.push(["am", formatPaise(toPaise(parsed))], ["cu", "INR"]);
  }
  const cleanNote: string = String(note ?? "").trim();
  if (cleanNote) params.push(["tn", cleanNote]);

  const query: string = params
    .map(([key, value]: [string, string]) => `${quotePlus(key)}=${quotePlus(value)}`)
    .join("&");
  return `upi://pay?${query}`;
}

// ---------------------------------------------------------------------
// GST
// ---------------------------------------------------------------------

/**
 * Split an amount into base + GST (CGST/SGST halves for intra-state).
 * With { inclusive: true } the amount already contains GST, which is
 * the usual case when a shop quotes a final shelf price.
 * Amounts are decimal strings (or numbers); results are 2dp strings.
 */
export function gstBreakdown(
  amount: DecimalInput,
  ratePercent: DecimalInput = 18,
  options: GstOptions | boolean = {},
): GstBreakdown {
  const inclusive: boolean =
    typeof options === "boolean" ? options : Boolean(options?.inclusive);
  const parsedAmount: Decimal = parseDecimal(amount, "amount");
  const rate: Decimal = parseDecimal(ratePercent, "rate_percent");
  if (parsedAmount.units < 0n) throw new Error("amount must not be negative");
  if (rate.units < 0n || rate.units > 100n * 10n ** BigInt(rate.scale)) {
    throw new Error("rate_percent must be between 0 and 100");
  }

  const rateScaleFactor: bigint = 10n ** BigInt(rate.scale);
  let basePaise: bigint;
  let gstPaise: bigint;
  let totalPaise: bigint;
  if (inclusive) {
    totalPaise = toPaise(parsedAmount);
    // base = round(total * 100 / (100 + rate))
    basePaise = roundHalfUpDiv(
      totalPaise * 100n * rateScaleFactor,
      100n * rateScaleFactor + rate.units,
    );
    gstPaise = totalPaise - basePaise;
  } else {
    basePaise = toPaise(parsedAmount);
    // gst = round(base * rate / 100)
    gstPaise = roundHalfUpDiv(basePaise * rate.units, 100n * rateScaleFactor);
    totalPaise = basePaise + gstPaise;
  }
  const cgstPaise: bigint = roundHalfUpDiv(gstPaise, 2n);
  const sgstPaise: bigint = gstPaise - cgstPaise; // halves always add back up

  return {
    baseAmount: formatPaise(basePaise),
    gstAmount: formatPaise(gstPaise),
    totalAmount: formatPaise(totalPaise),
    cgst: formatPaise(cgstPaise),
    sgst: formatPaise(sgstPaise),
  };
}

// ---------------------------------------------------------------------
// Slug
// ---------------------------------------------------------------------

/** Turn a page/product title into a clean lowercase URL slug. */
export function slugify(text: string): string {
  if (typeof text !== "string") throw new Error("text must be a string");
  const ascii: string = text.normalize("NFKD").replace(/[^\x00-\x7F]/g, "");
  const slug: string = ascii
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  if (!slug) throw new Error(`cannot make a slug from ${JSON.stringify(text)}`);
  return slug;
}

// ---------------------------------------------------------------------
// Tone check — respect sells, pressure repels
// ---------------------------------------------------------------------

const PRESSURE_WORDS: string[] = [
  "hurry", "last chance", "only today", "offer ends", "buy now",
  "limited offer", "act fast", "jaldi", "taratari",
  "ajkei", "shesh sujog", "miss korben na", "ekhuni kinun",
];
const GREETINGS: string[] = [
  "namaskar", "namaste", "hello", "hi", "assalamu", "salaam",
  "good morning", "good evening", "dhonnobad", "thank",
];
const SHAME_WORDS: string[] = [
  "shame", "lojja", "chor", "fraud", "police", "court", "threat", "baje lok",
];

/**
 * Check a customer message for pressure, shouting and missing respect.
 * Grade is "warm" | "okay" | "pushy" | "harmful".
 */
export function toneCheck(message: string): ToneReport {
  const text: string = typeof message === "string" ? message.trim() : "";
  if (!text) throw new Error("message must not be empty");
  const low: string = text.toLowerCase();
  let score = 100;
  const warnings: string[] = [];
  const suggestions: string[] = [];

  const letters: string[] = [...text].filter((c: string) => /\p{L}/u.test(c));
  const caps: number = letters.filter((c: string) => /\p{Lu}|\p{Lt}/u.test(c)).length;
  if (letters.length > 12 && caps / letters.length > 0.4) {
    score -= 25;
    warnings.push("Mostly CAPITAL letters — reads as shouting.");
    suggestions.push("Write normally; use one short headline if needed.");
  }
  if ((text.match(/!/g) ?? []).length > 2) {
    score -= 15;
    warnings.push("Too many exclamation marks — reads as pressure.");
    suggestions.push("One '!' is enough for a friendly message.");
  }
  const pressure: string[] = PRESSURE_WORDS.filter((w: string) => low.includes(w));
  if (pressure.length) {
    score -= Math.min(30, 12 * pressure.length);
    warnings.push(`Pressure words found: ${pressure.join(", ")}.`);
    suggestions.push("Replace pressure with a real reason + a real date, or drop it.");
  }
  const shame: string[] = SHAME_WORDS.filter((w: string) => low.includes(w));
  if (shame.length) {
    score -= 40;
    warnings.push(`Shaming/threatening words found: ${shame.join(", ")}.`);
    suggestions.push("Never shame a customer; reputation travels faster than ads.");
  }
  if (!GREETINGS.some((g: string) => low.includes(g))) {
    score -= 10;
    warnings.push("No greeting or thanks.");
    suggestions.push("Start with Namaskar/Hello and end with Dhonnobad/Thank you.");
  }
  if ([...text].length > 600) {
    score -= 10;
    warnings.push("Very long message; most people will not finish it.");
    suggestions.push("Keep the first message short: need, price, next step.");
  }
  if (
    !text.includes("₹") &&
    !["rs", "taka", "price", "dam"].some((w: string) => low.includes(w))
  ) {
    suggestions.push("If this is an offer, add a clear starting price.");
  }

  score = Math.max(0, score);
  const grade: ToneGrade =
    score >= 80 ? "warm" : score >= 55 ? "okay" : score >= 30 ? "pushy" : "harmful";
  return { score, grade, warnings, suggestions };
}

// Snake-case aliases matching the Python core / conformance contract names.
export const normalize_phone: typeof normalizePhone = normalizePhone;
export const whatsapp_link: typeof whatsappLink = whatsappLink;
export const upi_link: typeof upiLink = upiLink;
export const gst_breakdown: typeof gstBreakdown = gstBreakdown;
export const tone_check: typeof toneCheck = toneCheck;
