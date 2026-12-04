# Daily reconciliation keeps flagging transfers that are on the statement

**Reported by:** Finance Operations
**Severity:** High, the treasury team re-checks the breaks by hand every morning

Every day the reconciliation run reports a few dozen "breaks" (ledger entries
with no statement line, and statement lines with no ledger entry) that turn
out not to be breaks at all. Treasury has started ignoring the report, which
defeats the point of it. What they've noticed so far:

- Some amounts on the reconciliation report are one kobo off what's printed on
  the bank statement, so those never pair up.
- Transfers made late at night are the worst. A few of them get paired with a
  statement line from the day before they happened.
- When a customer sends two transfers of the same amount in the same week, the
  pairs often get crossed: our transfer reference is clearly in the bank
  narration of one line, but the entry is paired with the other line.
- Some statement lines with malformed amounts are accepted silently instead of
  being rejected.

`docs/RECON_SPEC.md` is the agreed definition of a correct reconciliation.
Make the module follow it exactly. Keep the exported API (`ParseAmount`,
`ParseStatement`, `LedgerEntry`, `BusinessDate`, `Reconcile`, `Report`,
`Pair`, `BankLine`) unchanged, since the nightly job and the finance dashboard
both call it. The existing tests must keep passing: `go test ./...`.
