//! Shows the dokan_toolkit crate building the links and numbers a
//! small shop page needs. Everything is offline: the links are only
//! built, never sent, and no money is touched.
//!
//! Run with: cargo run --example example

use dokan_toolkit::{gst_breakdown, normalize_phone, slugify, tone_check, upi_link, whatsapp_link};

fn main() {
    let phone = normalize_phone("+91-98765-43210").expect("valid phone");
    println!("phone: {phone}");

    let chat = whatsapp_link(&phone, "Hello, is a room available?").expect("valid phone");
    println!("whatsapp: {chat}");

    let pay = upi_link("myshop@okhdfcbank", "My Shop", Some("499"), "Invoice 12")
        .expect("valid UPI link");
    println!("upi: {pay}");

    let gst = gst_breakdown("1180", "18", true).expect("valid GST inputs");
    println!(
        "gst: base={} gst={} total={} cgst={} sgst={}",
        gst.base_amount, gst.gst_amount, gst.total_amount, gst.cgst, gst.sgst
    );

    let slug = slugify("Digha Lodge — Sea Facing Room!").expect("slug-able title");
    println!("slug: {slug}");

    let tone = tone_check("Hello, the room price is 1500 rupees. Thank you!").expect("non-empty");
    println!("tone: score={} grade={}", tone.score, tone.grade);
}
