package dokan_test

import (
	"encoding/json"
	"fmt"
	"os"
	"testing"

	dokan "github.com/prom8218-boop/dokan-toolkit/ports/go"
)

// fixtures mirrors ../../conformance/fixtures.json, the shared
// contract generated from the Python core. Every case, including the
// error cases, must match exactly.
type fixtures struct {
	NormalizePhone []struct {
		Input  string  `json:"input"`
		Output *string `json:"output"`
		Error  bool    `json:"error"`
	} `json:"normalize_phone"`
	WhatsAppLink []struct {
		Phone   string  `json:"phone"`
		Message string  `json:"message"`
		Output  *string `json:"output"`
		Error   bool    `json:"error"`
	} `json:"whatsapp_link"`
	UPILink []struct {
		VPA       string  `json:"vpa"`
		PayeeName string  `json:"payee_name"`
		Amount    *string `json:"amount"`
		Note      string  `json:"note"`
		Output    *string `json:"output"`
		Error     bool    `json:"error"`
	} `json:"upi_link"`
	GSTBreakdown []struct {
		Amount      string `json:"amount"`
		RatePercent string `json:"rate_percent"`
		Inclusive   bool   `json:"inclusive"`
		Output      *struct {
			BaseAmount  string `json:"base_amount"`
			GSTAmount   string `json:"gst_amount"`
			TotalAmount string `json:"total_amount"`
			CGST        string `json:"cgst"`
			SGST        string `json:"sgst"`
		} `json:"output"`
		Error bool `json:"error"`
	} `json:"gst_breakdown"`
	Slugify []struct {
		Input  string  `json:"input"`
		Output *string `json:"output"`
		Error  bool    `json:"error"`
	} `json:"slugify"`
	ToneCheck []struct {
		Message string `json:"message"`
		Score   int    `json:"score"`
		Grade   string `json:"grade"`
	} `json:"tone_check"`
}

func loadFixtures(t *testing.T) fixtures {
	t.Helper()
	data, err := os.ReadFile("../../conformance/fixtures.json")
	if err != nil {
		t.Fatalf("read fixtures: %v", err)
	}
	var fx fixtures
	if err := json.Unmarshal(data, &fx); err != nil {
		t.Fatalf("parse fixtures: %v", err)
	}
	return fx
}

// checkString asserts one string-returning case: an error case must
// return an error, a success case must match the expected output
// exactly.
func checkString(t *testing.T, wantErr bool, want *string, got string, err error) {
	t.Helper()
	if wantErr {
		if err == nil {
			t.Errorf("expected error, got %q", got)
		}
		return
	}
	if err != nil {
		t.Errorf("unexpected error: %v", err)
		return
	}
	if want == nil {
		t.Fatalf("fixture case has neither output nor error")
	}
	if got != *want {
		t.Errorf("got %q, want %q", got, *want)
	}
}

func TestConformance(t *testing.T) {
	fx := loadFixtures(t)
	total := len(fx.NormalizePhone) + len(fx.WhatsAppLink) + len(fx.UPILink) +
		len(fx.GSTBreakdown) + len(fx.Slugify) + len(fx.ToneCheck)
	if total != 37 {
		t.Fatalf("expected 37 fixture cases, found %d", total)
	}
	t.Logf("running %d fixture cases", total)

	t.Run("normalize_phone", func(t *testing.T) {
		for i, c := range fx.NormalizePhone {
			t.Run(fmt.Sprintf("case_%d", i), func(t *testing.T) {
				got, err := dokan.NormalizePhone(c.Input)
				checkString(t, c.Error, c.Output, got, err)
			})
		}
	})

	t.Run("whatsapp_link", func(t *testing.T) {
		for i, c := range fx.WhatsAppLink {
			t.Run(fmt.Sprintf("case_%d", i), func(t *testing.T) {
				got, err := dokan.WhatsAppLink(c.Phone, c.Message)
				checkString(t, c.Error, c.Output, got, err)
			})
		}
	})

	t.Run("upi_link", func(t *testing.T) {
		for i, c := range fx.UPILink {
			t.Run(fmt.Sprintf("case_%d", i), func(t *testing.T) {
				amount := ""
				if c.Amount != nil {
					amount = *c.Amount
				}
				got, err := dokan.UPILink(c.VPA, c.PayeeName, amount, c.Note)
				checkString(t, c.Error, c.Output, got, err)
			})
		}
	})

	t.Run("gst_breakdown", func(t *testing.T) {
		for i, c := range fx.GSTBreakdown {
			t.Run(fmt.Sprintf("case_%d", i), func(t *testing.T) {
				got, err := dokan.GSTBreakdown(c.Amount, c.RatePercent, c.Inclusive)
				if c.Error {
					if err == nil {
						t.Errorf("expected error, got %+v", got)
					}
					return
				}
				if err != nil {
					t.Fatalf("unexpected error: %v", err)
				}
				if c.Output == nil {
					t.Fatalf("fixture case has neither output nor error")
				}
				want := dokan.GstBreakdown{
					BaseAmount:  c.Output.BaseAmount,
					GSTAmount:   c.Output.GSTAmount,
					TotalAmount: c.Output.TotalAmount,
					CGST:        c.Output.CGST,
					SGST:        c.Output.SGST,
				}
				if got != want {
					t.Errorf("got %+v, want %+v", got, want)
				}
			})
		}
	})

	t.Run("slugify", func(t *testing.T) {
		for i, c := range fx.Slugify {
			t.Run(fmt.Sprintf("case_%d", i), func(t *testing.T) {
				got, err := dokan.Slugify(c.Input)
				checkString(t, c.Error, c.Output, got, err)
			})
		}
	})

	t.Run("tone_check", func(t *testing.T) {
		for i, c := range fx.ToneCheck {
			t.Run(fmt.Sprintf("case_%d", i), func(t *testing.T) {
				got, err := dokan.ToneCheck(c.Message)
				if err != nil {
					t.Fatalf("unexpected error: %v", err)
				}
				if got.Score != c.Score || got.Grade != c.Grade {
					t.Errorf("got score=%d grade=%q, want score=%d grade=%q",
						got.Score, got.Grade, c.Score, c.Grade)
				}
			})
		}
	})
}
