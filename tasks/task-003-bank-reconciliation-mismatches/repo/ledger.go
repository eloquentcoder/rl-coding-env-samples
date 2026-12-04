package recon

import "time"

// LedgerEntry is one transfer recorded in our system.
type LedgerEntry struct {
	ID         string
	Timestamp  time.Time
	AmountKobo int64 // signed: money in positive, money out negative
	Reference  string
}

// BusinessDate is the calendar date the entry belongs to, as midnight UTC
// so it compares directly with statement dates.
func (e LedgerEntry) BusinessDate() time.Time {
	t := e.Timestamp.UTC()
	return time.Date(t.Year(), t.Month(), t.Day(), 0, 0, 0, 0, time.UTC)
}
