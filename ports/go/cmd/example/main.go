// Command example shows the dokan package building the links and
// numbers a small shop page needs. Everything is offline: the links
// are only built, never sent, and no money is touched.
package main

import (
	"fmt"
	"log"

	dokan "github.com/prom8218-boop/dokan-toolkit/ports/go"
)

func main() {
	phone, err := dokan.NormalizePhone("+91-98765-43210")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("phone:", phone)

	chat, err := dokan.WhatsAppLink(phone, "Hello, is a room available?")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("whatsapp:", chat)

	pay, err := dokan.UPILink("myshop@okhdfcbank", "My Shop", "499", "Invoice 12")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("upi:", pay)

	gst, err := dokan.GSTBreakdown("1180", "18", true)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("gst: base=%s gst=%s total=%s cgst=%s sgst=%s\n",
		gst.BaseAmount, gst.GSTAmount, gst.TotalAmount, gst.CGST, gst.SGST)

	slug, err := dokan.Slugify("Digha Lodge — Sea Facing Room!")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("slug:", slug)

	tone, err := dokan.ToneCheck("Hello, the room price is 1500 rupees. Thank you!")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("tone: score=%d grade=%s\n", tone.Score, tone.Grade)
}
