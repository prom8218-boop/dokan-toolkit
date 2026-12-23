package dokan

import (
	"errors"
	"fmt"
	"strings"
	"unicode"
	"unicode/utf8"
)

// The word lists below are the People Engine subset from the shared
// conformance contract: English plus romanised local (English)
// pressure, shame/threat and greeting words, matched as lowercase
// substrings.
var pressureWords = []string{
	"hurry", "last chance", "only today", "offer ends", "buy now",
	"limited offer", "act fast",
}

var shameWords = []string{
	"shame", "fraud", "police", "court", "threat",
}

var greetings = []string{
	"hello", "hi",
	"good morning", "good evening", "thank", "welcome",
}

// ToneReport is the result of ToneCheck. Score is 0-100 and Grade is
// one of "warm", "okay", "pushy" or "harmful". Warnings and
// Suggestions explain the score in plain words.
type ToneReport struct {
	Score       int
	Grade       string
	Warnings    []string
	Suggestions []string
}

// ToneCheck checks a customer message for pressure, shouting and
// missing respect. Local customers read tone before price: a message
// that shouts, threatens or pushes like a stranger gets ignored — or
// screenshotted and shared in the neighbourhood for the wrong reason.
//
// Scoring (exact, from the conformance contract): start at 100;
// more than 40% uppercase letters (with more than 12 letters) -25;
// more than two '!' -15; each pressure word present -12, capped at
// -30; any shame/threat word -40; no greeting word -10; longer than
// 600 characters -10; floor 0. Grades: >=80 warm, >=55 okay,
// >=30 pushy, otherwise harmful.
func ToneCheck(message string) (ToneReport, error) {
	text := strings.TrimSpace(message)
	if text == "" {
		return ToneReport{}, errors.New("message must not be empty")
	}
	low := strings.ToLower(text)
	score := 100
	var warnings, suggestions []string

	letters, caps := 0, 0
	for _, r := range text {
		if unicode.IsLetter(r) {
			letters++
			if unicode.IsUpper(r) {
				caps++
			}
		}
	}
	if letters > 12 && float64(caps)/float64(letters) > 0.4 {
		score -= 25
		warnings = append(warnings, "Mostly CAPITAL letters — reads as shouting.")
		suggestions = append(suggestions, "Write normally; use one short headline if needed.")
	}
	if strings.Count(text, "!") > 2 {
		score -= 15
		warnings = append(warnings, "Too many exclamation marks — reads as pressure.")
		suggestions = append(suggestions, "One '!' is enough for a friendly message.")
	}
	if pressure := presentWords(pressureWords, low); len(pressure) > 0 {
		deduction := 12 * len(pressure)
		if deduction > 30 {
			deduction = 30
		}
		score -= deduction
		warnings = append(warnings, fmt.Sprintf("Pressure words found: %s.", strings.Join(pressure, ", ")))
		suggestions = append(suggestions, "Replace pressure with a real reason + a real date, or drop it.")
	}
	if shame := presentWords(shameWords, low); len(shame) > 0 {
		score -= 40
		warnings = append(warnings, fmt.Sprintf("Shaming/threatening words found: %s.", strings.Join(shame, ", ")))
		suggestions = append(suggestions, "Never shame a customer; reputation travels faster than ads.")
	}
	if len(presentWords(greetings, low)) == 0 {
		score -= 10
		warnings = append(warnings, "No greeting or thanks.")
		suggestions = append(suggestions, "Start with Hello and end with Thank you.")
	}
	if utf8.RuneCountInString(text) > 600 {
		score -= 10
		warnings = append(warnings, "Very long message; most people will not finish it.")
		suggestions = append(suggestions, "Keep the first message short: need, price, next step.")
	}
	if !strings.Contains(text, "₹") && !strings.Contains(low, "rs") &&
		!strings.Contains(low, "rupees") && !strings.Contains(low, "price") {
		suggestions = append(suggestions, "If this is an offer, add a clear starting price.")
	}

	if score < 0 {
		score = 0
	}
	grade := "harmful"
	switch {
	case score >= 80:
		grade = "warm"
	case score >= 55:
		grade = "okay"
	case score >= 30:
		grade = "pushy"
	}
	return ToneReport{Score: score, Grade: grade, Warnings: warnings, Suggestions: suggestions}, nil
}

func presentWords(words []string, low string) []string {
	var found []string
	for _, w := range words {
		if strings.Contains(low, w) {
			found = append(found, w)
		}
	}
	return found
}
