package dokan

import (
	"errors"
	"fmt"
	"math"
	"math/big"
	"regexp"
	"strconv"
	"strings"
)

// Money is handled as integer paise (1 rupee = 100 paise) so no binary
// floating point ever touches a final amount. Decimal inputs are
// parsed as exact rationals and rounded ROUND_HALF_UP to paise, the
// same rule the Python core uses with Decimal.

// decimalPattern accepts a plain decimal number, optionally signed and
// optionally with an exponent, e.g. "499", "10.50", ".5", "1e2". It
// rejects fractions ("3/2") and hex forms that big.Rat would accept.
var decimalPattern = regexp.MustCompile(`^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$`)

func parseDecimal(value, field string) (*big.Rat, error) {
	if !decimalPattern.MatchString(value) {
		return nil, fmt.Errorf("%s must be a number, got %q", field, value)
	}
	// Reject absurd exponents before big.Rat tries to materialise
	// 10^exponent; no real amount or GST rate needs one.
	if i := strings.IndexAny(value, "eE"); i >= 0 {
		exponent, err := strconv.Atoi(value[i+1:])
		if err != nil || exponent > 10000 || exponent < -10000 {
			return nil, errors.New("amount is too large")
		}
	}
	rat, ok := new(big.Rat).SetString(value)
	if !ok {
		return nil, fmt.Errorf("%s must be a number, got %q", field, value)
	}
	return rat, nil
}

// roundHalfUpToInt returns r rounded to the nearest integer, halves
// rounding up (away from zero for the non-negative values used here).
func roundHalfUpToInt(r *big.Rat) *big.Int {
	// floor(r + 1/2), computed exactly.
	shifted := new(big.Rat).Add(r, big.NewRat(1, 2))
	// big.Int Quo truncates toward zero; adjust to a floor for
	// negative values so the result is a true ROUND_HALF_UP.
	q, rem := new(big.Int), new(big.Int)
	q.QuoRem(shifted.Num(), shifted.Denom(), rem)
	if rem.Sign() != 0 && shifted.Sign() < 0 {
		q.Sub(q, big.NewInt(1))
	}
	return q
}

func ratToPaise(r *big.Rat) (int64, error) {
	paise := new(big.Rat).Mul(r, big.NewRat(100, 1))
	rounded := roundHalfUpToInt(paise)
	if !rounded.IsInt64() {
		return 0, errors.New("amount is too large")
	}
	return rounded.Int64(), nil
}

// parseAmountPaise validates a UPI amount: greater than zero, at most
// two decimal places. It returns the amount in integer paise.
func parseAmountPaise(value string) (int64, error) {
	amount, err := parseDecimal(value, "amount")
	if err != nil {
		return 0, fmt.Errorf("invalid amount: %q", value)
	}
	if amount.Sign() <= 0 {
		return 0, errors.New("amount must be greater than zero")
	}
	paise := new(big.Rat).Mul(amount, big.NewRat(100, 1))
	if !paise.IsInt() {
		return 0, errors.New("amount can have at most two decimal places")
	}
	if !paise.Num().IsInt64() {
		return 0, errors.New("amount is too large")
	}
	return paise.Num().Int64(), nil
}

// formatPaise renders integer paise as a two-decimal rupee string,
// e.g. 49900 -> "499.00", 5 -> "0.05".
func formatPaise(paise int64) string {
	sign := ""
	if paise < 0 {
		sign = "-"
		paise = -paise
	}
	return fmt.Sprintf("%s%d.%02d", sign, paise/100, paise%100)
}

// GstBreakdown is the result of splitting an amount into base + GST.
// Every field is a two-decimal string, matching the conformance
// fixtures; the CGST and SGST halves always add back up to GSTAmount.
type GstBreakdown struct {
	BaseAmount  string
	GSTAmount   string
	TotalAmount string
	CGST        string
	SGST        string
}

// GSTBreakdown splits an amount into base + GST (CGST/SGST halves for
// intra-state supply).
//
// amount and ratePercent are decimal strings such as "1180" and "18"
// (ratePercent may itself be fractional, e.g. "2.5"). With inclusive
// true the amount already contains GST, which is the usual case when a
// shop quotes a final shelf price; otherwise GST is added on top.
// Rounding is ROUND_HALF_UP to paise at each step, exactly as the
// conformance fixtures specify:
//
//	exclusive: base = round(amount), gst = round(base*rate/100), total = base+gst
//	inclusive: total = round(amount), base = round(total*100/(100+rate)), gst = total-base
//	cgst = round_half_up(gst/2), sgst = gst-cgst
func GSTBreakdown(amount, ratePercent string, inclusive bool) (GstBreakdown, error) {
	amountRat, err := parseDecimal(amount, "amount")
	if err != nil {
		return GstBreakdown{}, err
	}
	rate, err := parseDecimal(ratePercent, "rate_percent")
	if err != nil {
		return GstBreakdown{}, err
	}
	if amountRat.Sign() < 0 {
		return GstBreakdown{}, errors.New("amount must not be negative")
	}
	if rate.Sign() < 0 || rate.Cmp(big.NewRat(100, 1)) > 0 {
		return GstBreakdown{}, errors.New("rate_percent must be between 0 and 100")
	}

	var basePaise, gstPaise, totalPaise int64
	if inclusive {
		totalPaise, err = ratToPaise(amountRat)
		if err != nil {
			return GstBreakdown{}, err
		}
		// base = round(total * 100 / (100 + rate)), in paise.
		denominator := new(big.Rat).Add(big.NewRat(100, 1), rate)
		base := new(big.Rat).SetInt64(totalPaise)
		base.Mul(base, big.NewRat(100, 1))
		base.Quo(base, denominator)
		rounded := roundHalfUpToInt(base)
		if !rounded.IsInt64() {
			return GstBreakdown{}, errors.New("amount is too large")
		}
		basePaise = rounded.Int64()
		gstPaise = totalPaise - basePaise
	} else {
		basePaise, err = ratToPaise(amountRat)
		if err != nil {
			return GstBreakdown{}, err
		}
		// gst = round(base * rate / 100), in paise.
		gst := new(big.Rat).SetInt64(basePaise)
		gst.Mul(gst, rate)
		gst.Quo(gst, big.NewRat(100, 1))
		rounded := roundHalfUpToInt(gst)
		if !rounded.IsInt64() {
			return GstBreakdown{}, errors.New("amount is too large")
		}
		gstPaise = rounded.Int64()
		if gstPaise > math.MaxInt64-basePaise {
			return GstBreakdown{}, errors.New("amount is too large")
		}
		totalPaise = basePaise + gstPaise
	}

	// cgst = round_half_up(gst/2); gst is never negative here, so
	// integer (gst+1)/2 is exact. sgst takes the remainder so the
	// halves always add back up to the GST amount.
	if gstPaise == math.MaxInt64 {
		return GstBreakdown{}, errors.New("amount is too large")
	}
	cgstPaise := (gstPaise + 1) / 2
	sgstPaise := gstPaise - cgstPaise

	return GstBreakdown{
		BaseAmount:  formatPaise(basePaise),
		GSTAmount:   formatPaise(gstPaise),
		TotalAmount: formatPaise(totalPaise),
		CGST:        formatPaise(cgstPaise),
		SGST:        formatPaise(sgstPaise),
	}, nil
}
