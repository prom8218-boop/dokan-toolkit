//! Conformance tests against the shared contract.
//!
//! The Rust standard library has no JSON parser and this crate takes
//! no external dependencies, so instead of reading
//! `../../conformance/fixtures.json` at test time, the case tables
//! below are embedded in this file. They were generated from
//! `conformance/fixtures.json` version 1.0 (the contract generated
//! from the Python core) on 2026-12-23 and must be regenerated
//! whenever that file changes. All 37 cases are covered, including
//! the error cases: a `None` expected output means the call must
//! return an error.
//!
//! Run with: cargo test

use dokan_toolkit::{
    gst_breakdown, normalize_phone, slugify, tone_check, upi_link, whatsapp_link, GstBreakdown,
    Result,
};

/// Assert one string-returning case: `None` means an error is
/// required, `Some(expected)` means an exact match is required.
fn check_string(case: usize, want: Option<&str>, got: Result<String>) {
    match want {
        None => assert!(got.is_err(), "case {case}: expected error, got {got:?}"),
        Some(expected) => {
            let got = got.unwrap_or_else(|e| panic!("case {case}: unexpected error: {e}"));
            assert_eq!(got, expected, "case {case}");
        }
    }
}

// (input, expected output or None for error)
const NORMALIZE_PHONE: &[(&str, Option<&str>)] = &[
    ("98765 43210", Some("9876543210")),
    ("+91-98765-43210", Some("9876543210")),
    ("09876543210", Some("9876543210")),
    ("919876543210", Some("9876543210")),
    ("6123456789", Some("6123456789")),
    ("5876543210", None),
    ("987654321", None),
    ("12345", None),
    ("", None),
];

// (phone, message, expected output or None for error)
const WHATSAPP_LINK: &[(&str, &str, Option<&str>)] = &[
    (
        "+91 98765 43210",
        "Hello, is a room available?",
        Some("https://wa.me/919876543210?text=Hello%2C%20is%20a%20room%20available%3F"),
    ),
    ("9876543210", "", Some("https://wa.me/919876543210")),
    (
        "09876543210",
        "  What is the price? I will stay 2/3 days  ",
        Some("https://wa.me/919876543210?text=What%20is%20the%20price%3F%20I%20will%20stay%202/3%20days"),
    ),
    (
        "9876543210",
        "Hello, is a room available?",
        Some("https://wa.me/919876543210?text=%E0%A6%B9%E0%A7%8D%E0%A6%AF%E0%A6%BE%E0%A6%B2%E0%A7%8B%2C%20%E0%A6%B0%E0%A7%81%E0%A6%AE%20%E0%A6%86%E0%A6%9B%E0%A7%87%3F"),
    ),
    ("12345", "hi", None),
];

// (vpa, payee_name, amount, note, expected output or None for error)
const UPI_LINK: &[(&str, &str, Option<&str>, &str, Option<&str>)] = &[
    (
        "myshop@okhdfcbank",
        "My Shop",
        Some("499"),
        "Invoice 12",
        Some("upi://pay?pa=myshop%40okhdfcbank&pn=My+Shop&am=499.00&cu=INR&tn=Invoice+12"),
    ),
    (
        "digha.lodge@okaxis",
        "Digha Lodge",
        None,
        "",
        Some("upi://pay?pa=digha.lodge%40okaxis&pn=Digha+Lodge"),
    ),
    (
        "shop-1@paytm",
        "Tea & Biscuits",
        Some("10.5"),
        "Room 2/3",
        Some("upi://pay?pa=shop-1%40paytm&pn=Tea+%26+Biscuits&am=10.50&cu=INR&tn=Room+2%2F3"),
    ),
    ("bad vpa", "Shop", Some("10"), "", None),
    ("myshop@okhdfcbank", "My Shop", Some("10.555"), "", None),
    ("myshop@okhdfcbank", "", Some("10"), "", None),
    (
        "myshop@okhdfcbank",
        "A*B Shop",
        Some("10"),
        "2*3",
        Some("upi://pay?pa=myshop%40okhdfcbank&pn=A%2AB+Shop&am=10.00&cu=INR&tn=2%2A3"),
    ),
];

// (amount, rate_percent, inclusive,
//  [base_amount, gst_amount, total_amount, cgst, sgst])
const GST_BREAKDOWN: &[(&str, &str, bool, [&str; 5])] = &[
    (
        "1000",
        "18",
        false,
        ["1000.00", "180.00", "1180.00", "90.00", "90.00"],
    ),
    (
        "1180",
        "18",
        true,
        ["1000.00", "180.00", "1180.00", "90.00", "90.00"],
    ),
    (
        "499",
        "5",
        false,
        ["499.00", "24.95", "523.95", "12.48", "12.47"],
    ),
    (
        "999",
        "12",
        true,
        ["891.96", "107.04", "999.00", "53.52", "53.52"],
    ),
    (
        "0.01",
        "18",
        false,
        ["0.01", "0.00", "0.01", "0.00", "0.00"],
    ),
    (
        "1234.56",
        "28",
        true,
        ["964.50", "270.06", "1234.56", "135.03", "135.03"],
    ),
    (
        "100",
        "0",
        false,
        ["100.00", "0.00", "100.00", "0.00", "0.00"],
    ),
];

// (input, expected output or None for error)
const SLUGIFY: &[(&str, Option<&str>)] = &[
    (
        "Digha Lodge — Sea Facing Room!",
        Some("digha-lodge-sea-facing-room"),
    ),
    ("Café Münchën Special", Some("cafe-munchen-special")),
    ("  Hotel   Royal   Beach  ", Some("hotel-royal-beach")),
    ("!!!", None),
    ("Room 101 & 102", Some("room-101-102")),
];

// (message, score, grade)
const TONE_CHECK: &[(&str, i32, &str)] = &[
    ("Hello, the room price is 1500 rupees. Thank you!", 100, "warm"),
    (
        "HURRY!!! Last chance, buy now, offer ends today!!!",
        45,
        "pushy",
    ),
    ("Pay now or we will call the police and court. Shame on you!", 50, "pushy"),
    ("Hello, will you come tomorrow? The price is 500 rupees.", 100, "warm"),
];

#[test]
fn fixture_case_count_is_37() {
    let total = NORMALIZE_PHONE.len()
        + WHATSAPP_LINK.len()
        + UPI_LINK.len()
        + GST_BREAKDOWN.len()
        + SLUGIFY.len()
        + TONE_CHECK.len();
    assert_eq!(total, 37);
}

#[test]
fn normalize_phone_conformance() {
    assert_eq!(NORMALIZE_PHONE.len(), 9);
    for (i, (input, want)) in NORMALIZE_PHONE.iter().enumerate() {
        check_string(i, *want, normalize_phone(input));
    }
}

#[test]
fn whatsapp_link_conformance() {
    assert_eq!(WHATSAPP_LINK.len(), 5);
    for (i, (phone, message, want)) in WHATSAPP_LINK.iter().enumerate() {
        check_string(i, *want, whatsapp_link(phone, message));
    }
}

#[test]
fn upi_link_conformance() {
    assert_eq!(UPI_LINK.len(), 7);
    for (i, (vpa, payee_name, amount, note, want)) in UPI_LINK.iter().enumerate() {
        check_string(i, *want, upi_link(vpa, payee_name, *amount, note));
    }
}

#[test]
fn gst_breakdown_conformance() {
    assert_eq!(GST_BREAKDOWN.len(), 7);
    for (i, (amount, rate_percent, inclusive, want)) in GST_BREAKDOWN.iter().enumerate() {
        let got = gst_breakdown(amount, rate_percent, *inclusive)
            .unwrap_or_else(|e| panic!("case {i}: unexpected error: {e}"));
        let expected = GstBreakdown {
            base_amount: want[0].to_string(),
            gst_amount: want[1].to_string(),
            total_amount: want[2].to_string(),
            cgst: want[3].to_string(),
            sgst: want[4].to_string(),
        };
        assert_eq!(got, expected, "case {i}");
    }
}

#[test]
fn slugify_conformance() {
    assert_eq!(SLUGIFY.len(), 5);
    for (i, (input, want)) in SLUGIFY.iter().enumerate() {
        check_string(i, *want, slugify(input));
    }
}

#[test]
fn tone_check_conformance() {
    assert_eq!(TONE_CHECK.len(), 4);
    for (i, (message, score, grade)) in TONE_CHECK.iter().enumerate() {
        let got = tone_check(message)
            .unwrap_or_else(|e| panic!("case {i}: unexpected error: {e}"));
        assert_eq!(got.score, *score, "case {i} score");
        assert_eq!(got.grade, *grade, "case {i} grade");
    }
}
