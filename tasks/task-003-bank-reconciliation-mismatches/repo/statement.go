package recon

import (
	"encoding/csv"
	"fmt"
	"io"
	"strings"
	"time"
)

// BankLine is one line of the bank's statement export.
type BankLine struct {
	Line       int       // 1-based, first line after the header
	Date       time.Time // business date, midnight UTC
	Narration  string
	AmountKobo int64 // signed: credit positive, debit negative
}

// ParseStatement reads the bank's CSV export.
func ParseStatement(r io.Reader) ([]BankLine, error) {
	reader := csv.NewReader(r)
	reader.FieldsPerRecord = 5
	rows, err := reader.ReadAll()
	if err != nil {
		return nil, err
	}
	if len(rows) == 0 || strings.TrimSpace(rows[0][0]) != "Date" {
		return nil, fmt.Errorf("missing header")
	}
	lines := make([]BankLine, 0, len(rows)-1)
	for i, row := range rows[1:] {
		n := i + 1
		date, err := time.Parse("02/01/2006", strings.TrimSpace(row[0]))
		if err != nil {
			return nil, fmt.Errorf("line %d: bad date %q", n, row[0])
		}
		debit, credit := strings.TrimSpace(row[2]), strings.TrimSpace(row[3])
		var amount int64
		switch {
		case debit != "" && credit == "":
			v, err := ParseAmount(debit)
			if err != nil {
				return nil, fmt.Errorf("line %d: %w", n, err)
			}
			amount = -v
		case credit != "" && debit == "":
			v, err := ParseAmount(credit)
			if err != nil {
				return nil, fmt.Errorf("line %d: %w", n, err)
			}
			amount = v
		default:
			return nil, fmt.Errorf("line %d: exactly one of debit or credit must be set", n)
		}
		lines = append(lines, BankLine{Line: n, Date: date, Narration: row[1], AmountKobo: amount})
	}
	return lines, nil
}
