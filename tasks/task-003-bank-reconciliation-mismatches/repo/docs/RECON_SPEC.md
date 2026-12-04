# Daily bank reconciliation spec (v3)

The reconciler pairs entries from our ledger with lines on the bank's daily
statement export, and reports what could not be paired. Finance treats this
document as the definition of a correct match.

## Inputs

**Ledger entries** come from our system:

| Field | Meaning |
| --- | --- |
| `ID` | unique entry ID |
| `Timestamp` | when the transfer happened; any UTC offset |
| `AmountKobo` | signed integer kobo: positive = money in, negative = money out |
| `Reference` | our transfer reference, such as `TRF-88213` |

**Bank statement** is the bank's CSV export:

```
Date,Narration,Debit,Credit,Balance
03/11/2026,NIP TRF-88213 ADEBAYO O,"25,000.00",,"1,204,330.75"
```

- `Date` is the bank's business date, `dd/mm/yyyy`.
- Exactly one of `Debit` (money out) or `Credit` (money in) is filled.
- Amounts have an optional thousands separator (`,`) and up to two decimal
  places. They must convert to kobo exactly: `1,234.29` is 123,429 kobo.
- Anything else is an error that names the statement line.
- Statement lines are numbered from 1, starting at the first line after the
  header.

## Business date

Our business day is West Africa Time (WAT, a fixed UTC+01:00). A ledger
entry's business date is the calendar date of its timestamp in WAT. A transfer
at 23:30 UTC on 3 November belongs to 4 November.

## Matching

Process ledger entries in timestamp order (ties broken by `ID`). For each
entry, the candidates are the statement lines that:

1. are not already matched,
2. have the same signed amount, and
3. are dated on the entry's business date or up to 3 days after it. Banks post
   on the same day or later, never earlier.

If there are candidates, pick one in this order of preference:

1. a line whose narration contains the entry's `Reference` (case-insensitive),
2. then the smallest gap in days,
3. then the earliest line on the statement.

## Report

- `Matched`: pairs of ledger ID and statement line number, in processing order.
- `UnmatchedLedger`: IDs of entries with no match, in processing order.
- `UnmatchedBank`: statement line numbers with no match, ascending.
