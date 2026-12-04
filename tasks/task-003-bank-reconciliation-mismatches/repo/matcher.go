package recon

import (
	"sort"
	"time"
)

const postingWindowDays = 3

// Pair links a ledger entry to a statement line.
type Pair struct {
	LedgerID string
	Line     int
}

// Report is the outcome of a reconciliation run.
type Report struct {
	Matched         []Pair
	UnmatchedLedger []string
	UnmatchedBank   []int
}

// Reconcile pairs ledger entries with statement lines.
func Reconcile(entries []LedgerEntry, lines []BankLine) Report {
	ordered := append([]LedgerEntry(nil), entries...)
	sort.SliceStable(ordered, func(i, j int) bool {
		if !ordered[i].Timestamp.Equal(ordered[j].Timestamp) {
			return ordered[i].Timestamp.Before(ordered[j].Timestamp)
		}
		return ordered[i].ID < ordered[j].ID
	})

	used := make([]bool, len(lines))
	var report Report
	for _, entry := range ordered {
		day := entry.BusinessDate()
		chosen := -1
		for i, line := range lines {
			if used[i] || line.AmountKobo != entry.AmountKobo {
				continue
			}
			gap := daysBetween(day, line.Date)
			if gap < -postingWindowDays || gap > postingWindowDays {
				continue
			}
			chosen = i
			break
		}
		if chosen < 0 {
			report.UnmatchedLedger = append(report.UnmatchedLedger, entry.ID)
			continue
		}
		used[chosen] = true
		report.Matched = append(report.Matched, Pair{LedgerID: entry.ID, Line: lines[chosen].Line})
	}
	for i, line := range lines {
		if !used[i] {
			report.UnmatchedBank = append(report.UnmatchedBank, line.Line)
		}
	}
	return report
}

// daysBetween returns the whole days from a to b (both midnight UTC).
func daysBetween(a, b time.Time) int {
	return int(b.Sub(a).Hours() / 24)
}
