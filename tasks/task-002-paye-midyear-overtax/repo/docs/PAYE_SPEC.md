# PAYE computation spec (v2)

This is the rule set the payroll engine implements. It is the source of truth
for finance, and the engine's output must match it to the kobo.

## Money

- All amounts are integer kobo (100 kobo = 1 naira).
- Rates are applied with exact decimal arithmetic. Nothing is rounded until
  the monthly PAYE deduction is produced.
- A deduction is rounded to the nearest kobo, with halves rounded up
  (`payroll.money.to_kobo`).

## Deductions before tax (monthly)

- Employee pension: 8% of (basic + housing + transport).
- National Housing Fund (NHF): 2.5% of basic.

## Rent relief (annual)

- 20% of the annual rent the employee declares, up to a maximum relief of
  NGN 500,000 per year.

## Annual taxable income

    annual gross - annual pension - annual NHF - rent relief   (never below 0)

## Bands (applied to annual taxable income)

| Portion of taxable income | Rate |
| --- | --- |
| First NGN 800,000 | 0% |
| Next NGN 2,200,000 | 15% |
| Next NGN 9,000,000 | 18% |
| Next NGN 13,000,000 | 21% |
| Next NGN 25,000,000 | 23% |
| Above NGN 50,000,000 | 25% |

## Monthly deduction: cumulative method

PAYE is computed cumulatively so that pay changes during the year, and staff
who join part way through, are taxed on what they actually earn in the year.

For an employee who starts in month `s` (1 = January) and is paid in month `m`:

1. `months_worked = m - s + 1`, `months_left = 12 - m`.
2. `ytd` = sum of (gross - pension - NHF) for every month paid so far,
   including month `m`.
3. `projected = ytd + (gross - pension - NHF for month m) * months_left
   - rent relief`, floored at 0.
4. `due_to_date = annual_tax(projected) * months_worked / (months_worked + months_left)`
   (exact, not rounded).
5. PAYE for month `m` = `to_kobo(due_to_date)` minus the PAYE already deducted
   this year. It can be negative (a refund) when pay drops.

Because the projection uses actual pay to date, the December deductions bring
the year's total to exactly `to_kobo(annual_tax(actual annual taxable income))`.
