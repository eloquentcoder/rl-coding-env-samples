# PAYE deductions don't match finance's year-end numbers

**Reported by:** Head of Payroll
**Severity:** High, statutory remittance

Our year-end reconciliation is off, and HR is fielding complaints:

- Staff who joined in the middle of the year say their PAYE is far higher than
  colleagues on the same salary who have been here since January.
- Staff who got a raise in July are paying a different total for the year than
  finance's annual calculation says they owe. When we add up the twelve
  payslips, it never matches the annual figure.
- A few employees with high rent say their rent relief looks too small.
- Even for staff whose pay never changed, the yearly total is sometimes a kobo
  out from finance's figure, which fails our remittance check.

`docs/PAYE_SPEC.md` is the agreed rule set. Finance's figures follow it
exactly, and the engine has to match it to the kobo for every employee, every
month, including people who join part way through the year or whose pay
changes.

Keep the public interface (`run_year`, `Employee`, `MonthlyPay`, `Payslip`,
`payroll.money.to_kobo`) as it is; other systems call it. The existing tests
must keep passing. Run them with `python -m pytest`.
