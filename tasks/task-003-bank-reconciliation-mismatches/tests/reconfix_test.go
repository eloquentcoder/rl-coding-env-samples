package recon_test

// Hidden tests for task-003. Copied into the module by verify.sh at grading time.
// Expected results come from ref* below, an independent implementation of
// docs/RECON_SPEC.md that shares no code with the package.

import (
	"fmt"
	"math/rand"
	"reflect"
	"sort"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/acme/recon"
)

var wat = time.FixedZone("WAT", 3600)

// ---- reference implementation --------------------------------------------

type refLine struct {
	line   int
	date   time.Time
	narr   string
	amount int64
}

func refDate(t time.Time) time.Time {
	w := t.In(wat)
	return time.Date(w.Year(), w.Month(), w.Day(), 0, 0, 0, 0, time.UTC)
}

func refGap(a, b time.Time) int { return int(b.Sub(a) / (24 * time.Hour)) }

func refReconcile(entries []recon.LedgerEntry, lines []refLine) recon.Report {
	es := append([]recon.LedgerEntry(nil), entries...)
	sort.SliceStable(es, func(i, j int) bool {
		if !es[i].Timestamp.Equal(es[j].Timestamp) {
			return es[i].Timestamp.Before(es[j].Timestamp)
		}
		return es[i].ID < es[j].ID
	})
	used := map[int]bool{}
	var rep recon.Report
	for _, e := range es {
		day := refDate(e.Timestamp)
		best, bestRef, bestGap := -1, false, 0
		for i, l := range lines {
			if used[i] || l.amount != e.AmountKobo {
				continue
			}
			g := refGap(day, l.date)
			if g < 0 || g > 3 {
				continue
			}
			hasRef := e.Reference != "" && strings.Contains(strings.ToLower(l.narr), strings.ToLower(e.Reference))
			better := best < 0 ||
				(hasRef && !bestRef) ||
				(hasRef == bestRef && g < bestGap)
			if better {
				best, bestRef, bestGap = i, hasRef, g
			}
		}
		if best < 0 {
			rep.UnmatchedLedger = append(rep.UnmatchedLedger, e.ID)
			continue
		}
		used[best] = true
		rep.Matched = append(rep.Matched, recon.Pair{LedgerID: e.ID, Line: lines[best].line})
	}
	for i, l := range lines {
		if !used[i] {
			rep.UnmatchedBank = append(rep.UnmatchedBank, l.line)
		}
	}
	return rep
}

func formatNaira(kobo int64) string {
	n, k := kobo/100, kobo%100
	s := strconv.FormatInt(n, 10)
	var b strings.Builder
	for i, c := range s {
		if i > 0 && (len(s)-i)%3 == 0 {
			b.WriteByte(',')
		}
		b.WriteRune(c)
	}
	return fmt.Sprintf("%s.%02d", b.String(), k)
}

// statement builds a CSV export and the matching reference lines.
func statement(rows []refLine) string {
	var b strings.Builder
	b.WriteString("Date,Narration,Debit,Credit,Balance\n")
	for _, r := range rows {
		debit, credit := "", ""
		if r.amount < 0 {
			debit = formatNaira(-r.amount)
		} else {
			credit = formatNaira(r.amount)
		}
		fmt.Fprintf(&b, "%s,%s,\"%s\",\"%s\",\"0.00\"\n", r.date.Format("02/01/2006"), r.narr, debit, credit)
	}
	return b.String()
}

func day(d int) time.Time { return time.Date(2026, 11, d, 0, 0, 0, 0, time.UTC) }

func check(t *testing.T, entries []recon.LedgerEntry, rows []refLine) {
	t.Helper()
	for i := range rows {
		rows[i].line = i + 1
	}
	lines, err := recon.ParseStatement(strings.NewReader(statement(rows)))
	if err != nil {
		t.Fatalf("ParseStatement: %v", err)
	}
	got := recon.Reconcile(entries, lines)
	want := refReconcile(entries, rows)
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Reconcile mismatch\n got: %+v\nwant: %+v", got, want)
	}
}

func at(s string) time.Time {
	t, err := time.Parse(time.RFC3339, s)
	if err != nil {
		panic(err)
	}
	return t
}

// ---- amounts ----------------------------------------------------------------

func TestAmountsConvertToKoboExactly(t *testing.T) {
	for _, naira := range []int64{0, 1, 12, 1234, 4_294_967, 98_765_432_109} {
		for kobo := int64(0); kobo < 100; kobo++ {
			in := formatNaira(naira*100 + kobo)
			got, err := recon.ParseAmount(in)
			if err != nil || got != naira*100+kobo {
				t.Fatalf("ParseAmount(%q) = %d, %v; want %d", in, got, err, naira*100+kobo)
			}
		}
	}
	for in, want := range map[string]int64{"1,234.29": 123_429, "0.29": 29, "1,234.5": 123_450, "7": 700, "19.99": 1_999} {
		if got, err := recon.ParseAmount(in); err != nil || got != want {
			t.Errorf("ParseAmount(%q) = %d, %v; want %d", in, got, err, want)
		}
	}
}

func TestAmountsRejectWhatTheSpecDoesNotAllow(t *testing.T) {
	for _, in := range []string{"", "abc", "12.345", "-5.00", "1.2.3", "1e5", "NaN", "Inf", "0x10", " . "} {
		if got, err := recon.ParseAmount(in); err == nil {
			t.Errorf("ParseAmount(%q) = %d, want an error", in, got)
		}
	}
}

func TestStatementErrorNamesTheLine(t *testing.T) {
	csv := "Date,Narration,Debit,Credit,Balance\n03/11/2026,OK,\"1.00\",,\"0\"\n03/11/2026,BAD,\"1.005\",,\"0\"\n"
	_, err := recon.ParseStatement(strings.NewReader(csv))
	if err == nil || !strings.Contains(err.Error(), "line 2") {
		t.Fatalf("want an error naming line 2, got %v", err)
	}
}

// ---- business date --------------------------------------------------------------

func TestBusinessDateIsTheWATCalendarDate(t *testing.T) {
	cases := map[string]time.Time{
		"2026-11-03T23:30:00Z":      day(4),
		"2026-11-03T22:59:59Z":      day(3),
		"2026-11-04T03:00:00+05:00": day(3), // 22:00 UTC on the 3rd = 23:00 WAT
		"2026-11-04T00:30:00+01:00": day(4),
	}
	for in, want := range cases {
		got := recon.LedgerEntry{Timestamp: at(in)}.BusinessDate()
		if !got.Equal(want) {
			t.Errorf("BusinessDate(%s) = %s, want %s", in, got.Format("2006-01-02"), want.Format("2006-01-02"))
		}
	}
}

func TestLateNightTransferUsesNextBusinessDay(t *testing.T) {
	// 23:30 UTC on the 3rd is the 4th in WAT, so a line dated the 3rd is too
	// early and the line dated the 7th is still inside the window.
	entries := []recon.LedgerEntry{{ID: "L1", Timestamp: at("2026-11-03T23:30:00Z"), AmountKobo: -500_000, Reference: "TRF-9"}}
	check(t, entries, []refLine{
		{date: day(3), narr: "NIP OUT", amount: -500_000},
		{date: day(7), narr: "NIP OUT", amount: -500_000},
	})
}

// ---- matching rules -------------------------------------------------------------

func TestBankNeverPostsBeforeTheBusinessDate(t *testing.T) {
	entries := []recon.LedgerEntry{{ID: "L1", Timestamp: at("2026-11-05T10:00:00+01:00"), AmountKobo: 1_000_000}}
	check(t, entries, []refLine{{date: day(4), narr: "CREDIT", amount: 1_000_000}})
}

func TestReferenceBeatsStatementOrder(t *testing.T) {
	entries := []recon.LedgerEntry{
		{ID: "A", Timestamp: at("2026-11-03T09:00:00+01:00"), AmountKobo: -2_000_000, Reference: "TRF-A1"},
		{ID: "B", Timestamp: at("2026-11-03T10:00:00+01:00"), AmountKobo: -2_000_000, Reference: "TRF-B2"},
	}
	check(t, entries, []refLine{
		{date: day(3), narr: "NIP trf-b2 OKEKE", amount: -2_000_000},
		{date: day(3), narr: "NIP TRF-A1 BELLO", amount: -2_000_000},
	})
}

func TestClosestDateBeatsStatementOrder(t *testing.T) {
	entries := []recon.LedgerEntry{{ID: "L1", Timestamp: at("2026-11-03T12:00:00+01:00"), AmountKobo: 75_000}}
	check(t, entries, []refLine{
		{date: day(6), narr: "POS", amount: 75_000},
		{date: day(3), narr: "POS", amount: 75_000},
	})
}

func TestRandomStatementsMatchTheSpec(t *testing.T) {
	rng := rand.New(rand.NewSource(20261204))
	for round := 0; round < 200; round++ {
		amounts := []int64{-2_500_000, -2_500_000 + int64(rng.Intn(3)), 1_000_029, 15_000_000, -99, 123_456_789}
		var entries []recon.LedgerEntry
		var rows []refLine
		for i := 0; i < 6+rng.Intn(10); i++ {
			amt := amounts[rng.Intn(len(amounts))]
			ref := fmt.Sprintf("TRF-%d", 1000+rng.Intn(20))
			base := time.Date(2026, 11, 3+rng.Intn(4), 0, 0, 0, 0, time.UTC)
			stamp := base.Add(time.Duration(rng.Intn(24*60)) * time.Minute)
			entries = append(entries, recon.LedgerEntry{ID: fmt.Sprintf("E%02d", i), Timestamp: stamp, AmountKobo: amt, Reference: ref})
			if rng.Intn(5) > 0 {
				narr := "NIP TRANSFER"
				if rng.Intn(3) > 0 {
					narr = "NIP " + strings.ToLower(ref)
				}
				posted := refDate(stamp).AddDate(0, 0, rng.Intn(6)-1)
				rows = append(rows, refLine{date: posted, narr: narr, amount: amt})
			}
		}
		rng.Shuffle(len(rows), func(i, j int) { rows[i], rows[j] = rows[j], rows[i] })
		t.Run(fmt.Sprintf("round-%03d", round), func(t *testing.T) { check(t, entries, rows) })
	}
}
