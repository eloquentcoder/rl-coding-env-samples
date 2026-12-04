package recon_test

import (
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/acme/recon"
)

const sample = `Date,Narration,Debit,Credit,Balance
03/11/2026,NIP TRF-1001 ADEBAYO O,"25,000.00",,"975,000.00"
03/11/2026,NIP TRF-1002 FROM OKAFOR C,,"150,000.00","1,125,000.00"
04/11/2026,POS SETTLEMENT,,"8,450.00","1,133,450.00"
`

func ts(s string) time.Time {
	t, err := time.Parse(time.RFC3339, s)
	if err != nil {
		panic(err)
	}
	return t
}

func TestParseAmount(t *testing.T) {
	cases := map[string]int64{"25,000.00": 2_500_000, "8450": 845_000, "0.50": 50}
	for in, want := range cases {
		got, err := recon.ParseAmount(in)
		if err != nil || got != want {
			t.Errorf("ParseAmount(%q) = %d, %v; want %d", in, got, err, want)
		}
	}
	if _, err := recon.ParseAmount("abc"); err == nil {
		t.Error("expected error for abc")
	}
}

func TestParseStatement(t *testing.T) {
	lines, err := recon.ParseStatement(strings.NewReader(sample))
	if err != nil {
		t.Fatal(err)
	}
	if len(lines) != 3 || lines[0].AmountKobo != -2_500_000 || lines[1].AmountKobo != 15_000_000 || lines[2].Line != 3 {
		t.Fatalf("unexpected lines: %+v", lines)
	}
}

func TestReconcileSimpleDay(t *testing.T) {
	lines, _ := recon.ParseStatement(strings.NewReader(sample))
	entries := []recon.LedgerEntry{
		{ID: "L1", Timestamp: ts("2026-11-03T09:15:00+01:00"), AmountKobo: -2_500_000, Reference: "TRF-1001"},
		{ID: "L2", Timestamp: ts("2026-11-03T14:02:00+01:00"), AmountKobo: 15_000_000, Reference: "TRF-1002"},
		{ID: "L3", Timestamp: ts("2026-11-03T16:40:00+01:00"), AmountKobo: 999_00, Reference: "TRF-1003"},
	}
	got := recon.Reconcile(entries, lines)
	want := recon.Report{
		Matched:         []recon.Pair{{LedgerID: "L1", Line: 1}, {LedgerID: "L2", Line: 2}},
		UnmatchedLedger: []string{"L3"},
		UnmatchedBank:   []int{3},
	}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("got %+v\nwant %+v", got, want)
	}
}
