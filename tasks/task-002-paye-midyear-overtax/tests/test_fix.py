"""Hidden tests for task-002. Copied into the repo by verify.sh at grading time.

Expected values come from REFERENCE below, an independent implementation of
docs/PAYE_SPEC.md that shares no code with the payroll package.
"""

import random
from decimal import ROUND_HALF_UP, Decimal

import pytest

from payroll import Employee, MonthlyPay, run_year
from payroll.money import naira, to_kobo

# --- independent reference implementation of the spec ---------------------

_BANDS = [(80_000_000, "0"), (220_000_000, "0.15"), (900_000_000, "0.18"),
          (1_300_000_000, "0.21"), (2_500_000_000, "0.23"), (None, "0.25")]


def ref_round(x: Decimal) -> int:
    return int(x.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def ref_annual_tax(taxable: Decimal) -> Decimal:
    tax, floor = Decimal(0), Decimal(0)
    for width, rate in _BANDS:
        top = None if width is None else floor + width
        if taxable > floor:
            portion = taxable - floor if top is None else min(taxable, top) - floor
            tax += portion * Decimal(rate)
        if top is None:
            break
        floor = top
    return tax


def ref_net(basic, housing, transport, other) -> Decimal:
    gross = Decimal(basic + housing + transport + other)
    pen = Decimal(basic + housing + transport) * Decimal("0.08")
    nhf = Decimal(basic) * Decimal("0.025")
    return gross - pen - nhf


def ref_relief(rent: int) -> Decimal:
    return min(Decimal(rent) * Decimal("0.2"), Decimal(50_000_000))


def ref_paye(rent: int, months: dict[int, tuple]) -> dict[int, int]:
    start = min(months)
    relief = ref_relief(rent)
    ytd, deducted, out = Decimal(0), 0, {}
    for m in sorted(months):
        net = ref_net(*months[m])
        ytd += net
        worked, left = m - start + 1, 12 - m
        projected = max(Decimal(0), ytd + net * left - relief)
        due = ref_annual_tax(projected) * worked / (worked + left)
        out[m] = ref_round(due) - deducted
        deducted += out[m]
    return out


def ref_annual_total(rent: int, months: dict[int, tuple]) -> int:
    annual = sum(ref_net(*p) for p in months.values()) - ref_relief(rent)
    return ref_round(ref_annual_tax(max(Decimal(0), annual)))


# --- helpers ----------------------------------------------------------------


def employee(rent_naira, months_naira):
    months = {m: MonthlyPay(*(naira(x) for x in parts)) for m, parts in months_naira.items()}
    raw = {m: tuple(naira(x) for x in parts) for m, parts in months_naira.items()}
    return Employee("E", annual_rent=naira(rent_naira), months=months), raw


def check_against_reference(rent_naira, months_naira):
    emp, raw = employee(rent_naira, months_naira)
    slips = run_year(emp)
    expected = ref_paye(naira(rent_naira), raw)
    got = {s.month: s.paye for s in slips}
    assert got == expected
    assert sum(got.values()) == ref_annual_total(naira(rent_naira), raw)
    return slips


# --- the reported symptoms ---------------------------------------------------


def test_mid_year_raise_is_taxed_on_actual_annual_pay():
    months = {m: (250_000, 100_000, 50_000, 0) for m in range(1, 7)}
    months |= {m: (600_000, 200_000, 100_000, 0) for m in range(7, 13)}
    check_against_reference(1_200_000, months)


def test_july_joiner_not_taxed_as_if_employed_all_year():
    months = {m: (500_000, 150_000, 50_000, 0) for m in range(7, 13)}
    slips = check_against_reference(0, months)
    assert [s.month for s in slips] == list(range(7, 13))


def test_december_reconciles_to_annual_tax_exactly():
    months = {m: (180_000 + 7_333 * m, 60_000, 20_000, 1_111 * m) for m in range(1, 13)}
    emp, raw = employee(950_000, months)
    total = sum(s.paye for s in run_year(emp))
    assert total == ref_annual_total(naira(950_000), raw)


def test_pay_cut_produces_a_refund_not_a_hidden_overpayment():
    months = {m: (900_000, 300_000, 100_000, 0) for m in range(1, 10)}
    months |= {m: (150_000, 50_000, 20_000, 0) for m in range(10, 13)}
    slips = check_against_reference(0, months)
    assert min(s.paye for s in slips) < 0


@pytest.mark.parametrize("rent", [2_000_000, 2_500_000, 3_000_000, 12_000_000])
def test_rent_relief_cap_is_on_the_relief_not_the_rent(rent):
    months = {m: (700_000, 250_000, 50_000, 0) for m in range(1, 13)}
    check_against_reference(rent, months)


# --- rounding ----------------------------------------------------------------


@pytest.mark.parametrize("value,expected", [
    (Decimal("10.5"), 11), (Decimal("11.5"), 12), (Decimal("2.5"), 3),
    (Decimal("7.4999"), 7), (Decimal("123456789012.5"), 123456789013),
    (Decimal("1") / Decimal("3") * 3 + Decimal("0.5"), 2),
])
def test_to_kobo_rounds_halves_up(value, expected):
    assert to_kobo(value) == expected


def test_a_year_that_lands_on_half_kobo():
    # basic of NGN 1,000,012.50 gives an annual tax ending in exactly half a kobo
    months = {m: (1_000_012.50, 0, 0, 0) for m in range(1, 13)}
    emp, raw = employee(0, months)
    exact = ref_annual_tax(sum(ref_net(*p) for p in raw.values()))
    assert exact % 1 == Decimal("0.5")
    check_against_reference(0, months)


# --- broad agreement with the spec ------------------------------------------


def test_top_band_earner():
    months = {m: (6_000_000, 2_000_000, 500_000, 1_000_000) for m in range(1, 13)}
    check_against_reference(8_000_000, months)


def test_income_below_first_band_pays_nothing():
    months = {m: (50_000, 10_000, 5_000, 0) for m in range(1, 13)}
    slips = check_against_reference(300_000, months)
    assert all(s.paye == 0 for s in slips)


def test_random_payrolls_match_the_spec():
    rng = random.Random(20261204)
    for _ in range(60):
        start = rng.randint(1, 12)
        base = rng.randint(40_000, 3_000_000)
        months = {}
        for m in range(start, 13):
            if rng.random() < 0.25:
                base = max(40_000, int(base * rng.uniform(0.6, 1.8)))
            months[m] = (base, base * rng.randint(0, 40) // 100,
                         base * rng.randint(0, 15) // 100, rng.randint(0, 50_000))
        check_against_reference(rng.choice([0, 300_000, 1_500_000, 4_000_000]), months)


def test_pension_and_nhf_on_payslip_unchanged():
    months = {m: (200_000, 80_000, 20_000, 0) for m in range(1, 13)}
    emp, _ = employee(0, months)
    first = run_year(emp)[0]
    assert (first.gross, first.pension, first.nhf) == (naira(300_000), naira(24_000), naira(5_000))
