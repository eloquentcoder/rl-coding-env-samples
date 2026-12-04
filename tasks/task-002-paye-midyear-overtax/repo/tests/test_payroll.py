from decimal import Decimal

from payroll import Employee, MonthlyPay, run_year
from payroll.bands import annual_tax
from payroll.money import naira
from payroll.reliefs import nhf, pension, rent_relief


def flat_year(basic, housing, transport, rent=0):
    pay = MonthlyPay(basic=naira(basic), housing=naira(housing), transport=naira(transport))
    return Employee("E1", annual_rent=naira(rent), months={m: pay for m in range(1, 13)})


def test_nothing_due_below_first_band():
    assert annual_tax(naira(800_000)) == 0


def test_second_band_rate():
    assert annual_tax(naira(1_800_000)) == Decimal(naira(150_000))


def test_pension_and_nhf():
    pay = MonthlyPay(basic=naira(200_000), housing=naira(80_000), transport=naira(20_000))
    assert pension(pay) == naira(24_000)
    assert nhf(pay) == naira(5_000)


def test_rent_relief_small_rent():
    assert rent_relief(naira(400_000)) == naira(80_000)


def test_flat_salary_payslips():
    slips = run_year(flat_year(300_000, 100_000, 50_000, rent=400_000))
    assert len(slips) == 12
    first = slips[0]
    assert first.gross == naira(450_000)
    assert first.pension == naira(36_000)
    assert first.nhf == naira(7_500)
    # annual taxable NGN 4,798,000 -> annual tax NGN 653,640 -> NGN 54,470 a month
    assert first.paye == naira(54_470)
